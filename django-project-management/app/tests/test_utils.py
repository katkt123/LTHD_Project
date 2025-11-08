from django.test import TestCase
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from app.models import Project, Task, Comment, File, Profile
import tempfile
import os

class BaseTestCase(TestCase):
    """Base test case với common setup"""
    
    def setUp(self):
        self.manager = User.objects.create_user(
            username='manager', 
            email='manager@test.com',
            password='testpass123'
        )
        self.manager.profile.role = 'MANAGER'
        self.manager.profile.save()
        
        self.staff1 = User.objects.create_user(
            username='staff1',
            email='staff1@test.com', 
            password='testpass123'
        )
        
        self.staff2 = User.objects.create_user(
            username='staff2',
            email='staff2@test.com',
            password='testpass123'
        )
        
        self.external_user = User.objects.create_user(
            username='external',
            email='external@test.com',
            password='testpass123'
        )

    def create_project(self, title="Test Project", **kwargs):
        """Helper để tạo project"""
        defaults = {
            'title': title,
            'description': 'Test project description',
            'created_by': self.manager
        }
        defaults.update(kwargs)
        
        project = Project.objects.create(**defaults)
        project.members.add(self.manager)
        return project
        
    def create_task(self, project=None, title="Test Task", **kwargs):
        """Helper để tạo task"""
        if project is None:
            project = self.create_project()
            
        defaults = {
            'project': project,
            'title': title,
            'description': 'Test task description',
            'created_by': self.manager
        }
        defaults.update(kwargs)
        
        return Task.objects.create(**defaults)
        
    def create_comment(self, task=None, **kwargs):
        """Helper để tạo comment"""
        if task is None:
            task = self.create_task()
            
        defaults = {
            'task': task,
            'author': self.manager,
            'content': 'Test comment content'
        }
        defaults.update(kwargs)
        
        return Comment.objects.create(**defaults)
        
    def create_test_file(self):
        """Helper để tạo test file"""
        return SimpleUploadedFile(
            "test_file.txt",
            b"Test file content",
            content_type="text/plain"
        )
        
    def create_file_attachment(self, task=None, **kwargs):
        """Helper để tạo file attachment"""
        if task is None:
            task = self.create_task()
            
        defaults = {
            'task': task,
            'file': self.create_test_file(),
            'uploaded_by': self.manager
        }
        defaults.update(kwargs)
        
        return File.objects.create(**defaults)

class ProjectTestMixin:
    """Mixin với project-related test helpers"""
    
    def assertUserCanAccessProject(self, user, project):
        """Assert user có thể access project"""
        self.assertTrue(
            user == project.created_by or 
            project.members.filter(id=user.id).exists()
        )
        
    def assertUserCannotAccessProject(self, user, project):
        """Assert user không thể access project"""
        self.assertFalse(
            user == project.created_by or 
            project.members.filter(id=user.id).exists()
        )

class TaskTestMixin:
    """Mixin với task-related test helpers"""
    
    def assertTaskStatus(self, task, expected_status):
        """Assert task status"""
        task.refresh_from_db()
        self.assertEqual(task.status, expected_status)
        
    def assertTaskProgress(self, task, expected_progress):
        """Assert task progress"""
        self.assertEqual(task.progress, expected_progress)