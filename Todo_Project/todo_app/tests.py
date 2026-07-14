from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from datetime import date, timedelta
from .models import Todo, Profile

class TodoAppTests(TestCase):
    def setUp(self):
        # Create users
        self.user = User.objects.create_user(username='testuser', email='test@test.com', password='testpassword')
        self.other_user = User.objects.create_user(username='otheruser', email='other@test.com', password='otherpassword')
        
        # Setup Client
        self.client = Client()
        
    def test_profile_signal_creation(self):
        """Test that a Profile is automatically created when a User is created."""
        self.assertIsNotNone(self.user.profile)
        self.assertEqual(self.user.profile.user, self.user)
        
    def test_todo_creation_and_fields(self):
        """Test that Todo model saves fields correctly."""
        due_date = date.today() + timedelta(days=2)
        todo = Todo.objects.create(
            user=self.user,
            title="Test Task",
            description="Testing task description",
            priority="High",
            category="Work",
            due_date=due_date
        )
        self.assertEqual(todo.title, "Test Task")
        self.assertEqual(todo.priority, "High")
        self.assertEqual(todo.status, "Pending")
        self.assertEqual(todo.due_date, due_date)

    def test_login_required_redirects(self):
        """Test that restricted pages redirect to login page."""
        restricted_urls = ['dashboard', 'profile', 'add_task']
        for url_name in restricted_urls:
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse('login'), response.url)

    def test_dashboard_statistics(self):
        """Test that dashboard calculates correct stats for the logged in user."""
        self.client.login(username='testuser', password='testpassword')
        
        today = date.today()
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)
        
        # 1. Total pending task (not overdue)
        Todo.objects.create(user=self.user, title="T1", description="D", priority="High", category="Work", status="Pending", due_date=tomorrow)
        # 2. Total completed task
        Todo.objects.create(user=self.user, title="T2", description="D", priority="Medium", category="Work", status="Completed", due_date=today)
        # 3. Total pending overdue task
        Todo.objects.create(user=self.user, title="T3", description="D", priority="Low", category="Work", status="Pending", due_date=yesterday)
        
        # Tasks for other user (should not be counted)
        Todo.objects.create(user=self.other_user, title="Other T", description="D", priority="High", category="Work", status="Pending", due_date=tomorrow)
        
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        
        # Verify stats in context
        self.assertEqual(response.context['total_tasks'], 3)
        self.assertEqual(response.context['completed_tasks'], 1)
        self.assertEqual(response.context['pending_tasks'], 2)
        self.assertEqual(response.context['overdue_tasks'], 1)
        self.assertEqual(response.context['completion_rate'], 33)

    def test_todo_crud_authorization(self):
        """Test that users cannot modify or delete other user's tasks."""
        todo = Todo.objects.create(
            user=self.other_user, 
            title="Other Task", 
            description="D", 
            priority="Low", 
            category="Personal", 
            due_date=date.today()
        )
        
        # Log in as testuser
        self.client.login(username='testuser', password='testpassword')
        
        # Try editing other_user's task
        response = self.client.get(reverse('edit_task', args=[todo.id]))
        self.assertEqual(response.status_code, 404)
        
        # Try deleting other_user's task
        response = self.client.get(reverse('delete_task', args=[todo.id]))
        self.assertEqual(response.status_code, 404)
        
        # Try completing other_user's task
        response = self.client.get(reverse('complete_task', args=[todo.id]))
        self.assertEqual(response.status_code, 404)
