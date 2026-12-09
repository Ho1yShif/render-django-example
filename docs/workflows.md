# Render Workflows

Our objective in this guide is to show how you can use Render Workflows with a Django context. Every portion of a Django application is aware of the Django context, which uses the settings to configure various aspects like database connections, migrations, etc.

The following is an approach you can take to run Render Workflows and have access to the Django context.

!!! note

    The code referenced in this section can be found in the app `wfdemo` in `src/wfdemo` 

## Problem domain

To demonstrate the use of Render Workflows, we have created a simple Django app that models a warehouse full of boxes. The simple user interface allows you to:

- Populate the warehouse with boxes
- Take boxes away
- Reorganise the boxes using various contraints

Each action via the web interface will trigger a workflow run, which uses a combiantion tasks and sub tasks.

## Design

In this example we are going to demonstration a [workflow setup](https://render.com/docs/workflows-sdk-python#workflow-setup) which lets you define multiple workflow applications (so you can split up the tasks into multiple packages) and then use [from_workflows](https://render.com/docs/workflows-sdk-python#workflows-from-workflows) to aggregate them into a single  application.

We will then use a [custom Django command](https://docs.djangoproject.com/en/6.1/howto/custom-management-commands/) to trigger the Workflows, so it register when its deployed to Render.

### Defining the Workflows and Tasks

For the sake of this example, we have two packages in our `tasks` package called `populate` and `aggregate`. Each package defines a Render Workflows app and attaches tasks to it.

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

Since Render Workflows tasks must be run asynchronously, you will need to use `sync_to_async` to run synchronous code, such as Django ORM operations. In the above example, we create a bunch of `Box` objects and bullk insert them

```python
    await sync_to_async(Box.objects.bulk_create)(boxes)
```

## Aggregating the Workflows

```python
from render_sdk import Workflows

from wfdemo.tasks.aggregate import app as aggregate_app
from wfdemo.tasks.populate import app as populate_app

app = Workflows.from_workflows(
    aggregate_app,
    populate_app,
)
```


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



```sh
#!/usr/bin/env bash
# Exit on error
set -o errexit

# Modify this line as needed for your package manager (pip, poetry, etc.)
uv run python src/manage.py render_workflows_worker
```



Blueprint:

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

    Django exposes a shortcut called `render` which is often used to render a template and return an HTTP response.
    Ensure that you don't override that by accidentially initialising the `Render` API client to a variable called `render` in your handlers.
