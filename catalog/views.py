from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Case, When
from django.db.models.deletion import ProtectedError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import generic
from django.views.decorators.http import require_POST

from .forms import (
    TaskCreationForm, TaskFilterForm, TaskSearchForm, WorkerCreationForm,
)
from .models import Task, Worker


@login_required
def index(request: HttpRequest) -> HttpResponse:
    tasks = request.user.tasks.select_related("task_type")

    filter_form = TaskFilterForm(request.GET)
    if filter_form.is_valid():
        filters = filter_form.cleaned_data
        if filters["status"]:
            tasks = tasks.filter(is_completed=filters["status"] == "completed")
        if filters["priority"]:
            tasks = tasks.filter(priority=filters["priority"])
        if filters["task_type"]:
            tasks = tasks.filter(task_type=filters["task_type"])

        ordering = filters["ordering"]
        if ordering in ("priority", "-priority"):
            rank = Case(*[
                When(priority=value, then=index)
                for index, value in enumerate(Task.PriorityChoices.values)
            ])
            direction = rank.desc() if ordering.startswith("-") else rank.asc()
            tasks = tasks.order_by(direction, "name", "pk")
        elif ordering:
            tasks = tasks.order_by(ordering)

    uncompleted_tasks = tasks.filter(is_completed=False).count()

    context = {
        "tasks": tasks,
        "filter_form": filter_form,
        "uncompleted_tasks": uncompleted_tasks,
    }
    return render(
        request,
        "catalog/index.html",
        context
    )


class WorkerListView(LoginRequiredMixin, generic.ListView):
    model = Worker
    paginate_by = 10


class WorkerCreateView(
    LoginRequiredMixin, PermissionRequiredMixin, generic.CreateView
):
    permission_required = "catalog.add_worker"
    model = Worker
    form_class = WorkerCreationForm


class WorkerUpdateView(
    LoginRequiredMixin, PermissionRequiredMixin, generic.UpdateView
):
    permission_required = "catalog.change_worker"
    model = Worker
    fields = ("username", "first_name", "last_name", "email", "position")
    success_url = reverse_lazy("catalog:worker-list")
    template_name = "catalog/worker_form.html"


class WorkerDeleteView(
    LoginRequiredMixin, PermissionRequiredMixin, generic.DeleteView
):
    permission_required = "catalog.delete_worker"
    model = Worker
    success_url = reverse_lazy("catalog:worker-list")
    template_name = "catalog/worker_confirm_delete.html"


class ReferenceListView(LoginRequiredMixin, generic.ListView):
    template_name = "catalog/reference_list.html"
    paginate_by = 10

    def get_queryset(self):
        return self.model.objects.order_by("name", "pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        for action in ("add", "change", "delete"):
            context[f"can_{action}"] = user.is_staff and user.has_perm(
                context[f"{action}_permission"]
            )
        return context


class ReferenceAdminMixin(LoginRequiredMixin, PermissionRequiredMixin):
    def has_permission(self):
        return self.request.user.is_staff and super().has_permission()


class ReferenceCreateView(ReferenceAdminMixin, generic.CreateView):
    fields = ("name",)
    template_name = "catalog/reference_form.html"


class ReferenceUpdateView(ReferenceAdminMixin, generic.UpdateView):
    fields = ("name",)
    template_name = "catalog/reference_form.html"


class ReferenceDeleteView(ReferenceAdminMixin, generic.DeleteView):
    template_name = "catalog/reference_confirm_delete.html"

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ProtectedError:
            context = self.get_context_data(form=form, protected=True)
            return self.render_to_response(context, status=409)


class WorkerDetailView(LoginRequiredMixin, generic.DetailView):
    model = Worker


class TaskListView(LoginRequiredMixin, generic.ListView):
    model = Task
    paginate_by = 10

    def get_context_data(self, *, object_list=None, **kwargs):
        context = super().get_context_data(object_list=object_list, **kwargs)
        name = self.request.GET.get("name", "")
        context['search_form'] = TaskSearchForm(
            initial={"name": name}
        )
        return context

    def get_queryset(self):
        queryset = Task.objects.prefetch_related("assignees").order_by("name", "pk")
        form = TaskSearchForm(self.request.GET)
        if form.is_valid():
            return queryset.filter(name__icontains=form.cleaned_data['name'])
        return queryset


class TaskCreateView(LoginRequiredMixin, generic.CreateView):
    model = Task
    form_class = TaskCreationForm
    success_url = reverse_lazy("catalog:task-list")

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class TaskOwnerMixin(LoginRequiredMixin):
    task_permission = ""

    def get_object(self, queryset=None):
        task = super().get_object(queryset)
        user = self.request.user
        if task.created_by_id != user.pk and not user.has_perm(self.task_permission):
            raise PermissionDenied
        return task


class TaskUpdateView(TaskOwnerMixin, generic.UpdateView):
    task_permission = "catalog.change_task"
    model = Task
    form_class = TaskCreationForm
    success_url = reverse_lazy("catalog:task-list")
    template_name = "catalog/task_form.html"


class TaskDeleteView(TaskOwnerMixin, generic.DeleteView):
    task_permission = "catalog.delete_task"
    model = Task
    success_url = reverse_lazy("catalog:task-list")
    template_name = "catalog/task_confirm_delete.html"


class TaskDetailView(LoginRequiredMixin, generic.DetailView):
    model = Task


@login_required
@require_POST
def toggle_task_complete(request, pk):
    task = get_object_or_404(request.user.tasks, pk=pk)

    task.is_completed = not task.is_completed
    task.save(update_fields=["is_completed"])

    return redirect("catalog:index")
