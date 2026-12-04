from django.urls import path

from .views import Rootview

urlpatterns = [
    path("", Rootview.as_view(), name="root"),
    path("populate", Rootview.as_view(), {"action": "populate"}, name="populate"),
    path("cull", Rootview.as_view(), {"action": "cull"}, name="cull"),
    path("group", Rootview.as_view(), {"action": "group"}, name="group")
]
