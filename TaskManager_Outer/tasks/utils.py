from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect

from .models import Task


def get_user_task(user, task_id):
    """Retrieve a task owned by the given user, or raise 404."""
    return get_object_or_404(Task, id=task_id, user=user)


def task_action(view_func):
    """Decorator that enforces login, looks up the task by id and ownership,
    injects it as a keyword argument, and redirects to the dashboard."""

    @login_required
    @wraps(view_func)
    def wrapper(request, task_id, *args, **kwargs):
        task = get_user_task(request.user, task_id)
        view_func(request, task, *args, **kwargs)
        return redirect('dashboard')

    return wrapper
