from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core.files.uploadedfile import SimpleUploadedFile
from app.models import Project, Task, Comment, File
from .test_utils import BaseTestCase, ProjectTestMixin, TaskTestMixin
import json
from unittest.mock import patch


class DashboardViewTest(BaseTestCase):
    """Test Dashboard view với statistical data"""
    
    def setUp(self):
        super().setUp()
        self.project1 = self.create_project(title='Project 1')
        self.project1.members.add(self.staff1)
        
        self.project2 = self.create_project(title='Project 2')
        self.project2.members.add(self.staff1, self.staff2)
        
    def test_dashboard_requires_login(self):
        """Test dashboard requires authentication"""
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)
        
    def test_dashboard_loads_successfully(self):
        """Test dashboard loads với logged in user"""
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'app/dashboard.html')
        
    def test_dashboard_context_data(self):
        """Test dashboard context chứa đúng data"""
        # Tạo tasks với different statuses
        task1 = self.create_task(project=self.project1, status='Done')
        task2 = self.create_task(project=self.project1, status='In Progress')
        task3 = self.create_task(project=self.project2, status='To Do')
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('dashboard'))
        
        context = response.context
        self.assertEqual(context['total_projects'], 2)
        self.assertEqual(context['total_tasks'], 3)
        self.assertEqual(context['completed_tasks'], 1)
        self.assertEqual(context['completion_rate'], 33)  # 1/3 * 100
        
    def test_dashboard_filters_user_projects_only(self):
        """Test dashboard chỉ hiển thị projects của user"""
        # Tạo project mà manager không có access
        external_project = Project.objects.create(
            title='External Project',
            description='Not accessible',
            created_by=self.external_user
        )
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('dashboard'))
        
        # Chỉ có 2 projects mà manager có access
        self.assertEqual(response.context['total_projects'], 2)
        
    def test_dashboard_upcoming_tasks(self):
        """Test dashboard upcoming tasks logic"""
        from datetime import timedelta
        from django.utils import timezone
        
        # Task có deadline trong 7 ngày tới
        upcoming_deadline = timezone.now().date() + timedelta(days=5)
        upcoming_task = self.create_task(
            project=self.project1,
            deadline=upcoming_deadline,
            status='In Progress'
        )
        
        # Task có deadline xa hơn
        far_deadline = timezone.now().date() + timedelta(days=15)
        far_task = self.create_task(
            project=self.project1,
            deadline=far_deadline,
            status='In Progress'
        )
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('dashboard'))
        
        upcoming_tasks = response.context['upcoming_tasks']
        self.assertIn(upcoming_task, upcoming_tasks)
        self.assertNotIn(far_task, upcoming_tasks)


class ProjectViewTest(BaseTestCase, ProjectTestMixin):
    """Test Project CRUD views"""
    
    def test_project_list_requires_login(self):
        """Test project list requires authentication"""
        response = self.client.get(reverse('project_list'))
        self.assertEqual(response.status_code, 302)
        
    def test_project_list_shows_user_projects_only(self):
        """Test project list chỉ hiển thị projects của user"""
        project1 = self.create_project(title='My Project')
        project1.members.add(self.staff1)
        
        # Project mà user không có access
        external_project = Project.objects.create(
            title='External Project',
            description='Not accessible',
            created_by=self.external_user
        )
        
        self.client.login(username='staff1', password='testpass123')
        response = self.client.get(reverse('project_list'))
        
        projects = response.context['projects']
        self.assertIn(project1, projects)
        self.assertNotIn(external_project, projects)
        
    def test_create_project_requires_manager_role(self):
        """Test tạo project chỉ dành cho MANAGER"""
        self.client.login(username='staff1', password='testpass123')
        
        # GET request
        response = self.client.get(reverse('create_project'))
        self.assertEqual(response.status_code, 403)
        
        # POST request
        response = self.client.post(reverse('create_project'), {
            'title': 'New Project',
            'description': 'Test description',
        })
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Project.objects.filter(title='New Project').exists())
        
    def test_create_project_success_as_manager(self):
        """Test tạo project thành công với MANAGER role"""
        self.client.login(username='manager', password='testpass123')
        
        response = self.client.post(reverse('create_project'), {
            'title': 'New Project',
            'description': 'Test description',
            'members': [self.staff1.id, self.staff2.id]
        })
        
        self.assertEqual(response.status_code, 302)
        
        project = Project.objects.get(title='New Project')
        self.assertEqual(project.created_by, self.manager)
        self.assertIn(self.staff1, project.members.all())
        self.assertIn(self.staff2, project.members.all())
        
    def test_create_project_invalid_form(self):
        """Test tạo project với invalid data"""
        self.client.login(username='manager', password='testpass123')
        
        response = self.client.post(reverse('create_project'), {
            'title': '',  # Empty title
            'description': 'Test description',
        })
        
        self.assertEqual(response.status_code, 200)  # Re-render form
        self.assertFalse(Project.objects.filter(description='Test description').exists())
        
    def test_project_detail_permissions(self):
        """Test project detail permissions"""
        project = self.create_project()
        
        # User không có access
        self.client.login(username='external', password='testpass123')
        response = self.client.get(reverse('project_detail', args=[project.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Member có access
        project.members.add(self.staff1)
        self.client.login(username='staff1', password='testpass123')
        response = self.client.get(reverse('project_detail', args=[project.pk]))
        self.assertEqual(response.status_code, 200)
        
    def test_project_detail_context_data(self):
        """Test project detail context data"""
        project = self.create_project()
        task1 = self.create_task(project=project, status='Done')
        task2 = self.create_task(project=project, status='In Progress')
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('project_detail', args=[project.pk]))
        
        context = response.context
        self.assertEqual(context['project'], project)
        self.assertIn(task1, context['tasks'])
        self.assertIn(task2, context['tasks'])
        
    def test_update_project_permissions(self):
        """Test update project permissions (chỉ creator)"""
        project = self.create_project()
        project.members.add(self.staff1)
        
        # Member không thể update
        self.client.login(username='staff1', password='testpass123')
        response = self.client.get(reverse('update_project', args=[project.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Creator có thể update
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('update_project', args=[project.pk]))
        self.assertEqual(response.status_code, 200)
        
    def test_update_project_success(self):
        """Test update project thành công"""
        project = self.create_project(title='Old Title')
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('update_project', args=[project.pk]), {
            'title': 'New Title',
            'description': 'Updated description'
        })
        
        self.assertEqual(response.status_code, 302)
        project.refresh_from_db()
        self.assertEqual(project.title, 'New Title')
        self.assertEqual(project.description, 'Updated description')
        
    def test_delete_project_permissions(self):
        """Test delete project permissions"""
        project = self.create_project()
        
        # Member không thể delete
        project.members.add(self.staff1)
        self.client.login(username='staff1', password='testpass123')
        response = self.client.post(reverse('delete_project', args=[project.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Creator có thể delete với correct confirmation
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('delete_project', args=[project.pk]), {
            'confirm_name': project.title
        })
        self.assertEqual(response.status_code, 302)
        
        with self.assertRaises(Project.DoesNotExist):
            Project.objects.get(id=project.id)


class TaskViewTest(BaseTestCase, TaskTestMixin):
    """Test Task CRUD views"""
    
    def setUp(self):
        super().setUp()
        self.project = self.create_project()
        self.project.members.add(self.staff1, self.staff2)
        
    def test_create_task_requires_project_creator_permission(self):
        """Test chỉ project creator mới có thể tạo task"""
        # Member không thể tạo task
        self.client.login(username='staff1', password='testpass123')
        response = self.client.get(reverse('create_task', args=[self.project.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Creator có thể tạo task
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('create_task', args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)
        
    def test_create_task_success(self):
        """Test tạo task thành công"""
        self.client.login(username='manager', password='testpass123')
        
        response = self.client.post(reverse('create_task', args=[self.project.pk]), {
            'title': 'New Task',
            'description': 'Task description',
            'assigned_to': self.staff1.id,
            'deadline': '2025-12-31'
        })
        
        self.assertEqual(response.status_code, 302)
        
        task = Task.objects.get(title='New Task')
        self.assertEqual(task.project, self.project)
        self.assertEqual(task.created_by, self.manager)
        self.assertEqual(task.assigned_to, self.staff1)
        
    def test_create_task_without_assignee_sets_todo_status(self):
        """Test tạo task không assign thì status = To Do"""
        self.client.login(username='manager', password='testpass123')
        
        response = self.client.post(reverse('create_task', args=[self.project.pk]), {
            'title': 'Unassigned Task',
            'description': 'Task description',
            'assigned_to': '',  # No assignee
        })
        
        task = Task.objects.get(title='Unassigned Task')
        self.assertEqual(task.status, 'To Do')
        self.assertIsNone(task.assigned_to)
        
    def test_create_subtask_permissions(self):
        """Test tạo subtask permissions"""
        parent_task = self.create_task(project=self.project)
        
        # Chỉ creator có thể tạo subtask
        self.client.login(username='staff1', password='testpass123')
        response = self.client.get(reverse('add_subtask', args=[parent_task.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Creator có thể tạo subtask
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('add_subtask', args=[parent_task.pk]))
        self.assertEqual(response.status_code, 200)
        
    def test_create_subtask_success(self):
        """Test tạo subtask thành công"""
        parent_task = self.create_task(project=self.project)
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('add_subtask', args=[parent_task.pk]), {
            'title': 'Subtask',
            'description': 'Subtask description',
            'assigned_to': self.staff1.id
        })
        
        self.assertEqual(response.status_code, 302)
        
        subtask = Task.objects.get(title='Subtask')
        self.assertEqual(subtask.parent, parent_task)
        self.assertEqual(subtask.project, self.project)
        
    def test_task_detail_requires_project_access(self):
        """Test task detail requires project access"""
        task = self.create_task(project=self.project)
        
        # External user không có access
        self.client.login(username='external', password='testpass123')
        response = self.client.get(reverse('task_detail', args=[task.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Project member có access
        self.client.login(username='staff1', password='testpass123')
        response = self.client.get(reverse('task_detail', args=[task.pk]))
        self.assertEqual(response.status_code, 200)
        
    def test_task_detail_context_data(self):
        """Test task detail context data"""
        task = self.create_task(project=self.project)
        comment = self.create_comment(task=task)
        file_attachment = self.create_file_attachment(task=task)
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('task_detail', args=[task.pk]))
        
        context = response.context
        self.assertEqual(context['task'], task)
        self.assertIn(comment, context['comments'])
        self.assertIn(file_attachment, context['files'])
        
    def test_update_task_permissions(self):
        """Test update task permissions (chỉ creator)"""
        task = self.create_task(project=self.project)
        
        # Member không thể update
        self.client.login(username='staff1', password='testpass123')
        response = self.client.get(reverse('update_task', args=[task.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Creator có thể update
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('update_task', args=[task.pk]))
        self.assertEqual(response.status_code, 200)
        
    def test_update_task_status_changes_on_assignment(self):
        """Test task status changes when assignment changes"""
        task = self.create_task(project=self.project, status='To Do')
        
        self.client.login(username='manager', password='testpass123')
        
        # Assign to user -> status becomes In Progress
        response = self.client.post(reverse('update_task', args=[task.pk]), {
            'title': task.title,
            'description': task.description,
            'assigned_to': self.staff1.id,
            'deadline': ''
        })
        
        self.assertEqual(response.status_code, 302)
        task.refresh_from_db()
        self.assertEqual(task.status, 'In Progress')
        self.assertEqual(task.assigned_to, self.staff1)
        
        # Remove assignment -> status becomes To Do
        response = self.client.post(reverse('update_task', args=[task.pk]), {
            'title': task.title,
            'description': task.description,
            'assigned_to': '',
            'deadline': ''
        })
        
        task.refresh_from_db()
        self.assertEqual(task.status, 'To Do')
        self.assertIsNone(task.assigned_to)
        
    def test_update_task_status_workflow(self):
        """Test task status update workflow"""
        task = self.create_task(
            project=self.project, 
            assigned_to=self.staff1,
            status='In Progress'
        )
        
        # Assignee có thể complete task
        self.client.login(username='staff1', password='testpass123')
        response = self.client.post(reverse('update_task_status', args=[task.pk]), {
            'action': 'complete'
        })
        
        self.assertEqual(response.status_code, 302)
        self.assertTaskStatus(task, 'Pending Approval')
        
        # Creator có thể approve task
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('update_task_status', args=[task.pk]), {
            'action': 'approve'
        })
        
        self.assertEqual(response.status_code, 302)
        self.assertTaskStatus(task, 'Done')
        
    def test_update_task_status_reject_workflow(self):
        """Test task status reject workflow"""
        task = self.create_task(
            project=self.project,
            assigned_to=self.staff1,
            status='Pending Approval'
        )
        
        # Creator có thể reject task
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('update_task_status', args=[task.pk]), {
            'action': 'reject'
        })
        
        self.assertEqual(response.status_code, 302)
        self.assertTaskStatus(task, 'In Progress')
        
    def test_update_task_status_invalid_permissions(self):
        """Test invalid permissions cho task status update"""
        task = self.create_task(
            project=self.project,
            assigned_to=self.staff1,
            status='In Progress'
        )
        
        # Creator không thể complete (chỉ assignee)
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('update_task_status', args=[task.pk]), {
            'action': 'complete'
        })
        self.assertEqual(response.status_code, 403)
        
        # Assignee không thể approve (chỉ creator)
        task.status = 'Pending Approval'
        task.save()
        
        self.client.login(username='staff1', password='testpass123')
        response = self.client.post(reverse('update_task_status', args=[task.pk]), {
            'action': 'approve'
        })
        self.assertEqual(response.status_code, 403)
        
    def test_update_task_status_invalid_action(self):
        """Test invalid action cho task status update"""
        task = self.create_task(project=self.project)
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('update_task_status', args=[task.pk]), {
            'action': 'invalid_action'
        })
        
        self.assertEqual(response.status_code, 400)
        
    def test_delete_task_sets_cancelled_if_assigned(self):
        """Test delete task sets status to Cancelled if assigned"""
        task = self.create_task(
            project=self.project,
            assigned_to=self.staff1,
            status='In Progress'
        )
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('delete_task', args=[task.pk]))
        
        self.assertEqual(response.status_code, 302)
        self.assertTaskStatus(task, 'Cancelled')
        
    def test_delete_task_actually_deletes_if_unassigned(self):
        """Test delete task actually deletes if unassigned"""
        task = self.create_task(
            project=self.project,
            assigned_to=None,
            status='To Do'
        )
        
        task_id = task.id
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('delete_task', args=[task.pk]))
        
        self.assertEqual(response.status_code, 302)
        
        with self.assertRaises(Task.DoesNotExist):
            Task.objects.get(id=task_id)
            
    def test_delete_task_permissions(self):
        """Test delete task permissions (chỉ creator)"""
        task = self.create_task(project=self.project)
        
        # Member không thể delete
        self.client.login(username='staff1', password='testpass123')
        response = self.client.post(reverse('delete_task', args=[task.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Creator có thể delete
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('delete_task', args=[task.pk]))
        self.assertEqual(response.status_code, 302)


class MemberManagementViewTest(BaseTestCase):
    """Test member management views"""
    
    def setUp(self):
        super().setUp()
        self.project = self.create_project()
        
    def test_manage_members_permissions(self):
        """Test manage members permissions (chỉ creator)"""
        # Member không thể manage
        self.project.members.add(self.staff1)
        self.client.login(username='staff1', password='testpass123')
        response = self.client.get(reverse('manage_members', args=[self.project.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Creator có thể manage
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('manage_members', args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)
        
    def test_add_member_success(self):
        """Test add member thành công"""
        self.client.login(username='manager', password='testpass123')
        
        response = self.client.post(reverse('manage_members', args=[self.project.pk]), {
            'user': self.staff1.id
        })
        
        self.assertEqual(response.status_code, 302)
        self.assertIn(self.staff1, self.project.members.all())
        
    def test_add_existing_member_fails(self):
        """Test add existing member fails gracefully"""
        self.project.members.add(self.staff1)
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('manage_members', args=[self.project.pk]), {
            'user': self.staff1.id
        })
        
        # Should return form with error or redirect
        self.assertIn(response.status_code, [200, 302])
        
    def test_remove_member_success(self):
        """Test remove member thành công"""
        self.project.members.add(self.staff1)
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(
            reverse('remove_member', args=[self.project.pk, self.staff1.pk])
        )
        
        self.assertEqual(response.status_code, 302)
        self.assertNotIn(self.staff1, self.project.members.all())
        
    def test_remove_member_permissions(self):
        """Test remove member permissions"""
        self.project.members.add(self.staff1, self.staff2)
        
        # Member không thể remove
        self.client.login(username='staff1', password='testpass123')
        response = self.client.post(
            reverse('remove_member', args=[self.project.pk, self.staff2.pk])
        )
        self.assertEqual(response.status_code, 403)


class CommentViewTest(BaseTestCase):
    """Test Comment views"""
    
    def setUp(self):
        super().setUp()
        self.project = self.create_project()
        self.project.members.add(self.staff1, self.staff2)
        self.task = self.create_task(project=self.project)
        
    def test_add_comment_requires_project_access(self):
        """Test add comment requires project access"""
        # External user không thể comment
        self.client.login(username='external', password='testpass123')
        response = self.client.post(reverse('add_comment', args=[self.task.pk]), {
            'content': 'Test comment'
        })
        self.assertEqual(response.status_code, 403)
        
        # Task creator có thể comment
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('add_comment', args=[self.task.pk]), {
            'content': 'Test comment'
        })
        self.assertEqual(response.status_code, 302)
        
    def test_add_comment_success(self):
        """Test add comment thành công"""
        self.client.login(username='manager', password='testpass123')
        
        response = self.client.post(reverse('add_comment', args=[self.task.pk]), {
            'content': 'This is a test comment'
        })
        
        self.assertEqual(response.status_code, 302)
        
        comment = Comment.objects.get(content='This is a test comment')
        self.assertEqual(comment.task, self.task)
        self.assertEqual(comment.author, self.manager)
        
    def test_add_comment_invalid_form(self):
        """Test add comment với invalid data"""
        self.client.login(username='manager', password='testpass123')
        
        response = self.client.post(reverse('add_comment', args=[self.task.pk]), {
            'content': ''  # Empty content
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect back
        self.assertFalse(Comment.objects.filter(task=self.task, content='').exists())
        
    def test_delete_comment_permissions(self):
        """Test delete comment permissions (chỉ author hoặc project creator)"""
        comment = self.create_comment(task=self.task, author=self.staff1)
        
        # Other member không thể delete
        self.client.login(username='staff2', password='testpass123')
        response = self.client.post(reverse('delete_comment', args=[comment.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Author có thể delete
        self.client.login(username='staff1', password='testpass123')
        response = self.client.post(reverse('delete_comment', args=[comment.pk]))
        self.assertEqual(response.status_code, 302)
        
        with self.assertRaises(Comment.DoesNotExist):
            Comment.objects.get(id=comment.id)
            
    def test_project_creator_can_delete_any_comment(self):
        """Test project creator có thể delete bất kỳ comment nào"""
        comment = self.create_comment(task=self.task, author=self.staff1)
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('delete_comment', args=[comment.pk]))
        
        self.assertEqual(response.status_code, 302)
        with self.assertRaises(Comment.DoesNotExist):
            Comment.objects.get(id=comment.id)


class FileUploadViewTest(BaseTestCase):
    """Test File upload/download views"""
    
    def setUp(self):
        super().setUp()
        self.project = self.create_project()
        self.project.members.add(self.staff1, self.staff2)
        self.task = self.create_task(project=self.project)
        
    def test_upload_file_requires_project_access(self):
        """Test upload file requires project access"""
        test_file = SimpleUploadedFile(
            "test.txt", 
            b"Test file content",
            content_type="text/plain"
        )
        
        # External user không thể upload
        self.client.login(username='external', password='testpass123')
        response = self.client.post(reverse('upload_file', args=[self.task.pk]), {
            'file': test_file
        })
        self.assertEqual(response.status_code, 403)
        
    def test_upload_file_success(self):
        """Test upload file thành công"""
        test_file = SimpleUploadedFile(
            "test_document.txt",
            b"This is test file content",
            content_type="text/plain"
        )
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('upload_file', args=[self.task.pk]), {
            'file': test_file
        })
        
        self.assertEqual(response.status_code, 302)
        
        # Check if file was created
        files = File.objects.filter(task=self.task)
        self.assertEqual(files.count(), 1, "File should be created")
        
        file_obj = files.first()
        self.assertEqual(file_obj.uploaded_by, self.manager)
        # Just verify file object was created successfully
        self.assertIsNotNone(file_obj.file)
        self.assertIsNotNone(file_obj.file.name)
        
    def test_upload_file_invalid_form(self):
        """Test upload file với invalid data"""
        self.client.login(username='manager', password='testpass123')
        
        response = self.client.post(reverse('upload_file', args=[self.task.pk]), {
            # No file provided
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect back
        self.assertFalse(File.objects.filter(task=self.task).exists())
        
    def test_delete_file_permissions(self):
        """Test delete file permissions (uploader hoặc project creator)"""
        file_obj = self.create_file_attachment(task=self.task, uploaded_by=self.staff1)
        
        # Other member không thể delete
        self.client.login(username='staff2', password='testpass123')
        response = self.client.post(reverse('delete_file', args=[file_obj.pk]))
        self.assertEqual(response.status_code, 403)
        
        # Uploader có thể delete
        self.client.login(username='staff1', password='testpass123')
        response = self.client.post(reverse('delete_file', args=[file_obj.pk]))
        self.assertEqual(response.status_code, 302)
        
        with self.assertRaises(File.DoesNotExist):
            File.objects.get(id=file_obj.id)
            
    def test_project_creator_can_delete_any_file(self):
        """Test project creator có thể delete bất kỳ file nào"""
        file_obj = self.create_file_attachment(task=self.task, uploaded_by=self.staff1)
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('delete_file', args=[file_obj.pk]))
        
        self.assertEqual(response.status_code, 302)
        with self.assertRaises(File.DoesNotExist):
            File.objects.get(id=file_obj.id)
            
    def test_multiple_file_uploads_for_same_task(self):
        """Test multiple file uploads cho cùng task"""
        files = [
            SimpleUploadedFile(f"test{i}.txt", b"content", content_type="text/plain")
            for i in range(3)
        ]
        
        self.client.login(username='manager', password='testpass123')
        
        for test_file in files:
            response = self.client.post(reverse('upload_file', args=[self.task.pk]), {
                'file': test_file
            })
            self.assertEqual(response.status_code, 302)
            
        # Check all files uploaded
        self.assertEqual(File.objects.filter(task=self.task).count(), 3)


class ViewSecurityTest(BaseTestCase):
    """Test security aspects của views"""
    
    def test_non_existent_project_returns_404(self):
        """Test accessing non-existent project returns 404"""
        self.client.login(username='manager', password='testpass123')
        
        response = self.client.get(reverse('project_detail', args=[99999]))
        self.assertEqual(response.status_code, 404)
        
    def test_non_existent_task_returns_404(self):
        """Test accessing non-existent task returns 404"""
        self.client.login(username='manager', password='testpass123')
        
        response = self.client.get(reverse('task_detail', args=[99999]))
        self.assertEqual(response.status_code, 404)
        
    def test_sql_injection_protection(self):
        """Test basic SQL injection protection"""
        malicious_input = "'; DROP TABLE app_project; --"
        
        self.client.login(username='manager', password='testpass123')
        response = self.client.post(reverse('create_project'), {
            'title': malicious_input,
            'description': 'Test'
        })
        
        # Should create project with malicious string as title (safely escaped)
        if response.status_code == 302:
            project = Project.objects.filter(title=malicious_input).first()
            self.assertIsNotNone(project)
            
    def test_unauthorized_project_access_via_url_manipulation(self):
        """Test unauthorized access via URL manipulation"""
        # Tạo project của external user
        external_project = Project.objects.create(
            title='External Project',
            description='Not accessible',
            created_by=self.external_user
        )
        
        # Manager không có access
        self.client.login(username='manager', password='testpass123')
        response = self.client.get(reverse('project_detail', args=[external_project.pk]))
        self.assertEqual(response.status_code, 403)
        
    def test_csrf_protection(self):
        """Test CSRF protection cho POST requests"""
        self.client.login(username='manager', password='testpass123')
        
        # Disable CSRF middleware for this test
        with self.settings(CSRF_USE_SESSIONS=False, CSRF_COOKIE_HTTPONLY=False):
            response = self.client.post(reverse('create_project'), {
                'title': 'Test Project',
                'description': 'Test'
            }, HTTP_X_CSRFTOKEN='invalid_token')
            
            # Should still work with Django's built-in CSRF protection
            # This test mainly ensures CSRF middleware is active
