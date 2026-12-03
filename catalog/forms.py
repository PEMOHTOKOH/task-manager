from django.contrib.auth.forms import UserCreationForm
from django.forms import ModelForm
from django import forms

from catalog.models import Task, TaskType, Worker


class WorkerCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Worker
        fields = UserCreationForm.Meta.fields + (
            "first_name", "last_name", "email", "position",
        )


class TaskCreationForm(ModelForm):
    class Meta:
        model = Task
        fields = (
            "name",
            "description",
            "deadline",
            "priority",
            "task_type",
            "assignees",
        )


class TaskSearchForm(forms.Form):
    name = forms.CharField(
        label="",
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            "placeholder": "Search by name..."}
        ),
    )


class TaskFilterForm(forms.Form):
    STATUS_CHOICES = (
        ("", "All"),
        ("completed", "Completed"),
        ("not_completed", "Not completed"),
    )

    ORDERING_CHOICES = (
        ("", "Default"),
        ("name", "Name (A-Z)"),
        ("-name", "Name (Z-A)"),
        ("deadline", "Deadline ↑"),
        ("-deadline", "Deadline ↓"),
        ("priority", "Priority (Low → Urgent)"),
        ("-priority", "Priority (Urgent → Low)"),
    )

    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
    )

    priority = forms.ChoiceField(
        choices=[("", "All priorities")] + list(Task.PriorityChoices.choices),
        required=False,
    )

    task_type = forms.ModelChoiceField(
        queryset=TaskType.objects.all(),
        required=False,
        empty_label="All task types",
    )

    ordering = forms.ChoiceField(
        choices=ORDERING_CHOICES,
        required=False,
    )
