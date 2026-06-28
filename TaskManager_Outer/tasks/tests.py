from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

from .models import Task
from .forms import UserCreationform


class TaskModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )
        self.task = Task.objects.create(title="Test Task", user=self.user)

    def test_task_creation(self):
        self.assertEqual(self.task.title, "Test Task")
        self.assertFalse(self.task.completed)
        self.assertEqual(self.task.user, self.user)

    def test_task_str(self):
        self.assertEqual(str(self.task), "Test Task")

    def test_task_default_completed_is_false(self):
        task = Task.objects.create(title="Another Task", user=self.user)
        self.assertFalse(task.completed)

    def test_task_created_auto_set(self):
        self.assertIsNotNone(self.task.created)

    def test_task_cascade_delete_with_user(self):
        self.user.delete()
        self.assertEqual(Task.objects.filter(id=self.task.id).count(), 0)


class UserCreationFormTest(TestCase):
    def test_valid_form(self):
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "password1": "strongPass!99",
            "password2": "strongPass!99",
        }
        form = UserCreationform(data=data)
        self.assertTrue(form.is_valid())

    def test_form_requires_email(self):
        data = {
            "username": "newuser",
            "email": "",
            "password1": "strongPass!99",
            "password2": "strongPass!99",
        }
        form = UserCreationform(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_form_password_mismatch(self):
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "password1": "strongPass!99",
            "password2": "differentPass!99",
        }
        form = UserCreationform(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("password2", form.errors)

    def test_form_saves_user(self):
        data = {
            "username": "saveduser",
            "email": "saved@example.com",
            "password1": "strongPass!99",
            "password2": "strongPass!99",
        }
        form = UserCreationform(data=data)
        self.assertTrue(form.is_valid())
        user = form.save()
        self.assertEqual(user.username, "saveduser")
        self.assertEqual(user.email, "saved@example.com")

    def test_form_meta_fields(self):
        form = UserCreationform()
        self.assertEqual(
            list(form.Meta.fields), ["username", "email", "password1", "password2"]
        )


class HomeViewTest(TestCase):
    def test_home_page_status_code(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)

    def test_home_uses_correct_template(self):
        response = self.client.get(reverse("home"))
        self.assertTemplateUsed(response, "home.html")


class DashboardViewTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )
        self.client = Client()

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_dashboard_authenticated_get(self):
        self.client.login(username="testuser", password="testpass123")
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard.html")

    def test_dashboard_shows_user_tasks(self):
        self.client.login(username="testuser", password="testpass123")
        Task.objects.create(title="My Task", user=self.user)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "My Task")

    def test_dashboard_post_creates_task(self):
        self.client.login(username="testuser", password="testpass123")
        response = self.client.post(
            reverse("dashboard"), {"title": "New Task"}, follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Task.objects.filter(title="New Task", user=self.user).exists())

    def test_dashboard_does_not_show_other_users_tasks(self):
        other_user = User.objects.create_user(
            username="other", password="otherpass123"
        )
        Task.objects.create(title="Other Task", user=other_user)
        self.client.login(username="testuser", password="testpass123")
        response = self.client.get(reverse("dashboard"))
        self.assertNotContains(response, "Other Task")


class ToggleTaskViewTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )
        self.task = Task.objects.create(title="Toggle Me", user=self.user)
        self.client = Client()

    def test_toggle_requires_login(self):
        response = self.client.get(reverse("toggle_task", args=[self.task.id]))
        self.assertEqual(response.status_code, 302)

    def test_toggle_task_marks_completed(self):
        self.client.login(username="testuser", password="testpass123")
        self.client.get(reverse("toggle_task", args=[self.task.id]))
        self.task.refresh_from_db()
        self.assertTrue(self.task.completed)

    def test_toggle_task_marks_incomplete(self):
        self.task.completed = True
        self.task.save()
        self.client.login(username="testuser", password="testpass123")
        self.client.get(reverse("toggle_task", args=[self.task.id]))
        self.task.refresh_from_db()
        self.assertFalse(self.task.completed)

    def test_toggle_other_users_task_returns_404(self):
        other_user = User.objects.create_user(
            username="other", password="otherpass123"
        )
        other_task = Task.objects.create(title="Not mine", user=other_user)
        self.client.login(username="testuser", password="testpass123")
        response = self.client.get(reverse("toggle_task", args=[other_task.id]))
        self.assertEqual(response.status_code, 404)

    def test_toggle_nonexistent_task_returns_404(self):
        self.client.login(username="testuser", password="testpass123")
        response = self.client.get(reverse("toggle_task", args=[9999]))
        self.assertEqual(response.status_code, 404)


class DeleteTaskViewTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )
        self.task = Task.objects.create(title="Delete Me", user=self.user)
        self.client = Client()

    def test_delete_requires_login(self):
        response = self.client.get(reverse("delete_task", args=[self.task.id]))
        self.assertEqual(response.status_code, 302)

    def test_delete_task(self):
        self.client.login(username="testuser", password="testpass123")
        response = self.client.get(
            reverse("delete_task", args=[self.task.id]), follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Task.objects.filter(id=self.task.id).exists())

    def test_delete_other_users_task_returns_404(self):
        other_user = User.objects.create_user(
            username="other", password="otherpass123"
        )
        other_task = Task.objects.create(title="Not mine", user=other_user)
        self.client.login(username="testuser", password="testpass123")
        response = self.client.get(reverse("delete_task", args=[other_task.id]))
        self.assertEqual(response.status_code, 404)

    def test_delete_nonexistent_task_returns_404(self):
        self.client.login(username="testuser", password="testpass123")
        response = self.client.get(reverse("delete_task", args=[9999]))
        self.assertEqual(response.status_code, 404)


class RegisterViewTest(TestCase):
    def test_register_page_get(self):
        response = self.client.get(reverse("register"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/register.html")

    def test_register_valid_post(self):
        data = {
            "username": "newuser",
            "email": "new@example.com",
            "password1": "strongPass!99",
            "password2": "strongPass!99",
        }
        response = self.client.post(reverse("register"), data, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(username="newuser").exists())

    def test_register_invalid_post_shows_form(self):
        data = {
            "username": "",
            "email": "bad",
            "password1": "a",
            "password2": "b",
        }
        response = self.client.post(reverse("register"), data)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/register.html")

    def test_register_logs_in_user(self):
        data = {
            "username": "autouser",
            "email": "auto@example.com",
            "password1": "strongPass!99",
            "password2": "strongPass!99",
        }
        response = self.client.post(reverse("register"), data, follow=True)
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_register_redirects_to_dashboard(self):
        data = {
            "username": "redir",
            "email": "redir@example.com",
            "password1": "strongPass!99",
            "password2": "strongPass!99",
        }
        response = self.client.post(reverse("register"), data)
        self.assertRedirects(response, reverse("dashboard"))
