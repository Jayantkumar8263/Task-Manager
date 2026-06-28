from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_http_methods
from .forms import UserCreationform
from .models import Task
from django.contrib import messages


def home(request):
    return render(request, 'home.html')


@login_required
@require_http_methods(["GET", "POST"])
def dashboard(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        if not title:
            messages.error(request, "Task title cannot be empty.")
        elif len(title) > 250:
            messages.error(request, "Task title is too long (max 250 characters).")
        else:
            Task.objects.create(title=title, user=request.user)
            messages.success(request, "Task Added")
        return redirect('dashboard')

    tasks = Task.objects.filter(user=request.user)
    return render(request, 'dashboard.html', {'tasks': tasks})


@login_required
@require_POST
def toggle_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.completed = not task.completed
    task.save()
    return redirect('dashboard')


@login_required
@require_POST
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id, user=request.user)
    task.delete()
    messages.success(request, "Task Deleted")
    return redirect('dashboard')


def register(request):
    if request.method == 'POST':
        form = UserCreationform(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationform()
    return render(request, 'registration/register.html', {'form': form})
