# Render Workflows

This guide shows how to use Render Workflows within a Django context. Every part of a Django application is aware of the Django context, which uses your settings to configure things like database connections and migrations.

The following approach lets you run Render Workflows with full access to the Django context.

!!! note

    The code referenced in this section can be found in the `wfdemo` app in `src/wfdemo`.

## Problem domain

To demonstrate Render Workflows, we have created a simple Django app that models a warehouse full of boxes. Its user interface allows you to:

- Populate the warehouse with boxes
- Take boxes away
- Reorganise the boxes using various constraints

Each action in the web interface triggers a workflow run, which uses a combination of tasks and subtasks.

## Design

In this example, we demonstrate a [workflow setup](https://render.com/docs/workflows-sdk-python#workflow-setup) that lets you define multiple workflow applications (so you can split your tasks across multiple packages) and then use [`from_workflows`](https://render.com/docs/workflows-sdk-python#workflows-from-workflows) to aggregate them into a single application.

We then use a [custom Django command](https://docs.djangoproject.com/en/6.1/howto/custom-management-commands/) to start the Workflows app, so that its tasks are registered when it's deployed to Render.

### Defining the Workflows and Tasks

In this example, our `tasks` package contains two modules: `populate` and `aggregate`. Each module defines a Render Workflows app and attaches tasks to it.

```python
from asgiref.sync import sync_to_async

from render_sdk import (
    TaskContext,
    Workflows,
)

app = Workflows()

async def populate_box() -> Box:
    """Creates dummy data for a box."""
    return Box(
        product_name=fake.word(),
        company=fake.company()
    )

@app.task
async def populate_box_datas(ctx: TaskContext, num_boxes: int):
    """Creates dummy data for a specified number of boxes in the database."""
    # with logfire.span("Populating box data"):
    #     logfire.info("Populating box datas", num_boxes=num_boxes)
    boxes = [await populate_box() for _ in range(num_boxes)]

    # Create the boxes themselves
    await sync_to_async(Box.objects.bulk_create)(boxes)

    # Create the box measurements
    tasks = []
    for box in boxes:
        tasks.append(ctx.run(populate_dimensions_measurement, box.id))
        tasks.append(ctx.run(populate_weight_measurement, box.id))

    await asyncio.gather(*tasks)
```

Since Render Workflows tasks run asynchronously, you need to use `sync_to_async` to run synchronous code such as Django ORM operations. In the example above, we create a number of `Box` objects and bulk insert them:

```python
await sync_to_async(Box.objects.bulk_create)(boxes)
```

## Aggregating the Workflows

Next, we use `Workflows.from_workflows` to create an app that aggregates all of the Workflows tasks into a single app.

!!! note

    For illustrative purposes, the following code snippets are taken from the `render_workflows_worker` command.

```python
from render_sdk import Workflows

from wfdemo.tasks.aggregate import app as aggregate_app
from wfdemo.tasks.populate import app as populate_app

app = Workflows.from_workflows(
    aggregate_app,
    populate_app,
)
```

Finally, the command's `handle` method starts the app. Your deployment should run this Django command to register the tasks.

```python
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    """
    Runs render workflow worker with the ability to provide the
    Django context to the commands
    """

    def handle(self, *args, **options):
        app.start()
```

## Putting it together

We use a wrapper shell script to kick off the Django command, using `uv` to run it. You will notice in the Blueprint below that the build step for the workflows simply restores packages using `uv sync --frozen`.

```sh
#!/usr/bin/env bash
# Exit on error
set -o errexit

# Modify this line as needed for your package manager (pip, poetry, etc.)
uv run python src/manage.py render_workflows_worker
```

The Render Blueprint then uses the shell script as the `startCommand`.

To give Django the same context as the web application, make sure the workflow service has access to the database connection and any other secrets and connection strings (e.g. a Key Value store).

```yaml
  - type: workflow
    name: django-render-demo-workflows
    runtime: python
    region: singapore
    repo: https://github.com/anomaly/render-django-example.git
    buildCommand: "uv sync --frozen"
    startCommand: "./bin/run_workflows.sh"
    envVars:
      - fromGroup: django-render-demo
      - key: PYTHON_VERSION
        value: 3.14.3
      - key: DATABASE_URL
        fromDatabase:
          name: django-render-demo-db
          property: connectionString
```


## Kicking off the Workflows from Django views

You can kick off the workflows from your Django views using the `Render` client. Remember that Django views are synchronous by default, so be sure to [call the synchronous functions](https://render.com/docs/workflows-running#4-trigger-a-task-run) to start the tasks.

```python
from django.shortcuts import render
from render import Render

class AddBoxesView(TemplateView):
    template_name = "wfdemo/boxes_add.html"

    def post(self, request, *args, **kwargs):
        num_boxes = int(request.POST.get("num_boxes"))
        # Careful not to call this variable render
        # otherwise the template renderer will stop working
        render_client = Render() 
        task_run = render_client.workflows.start_task(
            _get_task_slug("populate_box_datas"), [num_boxes])
        return render(request, self.template_name, {"task_run": task_run})
```

!!! warning

    Your web server instance will need access to a [Render API key](https://render.com/docs/workflows-running#first-create-an-api-key).

The `_get_task_slug` helper prefixes the task name with the workflow slug when running on Render.
Render can add a suffix to the slug, so the Blueprint sets `WORKFLOW_SLUG` on the web service from the workflow service:

```python
def _get_task_slug(task_name: str) -> str:
    """Return the identifier used to start a workflow task.
    """
    if settings.WORKFLOW_SLUG:
        return f"{settings.WORKFLOW_SLUG}/{task_name}"
    return task_name

```

!!! warning

    Django provides a shortcut called `render`, which is commonly used to render a template and return an HTTP response.
    Make sure you don't shadow it by accidentally assigning the `Render` API client to a variable called `render` in your handlers.
