import pytest
from django.contrib.auth.models import Group, User
from rest_framework import status
from rest_framework.test import APIClient

from .models import Task


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def users(db):
    admin_group = Group.objects.create(name="Admin")
    user_group = Group.objects.create(name="User")

    admin = User.objects.create_user(
        username="admin",
        password="StrongPass123",
        is_staff=True,
    )
    admin.groups.add(admin_group)

    user = User.objects.create_user(
        username="user",
        password="StrongPass123",
    )
    user.groups.add(user_group)

    other_user = User.objects.create_user(
        username="other",
        password="StrongPass123",
    )
    other_user.groups.add(user_group)

    return {
        "admin": admin,
        "user": user,
        "other_user": other_user,
    }


@pytest.fixture
def tasks(users):
    user_task = Task.objects.create(
        title="User task",
        description="Private task",
        owner=users["user"],
    )
    other_task = Task.objects.create(
        title="Other task",
        description="Another user's task",
        owner=users["other_user"],
        status=True,
    )

    return {
        "user_task": user_task,
        "other_task": other_task,
    }


def authenticate(client, user):
    client.force_authenticate(user=user)


@pytest.mark.django_db
def test_register_creates_user_group_member(api_client):
    response = api_client.post(
        "/api/auth/register/",
        {
            "username": "newuser",
            "email": "new@example.com",
            "password": "StrongPass123",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    new_user = User.objects.get(username="newuser")
    assert new_user.groups.filter(name="User").exists()


@pytest.mark.django_db
def test_register_cannot_create_admin_user(api_client):
    response = api_client.post(
        "/api/auth/register/",
        {
            "username": "notadmin",
            "email": "notadmin@example.com",
            "password": "StrongPass123",
            "role": "Admin",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    new_user = User.objects.get(username="notadmin")
    assert new_user.groups.filter(name="User").exists()
    assert not new_user.groups.filter(name="Admin").exists()
    assert not new_user.is_staff


@pytest.mark.django_db
def test_login_returns_jwt_pair(api_client, users):
    response = api_client.post(
        "/api/auth/login/",
        {"username": "user", "password": "StrongPass123"},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK
    assert "access" in response.data
    assert "refresh" in response.data


@pytest.mark.django_db
def test_user_sees_only_owned_tasks(api_client, users, tasks):
    authenticate(api_client, users["user"])

    response = api_client.get("/api/tasks/")

    assert response.status_code == status.HTTP_200_OK
    titles = [task["title"] for task in response.data["results"]]
    assert titles == ["User task"]


@pytest.mark.django_db
def test_admin_sees_all_tasks_and_can_filter_by_owner(api_client, users, tasks):
    authenticate(api_client, users["admin"])

    response = api_client.get("/api/tasks/")
    filtered = api_client.get(f"/api/tasks/?owner={users['other_user'].id}")

    assert response.status_code == status.HTTP_200_OK
    assert len(response.data["results"]) == 2
    assert filtered.status_code == status.HTTP_200_OK
    assert filtered.data["results"][0]["title"] == "Other task"


@pytest.mark.django_db
def test_user_cannot_access_another_users_task(api_client, users, tasks):
    authenticate(api_client, users["user"])

    response = api_client.get(f"/api/tasks/{tasks['other_task'].id}/")

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_create_task_sets_authenticated_user_as_owner(api_client, users):
    authenticate(api_client, users["user"])

    response = api_client.post(
        "/api/tasks/",
        {"title": "New task", "description": "Created through API"},
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    task = Task.objects.get(title="New task")
    assert task.owner == users["user"]


@pytest.mark.django_db
def test_admin_can_create_task_for_another_user(api_client, users):
    authenticate(api_client, users["admin"])

    response = api_client.post(
        "/api/tasks/",
        {
            "title": "Assigned task",
            "description": "Created by admin",
            "owner_id": users["user"].id,
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    task = Task.objects.get(title="Assigned task")
    assert task.owner == users["user"]


@pytest.mark.django_db
def test_user_cannot_assign_task_to_another_user(api_client, users):
    authenticate(api_client, users["user"])

    response = api_client.post(
        "/api/tasks/",
        {
            "title": "Spoofed owner",
            "owner_id": users["other_user"].id,
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    task = Task.objects.get(title="Spoofed owner")
    assert task.owner == users["user"]


@pytest.mark.django_db
def test_task_model_defaults_and_string_value(users):
    task = Task.objects.create(title="Model task", owner=users["user"])

    assert str(task) == "Model task"
    assert task.status is False
    assert task.description == ""
    assert task.created_at is not None
    assert task.updated_at is not None
