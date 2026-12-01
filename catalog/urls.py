from django.urls import path

from catalog.views import (
    index,
    WorkerUpdateView,
    WorkerListView,
    PositionListView,
    WorkerDetailView,
    WorkerCreateView,
    WorkerDeleteView,
    TaskListView,
    TaskCreateView,
    TaskUpdateView,
    TaskDeleteView,
    TaskDetailView,
    toggle_task_complete,
)

urlpatterns = [
    path("", index, name="index"),
    path("workers/", WorkerListView.as_view(), name="worker-list"),
    path("workers/create/", WorkerCreateView.as_view(), name="workers-create"),
    path("workers/<int:pk>/update/", WorkerUpdateView.as_view(), name="workers-update"),
    path("workers/<int:pk>/delete/", WorkerDeleteView.as_view(), name="workers-delete"),
    path("workers/<int:pk>", WorkerDetailView.as_view(), name="worker-detail"),
    path("positions/", PositionListView.as_view(), name="position-list"),
    path("tasks/", TaskListView.as_view(), name="task-list"),
    path("tasks/create/", TaskCreateView.as_view(), name="task-create"),
    path("tasks/<int:pk>/update/", TaskUpdateView.as_view(), name="task-update"),
    path("tasks/<int:pk>/delete/", TaskDeleteView.as_view(), name="task-delete"),
    path("tasks/<int:pk>/", TaskDetailView.as_view(), name="task-detail"),
    path("tasks/<int:pk>/toggle-complete/", toggle_task_complete, name="task-toggle-complete"),

]

app_name = "catalog"
