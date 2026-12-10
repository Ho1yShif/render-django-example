import logging
import os
from dataclasses import asdict

from django.shortcuts import render
from django.views.generic import TemplateView
from django.conf import settings

from render import Render
from render.client.errors import RenderError
from render_sdk import TaskContext
from wrapt import async_to_sync

from wfdemo.models import Box
from wfdemo.tasks.aggregate import GroupingConstraints

logger = logging.getLogger(__name__)

def _get_task_slug(task_name: str) -> str:
    """Return the identifier used to start a workflow task.
    """
    if not settings.DEBUG:
        return f"{settings.WORKFLOW_SLUG}/{task_name}"
    return task_name

def _start_task(request, template_name: str, task_name: str, input_data: list):
    """Start a workflow task and render the template.

    If the Render API rejects the request, log the error and show it on the
    page with status 502.
    """
    try:
        task_run = Render().workflows.start_task(_get_task_slug(task_name), input_data)
    except RenderError:
        logger.exception("Could not start workflow task %s", task_name)
        return render(
            request,
            template_name,
            {"error": "Could not start the workflow task. Try again later."},
            status=502,
        )
    return render(request, template_name, {"task_run": task_run})

class AddBoxesView(TemplateView):
    template_name = "wfdemo/boxes_add.html"

    def post(self, request, *args, **kwargs):
        num_boxes = int(request.POST.get("num_boxes"))
        return _start_task(request, self.template_name, "populate_box_datas", [num_boxes])

class RemoveBoxesView(TemplateView):
    template_name = "wfdemo/boxes_remove.html"

    def post(self, request, *args, **kwargs):
        num_boxes = int(request.POST.get("num_boxes"))
        return _start_task(request, self.template_name, "cull_box_datas", [num_boxes])

class ConstraintsView(TemplateView):
    template_name = "wfdemo/constraints.html"

    def post(self, request, *args, **kwargs):
        constraints_size = int(request.POST.get("constraints_size"))
        constraints_volume = float(request.POST.get("constraints_volume"))
        constraints_weight = float(request.POST.get("constraints_weight"))
        constraints_surface_area = float(request.POST.get("constraints_surface_area"))
        constraints_leeway = float(request.POST.get("constraints_leeway"))

        constraints = GroupingConstraints(
            group_size = constraints_size,
            target_total_volume = constraints_volume * constraints_size,
            target_total_mass = constraints_weight * constraints_size,
            target_total_surface_area = constraints_surface_area * constraints_size,
            leeway = constraints_leeway
        )

        return _start_task(request, self.template_name, "group_boxes", [asdict(constraints)])

class ShowBoxesView(TemplateView):
    template_name = "wfdemo/boxes_list.html"

    def get_context_data(self, **kwargs):
        return {"boxes": Box.objects.all()}

class Rootview(TemplateView):
    template_name = "wfdemo/index.html"
