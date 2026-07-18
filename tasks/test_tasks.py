import datetime

import pytest
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APIClient

from tasks.models import Task


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(username="alice", password="alicePass123!")


@pytest.fixture
def other_user(db):
    return User.objects.create_user(username="bob", password="bobPass123!")


def auth(client, username, password):
    response = client.post(reverse("token_obtain_pair"), {"username": username, "password": password})
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")


@pytest.mark.django_db
class TestTaskCRUD:
    def test_anonymous_cannot_access_tasks(self, api_client):
        response = api_client.get(reverse("task-list"))
        assert response.status_code == 401

    def test_user_can_create_task(self, api_client, user):
        auth(api_client, "alice", "alicePass123!")
        response = api_client.post(reverse("task-list"), {"title": "Написати тести", "priority": "high"})
        assert response.status_code == 201
        assert response.data["status"] == "todo"

    def test_empty_title_rejected(self, api_client, user):
        auth(api_client, "alice", "alicePass123!")
        response = api_client.post(reverse("task-list"), {"title": "   "})
        assert response.status_code == 400

    def test_user_only_sees_own_tasks(self, api_client, user, other_user):
        Task.objects.create(title="Bob's task", owner=other_user)
        Task.objects.create(title="Alice's task", owner=user)
        auth(api_client, "alice", "alicePass123!")
        response = api_client.get(reverse("task-list"))
        assert response.data["count"] == 1
        assert response.data["results"][0]["title"] == "Alice's task"

    def test_user_cannot_access_others_task_detail(self, api_client, user, other_user):
        task = Task.objects.create(title="Bob's task", owner=other_user)
        auth(api_client, "alice", "alicePass123!")
        response = api_client.get(reverse("task-detail", args=[task.id]))
        assert response.status_code == 404  # get_queryset already filters it out


@pytest.mark.django_db
@pytest.mark.parametrize(
    "due_date,status,expected_overdue",
    [
        (datetime.date(2020, 1, 1), "todo", True),
        (datetime.date(2020, 1, 1), "done", False),   # виконана задача не прострочена
        (datetime.date(2999, 1, 1), "todo", False),
        (None, "todo", False),
    ],
)
def test_is_overdue_property(user, due_date, status, expected_overdue):
    task = Task.objects.create(title="T", owner=user, due_date=due_date, status=status)
    assert task.is_overdue is expected_overdue
