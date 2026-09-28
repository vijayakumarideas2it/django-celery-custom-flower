from django.urls import path

from .views import CreateTaskView


urlpatterns = [
    path("tasks/", CreateTaskView.as_view(), name="create-task"),
]