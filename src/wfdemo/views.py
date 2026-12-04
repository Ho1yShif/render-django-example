from django.shortcuts import render
from django.views.generic import TemplateView

import logging

from render import Render

from wfdemo.models import Box

class Rootview(TemplateView):
    template_name = "wfdemo/index.html"

    def get(self, request):
        # The client needs the boxes on page load.
        return render(
            request,
            self.template_name,
            context={"boxes": Box.objects.all()}
        )

    def post(self, request, *args, **kwargs):
        num_boxes = int(request.POST.get("num_boxes"))
        action = kwargs.get("action")

        # Trigger workflow
        render_client = Render()

        if action == "populate":
            task_run = render_client.workflows.start_task(
                "populate_box_datas", [num_boxes])
        elif action == "cull":
            task_run = render_client.workflows.start_task(
                "cull_box_datas", [num_boxes])
        else:
            return render(
                request,
                self.template_name,
                {"error": "Invalid action"}
            )

        return render(
            request,
            self.template_name,
            context={"task_run": task_run.id}
        )
