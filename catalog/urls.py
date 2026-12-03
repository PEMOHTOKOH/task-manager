from django.urls import path, reverse_lazy

from catalog.models import Position, TaskType

from catalog.views import (
    index,
    WorkerUpdateView,
    WorkerListView,
    ReferenceCreateView,
    ReferenceDeleteView,
    ReferenceListView,
    ReferenceUpdateView,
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
    path(
        "workers/<int:pk>/update/",
        WorkerUpdateView.as_view(),
        name="workers-update",
    ),
    path(
        "workers/<int:pk>/delete/",
        WorkerDeleteView.as_view(),
        name="workers-delete",
    ),
    path("workers/<int:pk>", WorkerDetailView.as_view(), name="worker-detail"),
    path("tasks/", TaskListView.as_view(), name="task-list"),
    path("tasks/create/", TaskCreateView.as_view(), name="task-create"),
    path("tasks/<int:pk>/update/", TaskUpdateView.as_view(), name="task-update"),
    path("tasks/<int:pk>/delete/", TaskDeleteView.as_view(), name="task-delete"),
    path("tasks/<int:pk>/", TaskDetailView.as_view(), name="task-detail"),
    path(
        "tasks/<int:pk>/toggle-complete/",
        toggle_task_complete,
        name="task-toggle-complete",
    ),
]


for model, prefix, slug, title in (
    (Position, "positions", "position", "Positions"),
    (TaskType, "task-types", "task-type", "Task types"),
):
    route = f"{slug}-list"
    list_context = {"title": title}
    for action in ("add", "change", "delete"):
        list_context[f"{action}_permission"] = (
            f"catalog.{action}_{model._meta.model_name}"
        )
    for action in ("create", "update", "delete"):
        list_context[f"{action}_route"] = f"catalog:{slug}-{action}"
    urlpatterns.append(path(
        f"{prefix}/",
        ReferenceListView.as_view(model=model, extra_context=list_context),
        name=route,
    ))
    for action, view, suffix, permission in (
        ("create", ReferenceCreateView, "create/", "add"),
        ("update", ReferenceUpdateView, "<int:pk>/update/", "change"),
        ("delete", ReferenceDeleteView, "<int:pk>/delete/", "delete"),
    ):
        urlpatterns.append(path(
            f"{prefix}/{suffix}",
            view.as_view(
                model=model,
                permission_required=list_context[f"{permission}_permission"],
                success_url=reverse_lazy(f"catalog:{route}"),
                extra_context={"list_route": f"catalog:{route}", "action": action},
            ),
            name=f"{slug}-{action}",
        ))

app_name = "catalog"
