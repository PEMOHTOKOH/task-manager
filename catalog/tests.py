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
            self.assertEqual([task.name for task in response.context["tasks"]], expected)
        response = self.client.get(dashboard, {"priority": "urgent"})
        self.assertEqual([task.name for task in response.context["tasks"]], ["Urgent task"])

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
