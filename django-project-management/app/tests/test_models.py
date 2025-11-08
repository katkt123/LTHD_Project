from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.utils import IntegrityError
from django.db import transaction
from app.models import Project, Task, Comment, File, Profile, STATUS_CHOICES
from django.utils import timezone
from datetime import timedelta, date
from .test_utils import BaseTestCase, ProjectTestMixin, TaskTestMixin
from django.core.files.uploadedfile import SimpleUploadedFile


class ProfileModelTest(BaseTestCase):
    """Test Profile model và signals"""
    
    def test_profile_created_automatically_for_new_user(self):
        """Test Profile được tạo tự động khi tạo User mới"""
        user = User.objects.create_user(username='newuser', password='pass')
        self.assertTrue(hasattr(user, 'profile'))
        self.assertEqual(user.profile.role, 'STAFF')
        
    def test_profile_not_created_for_superuser(self):
        """Test Profile không được tạo cho superuser"""
        superuser = User.objects.create_superuser(username='admin', password='pass')
        with self.assertRaises(Profile.DoesNotExist):
            superuser.profile
            
    def test_profile_str_method(self):
        """Test Profile __str__ method"""
        self.assertEqual(str(self.manager.profile), 'manager')
        
    def test_role_choices_validation(self):
        """Test role choices validation"""
        profile = self.manager.profile
        profile.role = 'INVALID'
        with self.assertRaises(ValidationError):
            profile.full_clean()


class ProjectModelTest(BaseTestCase, ProjectTestMixin):
    """Test Project model với các relationships"""
    
    def test_project_str_method(self):
        """Test Project __str__ method"""
        project = self.create_project(title='My Project')
        self.assertEqual(str(project), 'My Project')
        
    def test_project_title_max_length(self):
        """Test Project title max length validation"""
        with self.assertRaises(ValidationError):
            project = Project(
                title='x' * 201,
                description='test',
                created_by=self.manager
            )
            project.full_clean()
            
    def test_project_created_by_relationship(self):
        """Test Project created_by relationship"""
        project = self.create_project()
        self.assertEqual(project.created_by, self.manager)
        self.assertIn(project, self.manager.created_projects.all())
        
    def test_project_members_relationship(self):
        """Test Project members many-to-many relationship"""
        project = self.create_project()
        project.members.add(self.staff1, self.staff2)
        
        self.assertEqual(project.members.count(), 3)  # manager + staff1 + staff2
        self.assertIn(project, self.staff1.projects.all())
        self.assertIn(project, self.staff2.projects.all())
        
    def test_project_cascade_deletion(self):
        """Test Project deletion cascades properly"""
        project = self.create_project()
        task = self.create_task(project=project)
        
        project_id = project.id
        task_id = task.id
        
        project.delete()
        
        with self.assertRaises(Project.DoesNotExist):
            Project.objects.get(id=project_id)
        with self.assertRaises(Task.DoesNotExist):
            Task.objects.get(id=task_id)


class TaskModelTest(BaseTestCase, TaskTestMixin):
    """Test Task model với complex logic"""
    
    def setUp(self):
        super().setUp()
        self.project = self.create_project()
        self.project.members.add(self.staff1, self.staff2)
    
    def test_task_str_method(self):
        """Test Task __str__ method"""
        task = self.create_task(title='My Task')
        self.assertEqual(str(task), 'My Task')
        
    def test_task_default_status(self):
        """Test Task default status"""
        task = self.create_task()
        self.assertEqual(task.status, 'To Do')
        
    def test_task_status_choices_validation(self):
        """Test Task status choices validation"""
        task = self.create_task()
        task.status = 'INVALID_STATUS'
        with self.assertRaises(ValidationError):
            task.full_clean()
            
    def test_task_title_max_length(self):
        """Test Task title max length validation"""
        with self.assertRaises(ValidationError):
            task = Task(
                project=self.project,
                title='x' * 201,
                description='test',
                created_by=self.manager
            )
            task.full_clean()
            
    def test_task_assigned_to_relationship(self):
        """Test Task assigned_to relationship"""
        task = self.create_task(assigned_to=self.staff1)
        self.assertEqual(task.assigned_to, self.staff1)
        self.assertIn(task, self.staff1.assigned_tasks.all())
        
    def test_task_assigned_to_set_null_on_user_delete(self):
        """Test assigned_to becomes null when user deleted"""
        task = self.create_task(assigned_to=self.staff1)
        self.staff1.delete()
        task.refresh_from_db()
        self.assertIsNone(task.assigned_to)
        
    def test_task_parent_child_relationship(self):
        """Test Task parent-child relationship"""
        parent = self.create_task(title='Parent Task')
        child1 = self.create_task(title='Child 1', parent=parent)
        child2 = self.create_task(title='Child 2', parent=parent)
        
        self.assertEqual(child1.parent, parent)
        self.assertEqual(child2.parent, parent)
        self.assertEqual(parent.subtasks.count(), 2)
        self.assertIn(child1, parent.subtasks.all())
        self.assertIn(child2, parent.subtasks.all())
        
    def test_task_parent_cascade_deletion(self):
        """Test subtasks deleted when parent deleted"""
        parent = self.create_task(title='Parent')
        child = self.create_task(title='Child', parent=parent)
        
        child_id = child.id
        parent.delete()
        
        with self.assertRaises(Task.DoesNotExist):
            Task.objects.get(id=child_id)
    
    def test_progress_calculation_no_subtasks_done(self):
        """Test progress calculation cho task Done không có subtasks"""
        task = self.create_task(status='Done')
        self.assertEqual(task.progress, 100)
        
    def test_progress_calculation_no_subtasks_cancelled(self):
        """Test progress calculation cho task Cancelled không có subtasks"""
        task = self.create_task(status='Cancelled')
        self.assertEqual(task.progress, 0)
        
    def test_progress_calculation_no_subtasks_other_status(self):
        """Test progress calculation cho task khác Done/Cancelled không có subtasks"""
        for status, _ in STATUS_CHOICES:
            if status not in ['Done', 'Cancelled']:
                task = self.create_task(status=status)
                self.assertEqual(task.progress, 0)
                
    def test_progress_calculation_with_subtasks(self):
        """Test progress calculation với subtasks"""
        parent = self.create_task(title='Parent')
        
        # Tạo 4 subtasks: 2 Done, 1 In Progress, 1 Cancelled
        self.create_task(title='Done 1', parent=parent, status='Done')
        self.create_task(title='Done 2', parent=parent, status='Done') 
        self.create_task(title='In Progress', parent=parent, status='In Progress')
        self.create_task(title='Cancelled', parent=parent, status='Cancelled')
        
        # Active subtasks: 3 (exclude Cancelled)
        # Completed subtasks: 2 
        # Progress: 2/3 * 100 = 66.67 -> 66 (int)
        self.assertEqual(parent.progress, 66)
        
    def test_progress_calculation_all_subtasks_cancelled(self):
        """Test progress calculation khi tất cả subtasks bị cancelled"""
        parent = self.create_task(title='Parent')
        self.create_task(title='Cancelled 1', parent=parent, status='Cancelled')
        self.create_task(title='Cancelled 2', parent=parent, status='Cancelled')
        
        self.assertEqual(parent.progress, 0)
        
    def test_is_overdue_with_deadline_passed(self):
        """Test is_overdue property với deadline đã qua"""
        yesterday = timezone.now().date() - timedelta(days=1)
        task = self.create_task(deadline=yesterday, status='In Progress')
        self.assertTrue(task.is_overdue)
        
    def test_is_overdue_with_deadline_future(self):
        """Test is_overdue property với deadline trong tương lai"""
        tomorrow = timezone.now().date() + timedelta(days=1)
        task = self.create_task(deadline=tomorrow, status='In Progress')
        self.assertFalse(task.is_overdue)
        
    def test_is_overdue_with_completed_task(self):
        """Test is_overdue property với task đã hoàn thành"""
        yesterday = timezone.now().date() - timedelta(days=1)
        task = self.create_task(deadline=yesterday, status='Done')
        self.assertFalse(task.is_overdue)
        
    def test_is_overdue_with_cancelled_task(self):
        """Test is_overdue property với task bị hủy"""
        yesterday = timezone.now().date() - timedelta(days=1)
        task = self.create_task(deadline=yesterday, status='Cancelled')
        self.assertFalse(task.is_overdue)
        
    def test_is_overdue_no_deadline(self):
        """Test is_overdue property với task không có deadline"""
        task = self.create_task(deadline=None, status='In Progress')
        self.assertFalse(task.is_overdue)


class CommentModelTest(BaseTestCase):
    """Test Comment model"""
    
    def setUp(self):
        super().setUp()
        self.task = self.create_task()
        
    def test_comment_str_method(self):
        """Test Comment __str__ method"""
        comment = self.create_comment(self.task)
        expected = f"Bình luận của {self.manager.username} trên công việc '{self.task.title}'"
        self.assertEqual(str(comment), expected)
        
    def test_comment_task_relationship(self):
        """Test Comment task relationship"""
        comment = self.create_comment(self.task)
        self.assertEqual(comment.task, self.task)
        self.assertIn(comment, self.task.comments.all())
        
    def test_comment_author_relationship(self):
        """Test Comment author relationship"""
        comment = self.create_comment(self.task, author=self.staff1)
        self.assertEqual(comment.author, self.staff1)
        self.assertIn(comment, self.staff1.comments.all())
        
    def test_comment_cascade_deletion_with_task(self):
        """Test Comment deleted when task deleted"""
        comment = self.create_comment(self.task)
        comment_id = comment.id
        
        self.task.delete()
        
        with self.assertRaises(Comment.DoesNotExist):
            Comment.objects.get(id=comment_id)
            
    def test_comment_cascade_deletion_with_user(self):
        """Test Comment deleted when user deleted"""
        comment = self.create_comment(self.task, author=self.staff1)
        comment_id = comment.id
        
        self.staff1.delete()
        
        with self.assertRaises(Comment.DoesNotExist):
            Comment.objects.get(id=comment_id)


class FileModelTest(BaseTestCase):
    """Test File model"""
    
    def setUp(self):
        super().setUp()
        self.task = self.create_task()
        
    def test_file_str_method(self):
        """Test File __str__ method"""
        file_obj = self.create_file_attachment(self.task)
        self.assertEqual(str(file_obj), file_obj.file.name)
        
    def test_file_filename_method(self):
        """Test File filename method"""
        file_obj = self.create_file_attachment(self.task)
        expected_filename = file_obj.file.name.split('/')[-1]
        self.assertEqual(file_obj.filename(), expected_filename)
        
    def test_file_task_relationship(self):
        """Test File task relationship"""
        file_obj = self.create_file_attachment(self.task)
        self.assertEqual(file_obj.task, self.task)
        self.assertIn(file_obj, self.task.files.all())
        
    def test_file_uploaded_by_relationship(self):
        """Test File uploaded_by relationship"""
        file_obj = self.create_file_attachment(self.task, uploaded_by=self.staff1)
        self.assertEqual(file_obj.uploaded_by, self.staff1)
        
    def test_file_cascade_deletion_with_task(self):
        """Test File deleted when task deleted"""
        file_obj = self.create_file_attachment(self.task)
        file_id = file_obj.id
        
        self.task.delete()
        
        with self.assertRaises(File.DoesNotExist):
            File.objects.get(id=file_id)

