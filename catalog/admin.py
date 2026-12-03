from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Position, Worker, TaskType, Task


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(TaskType)
class TaskTypeAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Worker)
class WorkerAdmin(UserAdmin):
    fieldsets = (*UserAdmin.fieldsets, ("Employment", {"fields": ("position",)}))
    add_fieldsets = (
        *UserAdmin.add_fieldsets,
        ("Employment", {"fields": ("position",)}),
    )
    list_display = (
        "username",
        "first_name",
        "last_name",
        "position",
    )
    search_fields = (
        "username",
        "first_name",
        "last_name",
    )


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "priority",
        "deadline",
        "is_completed",
    )

    list_filter = (
        "priority",
        "is_completed",
        "task_type",
    )

    search_fields = (
        "name",
        "description",
    )
