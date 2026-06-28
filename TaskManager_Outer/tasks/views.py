import logging

from django.db import IntegrityError, OperationalError
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_http_methods
from .forms import UserCreationform
from .models import Task
from django.contrib import messages

logger = logging.getLogger(__name__)


# Home page
def home(request):
    return render(request, 'home.html')


# Dashboard of the user
@login_required
@require_http_methods(["GET", "POST"])
def dashboard(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        if not title:
            messages.error(request, "Task title cannot be empty.")
            return redirect('dashboard')
        try:
            Task.objects.create(title=title, user=request.user)
            messages.success(request, "Task Added")
        except (IntegrityError, OperationalError) as e:
            logger.error("Failed to create task for user %s: %s", request.user.username, e)
            messages.error(request, "Failed to add task. Please try again.")
        return redirect('dashboard')

    try:
        tasks = Task.objects.filter(user=request.user)
    except OperationalError as e:
        logger.error("Failed to fetch tasks for user %s: %s", request.user.username, e)
        tasks = []
        messages.error(request, "Could not load tasks. Please try again later.")
    return render(request, 'dashboard.html', {'tasks': tasks})


# Toggle task
@login_required
@require_POST
def toggle_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.completed = not task.completed
    try:
        task.save()
    except (IntegrityError, OperationalError) as e:
        logger.error("Failed to toggle task %d for user %s: %s", task_id, request.user.username, e)
        messages.error(request, "Failed to update task. Please try again.")
    return redirect('dashboard')


# Delete task
@login_required
@require_POST
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    try:
        task.delete()
        messages.success(request, "Task Deleted")
    except OperationalError as e:
        logger.error("Failed to delete task %d for user %s: %s", task_id, request.user.username, e)
        messages.error(request, "Failed to delete task. Please try again.")
    return redirect('dashboard')


# Register new user
@require_http_methods(["GET", "POST"])
def register(request):
    if request.method == 'POST':
        form = UserCreationform(request.POST)
        if form.is_valid():
            try:
                user = form.save()
            except (IntegrityError, OperationalError) as e:
                logger.error("Failed to create user account: %s", e)
                messages.error(request, "Registration failed. Please try again.")
                return render(request, 'registration/register.html', {'form': form})
            try:
                login(request, user)
            except Exception as e:
                logger.error("Auto-login failed for user %s: %s", user.username, e)
                messages.warning(request, "Account created but auto-login failed. Please log in manually.")
                return redirect('login')
            return redirect('dashboard')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = UserCreationform()
    return render(request, 'registration/register.html', {'form': form})
