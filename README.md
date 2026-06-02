# Task Manager API

A Django REST Framework task manager API with JWT authentication and role-based access control for Admin and User roles.

## Features

- User registration
- JWT login and refresh
- Protected task CRUD endpoints
- Admin role can view, update, and delete all tasks
- User role can manage only owned tasks
- Pagination
- Filter tasks by status
- Admin-only filter by owner
- Search by title and description
- Due date field and ordering
- Unit tests for the task model, authentication, and RBAC

## Tech Stack

- Python 3.12+
- Django 6
- Django REST Framework
- SimpleJWT
- SQLite

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Optional `.env` file:

```env
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
```

## Database

```bash
python manage.py makemigrations
python manage.py migrate
```

Create an admin user for Django admin if needed:

```bash
python manage.py createsuperuser
```

## Run

```bash
python manage.py runserver
```

## Docker (Production-Ready)

The project includes a secure, production-ready Docker configuration:
- Runs as an unprivileged non-root user.
- Uses `gunicorn` as the robust WSGI web server.
- Uses `whitenoise` to serve static files.
- Automatically applies database migrations and collects static files on startup via `entrypoint.sh`.

```bash
docker-compose up --build
```

The API will be available at:

```text
http://127.0.0.1:8000/
```

## Authentication Endpoints

Register:

```http
POST /api/auth/register/
Content-Type: application/json

{
  "username": "rakesh",
  "email": "rakesh@example.com",
  "password": "StrongPass123"
}
```

Public registration always creates a standard `User` account. Admin access should be assigned through Django admin or by adding the user to the `Admin` group and setting `is_staff=True`.

Login:

```http
POST /api/auth/login/
Content-Type: application/json

{
  "username": "rakesh",
  "password": "StrongPass123"
}
```

Refresh:

```http
POST /api/auth/refresh/
Content-Type: application/json

{
  "refresh": "<refresh_token>"
}
```

Use the access token with task APIs:

```http
Authorization: Bearer <access_token>
```

## Task Endpoints

- `GET /api/tasks/`
- `POST /api/tasks/`
- `GET /api/tasks/<id>/`
- `PUT /api/tasks/<id>/`
- `PATCH /api/tasks/<id>/`
- `DELETE /api/tasks/<id>/`

Task payload:

```json
{
  "title": "Finish assessment",
  "description": "Build the Django API",
  "status": false,
  "due_date": "2026-06-10",
  "owner_id": 2
}
```

`owner_id` is optional. Admin users can use it to create or reassign a task for another user. Standard users always remain the owner of tasks they create or update, even if they send an `owner_id`.

## Filtering, Search, and Sorting

Filter by completion status:

```http
GET /api/tasks/?status=true
```

Admin-only owner filter:

```http
GET /api/tasks/?owner=2
```

Search:

```http
GET /api/tasks/?search=assessment
```

Sort:

```http
GET /api/tasks/?ordering=due_date
GET /api/tasks/?ordering=-created_at
```

## Roles

Users are assigned to the Django group named `User` during registration.

- Admin: can list, create, update, and delete any task.
- User: can list, create, update, and delete only their own tasks.

To make a user an Admin, create or select a user in Django admin, set `is_staff=True`, and add the user to the `Admin` group. The API also includes `GET /api/auth/users/`, which is restricted to Admin users.

Requests for another user's task return `404 Not Found` because non-admin users only query their own tasks.

## Tests

```bash
pytest
```
