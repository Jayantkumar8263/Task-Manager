from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .forms import UserCreationform
from .models import Task
from .utils import task_action

# Home page
def home(request): 
    return render(request, 'home.html')

# Dashboard of the user
@login_required
def dashboard(request):
    if request.method == 'POST':  # ✅ FIXED: mothod → method
        title = request.POST['title']
        Task.objects.create(title=title, user=request.user)
        messages.success(request, "Task Added")
        return redirect('dashboard')
    
    tasks = Task.objects.filter(user=request.user)
    return render(request, 'dashboard.html', {'tasks': tasks})

# Toggle task
@task_action
def toggle_task(request, task):
    task.completed = not task.completed
    task.save()


# Delete task
@task_action
def delete_task(request, task):
    task.delete()
    messages.success(request, "Task Deleted")

# Register new user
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
