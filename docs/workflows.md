# Render Workflows

Problems

- Django context


## Design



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

[from_workflows](https://render.com/docs/workflows-sdk-python#workflows-from-workflows)
