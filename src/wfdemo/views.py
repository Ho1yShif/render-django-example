from django.shortcuts import render
from django.views.generic import TemplateView

import logging

from render import Render

# Create your views here.
class Rootview(TemplateView):
    template_name = "wfdemo/index.html"

    def post(self, request, *args, **kwargs):
        num_boxes = int(request.POST.get("num_boxes"))
        logging.error(request.POST)

        # Trigger workflow
        render_client = Render()
        task_run = render_client.workflows.start_task(
            "populate_box_datas", [num_boxes])

        return render(request, self.template_name, context={"task_run": task_run.id})
