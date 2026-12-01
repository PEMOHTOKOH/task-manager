from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Case, When
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import generic
from django.views.decorators.http import require_POST

from .forms import WorkerCreationForm, TaskCreationForm, TaskSearchForm, TaskFilterForm
from .models import Worker, Position, Task


@login_required
def index(request: HttpRequest) -> HttpResponse:
    tasks = request.user.tasks.all()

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
            tasks = tasks.order_by(rank.desc() if ordering.startswith("-") else rank.asc(), "name")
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


class WorkerCreateView(LoginRequiredMixin, PermissionRequiredMixin, generic.CreateView):
    permission_required = "catalog.add_worker"
    model = Worker
    form_class = WorkerCreationForm


class WorkerUpdateView(LoginRequiredMixin, PermissionRequiredMixin, generic.UpdateView):
    permission_required = "catalog.change_worker"
    model = Worker
    fields = ("username", "first_name", "last_name", "email", "position")
    success_url = reverse_lazy("catalog:worker-list")
    template_name = "catalog/worker_form.html"


class WorkerDeleteView(LoginRequiredMixin, PermissionRequiredMixin, generic.DeleteView):
    permission_required = "catalog.delete_worker"
    model = Worker
    success_url = reverse_lazy("catalog:worker-list")
    template_name = "catalog/worker_confirm_delete.html"


class PositionListView(LoginRequiredMixin, generic.ListView):
    model = Position
    paginate_by = 10


class WorkerDetailView(LoginRequiredMixin, generic.DetailView):
    model = Worker


class TaskListView(LoginRequiredMixin, generic.ListView):
    model = Task
    paginate_by = 2

    def get_context_data(self, *, object_list=None, **kwargs):
        context = super(TaskListView, self).get_context_data(**kwargs)
        name = self.request.GET.get("name", "")
        context['search_form'] = TaskSearchForm(
            initial={"name": name}
        )
        return context

    def get_queryset(self):
        queryset = Task.objects.select_related("task_type")
        form = TaskSearchForm(self.request.GET)
        if form.is_valid():
            return queryset.filter(name__icontains=form.cleaned_data['name'])
        return queryset


class TaskCreateView(LoginRequiredMixin, generic.CreateView):
    model = Task
    form_class = TaskCreationForm
    success_url = reverse_lazy("catalog:task-list")


class TaskUpdateView(LoginRequiredMixin, generic.UpdateView):
    model = Task
    fields = "__all__"
    success_url = reverse_lazy("catalog:task-list")
    template_name = "catalog/task_form.html"


class TaskDeleteView(LoginRequiredMixin, generic.DeleteView):
    model = Task
    success_url = reverse_lazy("catalog:task-list")
    template_name = "catalog/task_confirm_delete.html"


class TaskDetailView(LoginRequiredMixin, generic.DetailView):
    model = Task



@login_required
@require_POST
def toggle_task_complete(request, pk):
    task = get_object_or_404(Task, pk=pk)

    task.is_completed = not task.is_completed
    task.save(update_fields=["is_completed"])

    return redirect("catalog:index")