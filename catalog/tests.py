from django.urls import reverse
from django.test import TestCase

from catalog.models import Position, TaskType, Worker, Task


class ModelTest(TestCase):
    def test_position_str(self):
        position = Position.objects.create(name="test")
        self.assertEqual(str(position), position.name)

    def test_task_type_str(self):
        task_type = TaskType.objects.create(name="test")
        self.assertEqual(str(task_type), task_type.name)

    def test_task_str(self):
        task = Task(name="test")
        self.assertEqual(str(task), task.name)


class TaskWorkflowTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        position = Position.objects.create(name="Developer")
        cls.author = Worker.objects.create_user("author", position=position)
        cls.first = Worker.objects.create_user("first", position=position)
        cls.second = Worker.objects.create_user("second", position=position)
        cls.task_type = TaskType.objects.create(name="Bug")

    def setUp(self):
        self.client.force_login(self.author)

    def create_task(self, **overrides):
        data = {
            "name": "Fix dashboard",
            "description": "Update the dashboard",
            "deadline": "2027-01-01",
            "task_type": self.task_type.pk,
            "priority": Task.PriorityChoices.URGENT,
        }
        return self.client.post(reverse("catalog:task-create"), data | overrides)

    def test_create_assign_and_complete_task(self):
        response = self.create_task(assignees=[self.first.pk, self.second.pk])
        self.assertRedirects(response, reverse("catalog:task-list"))
        task = Task.objects.get()
        self.assertCountEqual(task.assignees.all(), [self.first, self.second])

        self.client.force_login(self.first)
        dashboard = reverse("catalog:index")
        self.assertContains(self.client.get(dashboard), task.name)
        toggle = reverse("catalog:task-toggle-complete", args=[task.pk])
        self.assertEqual(self.client.get(toggle).status_code, 405)
        task.refresh_from_db()
        self.assertFalse(task.is_completed)
        self.assertRedirects(self.client.post(toggle), dashboard)
        task.refresh_from_db()
        self.assertTrue(task.is_completed)

    def test_create_without_assignees(self):
        self.assertRedirects(self.create_task(), reverse("catalog:task-list"))
        self.assertFalse(Task.objects.get().assignees.exists())

    def test_priority_order_and_filter(self):
        self.create_task(name="Urgent task", assignees=[self.author.pk])
        self.create_task(
            name="Low task",
            priority=Task.PriorityChoices.LOW,
            assignees=[self.author.pk],
        )
        dashboard = reverse("catalog:index")
        for ordering, expected in (("priority", ["Low task", "Urgent task"]),
                                   ("-priority", ["Urgent task", "Low task"])):
            response = self.client.get(dashboard, {"ordering": ordering})
            names = [task.name for task in response.context["tasks"]]
            self.assertEqual(names, expected)
        response = self.client.get(dashboard, {"priority": "urgent"})
        names = [task.name for task in response.context["tasks"]]
        self.assertEqual(names, ["Urgent task"])

    def test_regular_worker_cannot_manage_accounts(self):
        for route, args in (
            ("workers-create", []),
            ("workers-update", [self.first.pk]),
            ("workers-delete", [self.first.pk]),
        ):
            with self.subTest(route=route):
                url = reverse("catalog:" + route, args=args)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url).status_code, 403)

    def test_only_assignees_can_complete_tasks(self):
        self.create_task(assignees=[self.first.pk])
        task = Task.objects.get()
        self.assertEqual(task.created_by, self.author)
        url = reverse("catalog:task-toggle-complete", args=[task.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.second)
        self.assertEqual(self.client.post(url).status_code, 404)
        task.refresh_from_db()
        self.assertFalse(task.is_completed)

    def test_author_and_permitted_staff_can_manage_tasks(self):
        self.create_task(assignees=[self.first.pk])
        task = Task.objects.get()
        update = reverse("catalog:task-update", args=[task.pk])
        delete = reverse("catalog:task-delete", args=[task.pk])
        data = {
            "name": "Updated",
            "description": task.description,
            "deadline": task.deadline,
            "priority": task.priority,
            "task_type": task.task_type_id,
            "is_completed": "on",
        }
        self.client.force_login(self.first)
        self.assertEqual(self.client.get(update).status_code, 403)
        self.assertEqual(self.client.post(update, data).status_code, 403)
        self.assertEqual(self.client.post(delete).status_code, 403)
        self.client.force_login(self.author)
        response = self.client.post(update, data)
        self.assertRedirects(response, reverse("catalog:task-list"))
        task.refresh_from_db()
        self.assertEqual(task.name, "Updated")
        self.assertFalse(task.is_completed)
        self.client.force_login(Worker.objects.create_superuser("admin"))
        self.assertRedirects(self.client.post(delete), reverse("catalog:task-list"))
        self.assertFalse(Task.objects.exists())

    def test_task_and_worker_lists_paginate_at_ten(self):
        Task.objects.bulk_create([
            Task(name=f"Task {i:02}", task_type=self.task_type, deadline="2027-01-01")
            for i in range(11)
        ])
        Worker.objects.bulk_create([Worker(username=f"worker-{i}") for i in range(8)])
        for route in ("task-list", "worker-list"):
            url = reverse(f"catalog:{route}")
            self.assertEqual(len(self.client.get(url).context["object_list"]), 10)
            response = self.client.get(url, {"page": 2})
            self.assertEqual(len(response.context["object_list"]), 1)


class ReferenceCatalogTest(TestCase):
    def test_reference_crud_requires_staff_permissions(self):
        regular = Worker.objects.create_user("regular")
        admin = Worker.objects.create_superuser("admin")
        for slug, model in (("position", Position), ("task-type", TaskType)):
            with self.subTest(slug=slug):
                listing = reverse(f"catalog:{slug}-list")
                create = reverse(f"catalog:{slug}-create")
                entry = model.objects.create(name="Existing")
                update = reverse(f"catalog:{slug}-update", args=[entry.pk])
                delete = reverse(f"catalog:{slug}-delete", args=[entry.pk])
                self.client.force_login(regular)
                self.assertContains(self.client.get(listing), entry.name)
                for url in (create, update, delete):
                    response = self.client.post(url, {"name": "New"})
                    self.assertEqual(response.status_code, 403)
                self.client.force_login(admin)
                self.assertRedirects(self.client.post(create, {"name": "New"}), listing)
                response = self.client.post(update, {"name": "Updated"})
                self.assertRedirects(response, listing)
                self.assertContains(self.client.get(listing), "Updated")
                self.assertRedirects(self.client.post(delete), listing)
                self.assertFalse(model.objects.filter(pk=entry.pk).exists())

    def test_catalog_cannot_delete_references_in_use(self):
        position = Position.objects.create(name="Developer")
        task_type = TaskType.objects.create(name="Bug")
        Worker.objects.create_user("worker", position=position)
        task = Task.objects.create(
            name="Fix", task_type=task_type, deadline="2027-01-01",
        )
        self.client.force_login(Worker.objects.create_superuser("admin"))
        for slug, entry in (("position", position), ("task-type", task_type)):
            url = reverse(f"catalog:{slug}-delete", args=[entry.pk])
            response = self.client.post(url)
            self.assertContains(response, "cannot be deleted", status_code=409)
            entry.refresh_from_db()
        task.refresh_from_db()
