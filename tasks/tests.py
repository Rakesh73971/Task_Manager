from django.contrib.auth.models import Group, User
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Task


class TaskApiTests(APITestCase):
    def setUp(self):
        self.admin_group = Group.objects.create(name="Admin")
        self.user_group = Group.objects.create(name="User")

        self.admin = User.objects.create_user(
            username="admin",
            password="StrongPass123",
            is_staff=True,
        )
        self.admin.groups.add(self.admin_group)

        self.user = User.objects.create_user(
            username="user",
            password="StrongPass123",
        )
        self.user.groups.add(self.user_group)

        self.other_user = User.objects.create_user(
            username="other",
            password="StrongPass123",
        )
        self.other_user.groups.add(self.user_group)

        self.user_task = Task.objects.create(
            title="User task",
            description="Private task",
            owner=self.user,
        )
        self.other_task = Task.objects.create(
            title="Other task",
            description="Another user's task",
            owner=self.other_user,
            status=True,
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_register_creates_user_group_member(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "username": "newuser",
                "email": "new@example.com",
                "password": "StrongPass123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        new_user = User.objects.get(username="newuser")
        self.assertTrue(new_user.groups.filter(name="User").exists())

    def test_register_cannot_create_admin_user(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "username": "notadmin",
                "email": "notadmin@example.com",
                "password": "StrongPass123",
                "role": "Admin",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        new_user = User.objects.get(username="notadmin")
        self.assertTrue(new_user.groups.filter(name="User").exists())
        self.assertFalse(new_user.groups.filter(name="Admin").exists())
        self.assertFalse(new_user.is_staff)

    def test_login_returns_jwt_pair(self):
        response = self.client.post(
            "/api/auth/login/",
            {"username": "user", "password": "StrongPass123"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_user_sees_only_owned_tasks(self):
        self.authenticate(self.user)

        response = self.client.get("/api/tasks/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [task["title"] for task in response.data["results"]]
        self.assertEqual(titles, ["User task"])

    def test_admin_sees_all_tasks_and_can_filter_by_owner(self):
        self.authenticate(self.admin)

        response = self.client.get("/api/tasks/")
        filtered = self.client.get(f"/api/tasks/?owner={self.other_user.id}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertEqual(filtered.status_code, status.HTTP_200_OK)
        self.assertEqual(filtered.data["results"][0]["title"], "Other task")

    def test_user_cannot_access_another_users_task(self):
        self.authenticate(self.user)

        response = self.client.get(f"/api/tasks/{self.other_task.id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_task_sets_authenticated_user_as_owner(self):
        self.authenticate(self.user)

        response = self.client.post(
            "/api/tasks/",
            {"title": "New task", "description": "Created through API"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        task = Task.objects.get(title="New task")
        self.assertEqual(task.owner, self.user)

    def test_admin_can_create_task_for_another_user(self):
        self.authenticate(self.admin)

        response = self.client.post(
            "/api/tasks/",
            {
                "title": "Assigned task",
                "description": "Created by admin",
                "owner_id": self.user.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        task = Task.objects.get(title="Assigned task")
        self.assertEqual(task.owner, self.user)

    def test_user_cannot_assign_task_to_another_user(self):
        self.authenticate(self.user)

        response = self.client.post(
            "/api/tasks/",
            {
                "title": "Spoofed owner",
                "owner_id": self.other_user.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        task = Task.objects.get(title="Spoofed owner")
        self.assertEqual(task.owner, self.user)

    def test_task_model_defaults_and_string_value(self):
        task = Task.objects.create(title="Model task", owner=self.user)

        self.assertEqual(str(task), "Model task")
        self.assertFalse(task.status)
        self.assertEqual(task.description, "")
        self.assertIsNotNone(task.created_at)
        self.assertIsNotNone(task.updated_at)
