from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from app.forms import (
    ProjectCreateForm, ProjectUpdateForm, TaskCreateForm, 
    TaskUpdateForm, SubTaskForm, CommentForm, FileUploadForm, 
    ProjectMemberForm
)
from app.models import Project, Task
from .test_utils import BaseTestCase


class ProjectCreateFormTest(BaseTestCase):
    """Test ProjectCreateForm"""
    
    def test_valid_form_data(self):
        """Test form với valid data"""
        form = ProjectCreateForm(
            data={
                'title': 'Test Project',
                'description': 'Test description',
                'members': [self.staff1.id, self.staff2.id]
            },
            user=self.manager
        )
        self.assertTrue(form.is_valid())
        
    def test_empty_title_invalid(self):
        """Test form với empty title"""
        form = ProjectCreateForm(
            data={
                'title': '',
                'description': 'Test description'
            },
            user=self.manager
        )
        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)
        
    def test_title_max_length_validation(self):
        """Test title max length validation"""
        form = ProjectCreateForm(
            data={
                'title': 'x' * 201,
                'description': 'Test description'
            },
            user=self.manager
        )
        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)
        
    def test_members_queryset_excludes_current_user(self):
        """Test members queryset excludes current user"""
        form = ProjectCreateForm(user=self.manager)
        members_qs = form.fields['members'].queryset
        
        self.assertNotIn(self.manager, members_qs)
        self.assertIn(self.staff1, members_qs)
        self.assertIn(self.staff2, members_qs)
        
    def test_members_queryset_excludes_superusers(self):
        """Test members queryset excludes superusers"""
        superuser = User.objects.create_superuser(
            username='admin',
            email='admin@test.com',
            password='admin123'
        )
        
        form = ProjectCreateForm(user=self.manager)
        members_qs = form.fields['members'].queryset
        
        self.assertNotIn(superuser, members_qs)
        
    def test_members_field_not_required(self):
        """Test members field is not required"""
        form = ProjectCreateForm(
            data={
                'title': 'Test Project',
                'description': 'Test description'
            },
            user=self.manager
        )
        self.assertTrue(form.is_valid())
        
    def test_form_save_method(self):
        """Test form save method"""
        form = ProjectCreateForm(
            data={
                'title': 'Test Project',
                'description': 'Test description',
                'members': [self.staff1.id]
            },
            user=self.manager
        )
        
        self.assertTrue(form.is_valid())
        project = form.save(commit=False)
        self.assertEqual(project.title, 'Test Project')
        self.assertEqual(project.description, 'Test description')


class ProjectUpdateFormTest(BaseTestCase):
    """Test ProjectUpdateForm"""
    
    def setUp(self):
        super().setUp()
        self.project = self.create_project()
        
    def test_valid_update_form(self):
        """Test valid update form"""
        form = ProjectUpdateForm(
            data={
                'title': 'Updated Project',
                'description': 'Updated description'
            },
            instance=self.project
        )
        self.assertTrue(form.is_valid())
        
    def test_update_form_fields(self):
        """Test update form chỉ có title và description"""
        form = ProjectUpdateForm(instance=self.project)
        expected_fields = {'title', 'description'}
        self.assertEqual(set(form.fields.keys()), expected_fields)


class TaskCreateFormTest(BaseTestCase):
    """Test TaskCreateForm"""
    
    def setUp(self):
        super().setUp()
        self.project = self.create_project()
        self.project.members.add(self.staff1, self.staff2)
        
    def test_valid_task_form(self):
        """Test valid task form"""
        form = TaskCreateForm(
            data={
                'title': 'Test Task',
                'description': 'Task description',
                'assigned_to': self.staff1.id,
                'deadline': '2025-12-31'
            },
            project=self.project,
            user=self.manager
        )
        self.assertTrue(form.is_valid())
        
    def test_empty_title_invalid(self):
        """Test empty title invalid"""
        form = TaskCreateForm(
            data={
                'title': '',
                'description': 'Task description'
            },
            project=self.project,
            user=self.manager
        )
        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)
        
    def test_assigned_to_choices_are_project_members(self):
        """Test assigned_to choices are project members only"""
        form = TaskCreateForm(project=self.project, user=self.manager)
        assigned_to_qs = form.fields['assigned_to'].queryset
        
        self.assertIn(self.manager, assigned_to_qs)
        self.assertIn(self.staff1, assigned_to_qs)
        self.assertIn(self.staff2, assigned_to_qs)
        self.assertNotIn(self.external_user, assigned_to_qs)
        
    def test_assigned_to_field_not_required(self):
        """Test assigned_to field is not required"""
        form = TaskCreateForm(
            data={
                'title': 'Test Task',
                'description': 'Task description'
            },
            project=self.project,
            user=self.manager
        )
        self.assertTrue(form.is_valid())
        
    def test_deadline_field_format(self):
        """Test deadline field format validation"""
        form = TaskCreateForm(
            data={
                'title': 'Test Task',
                'description': 'Task description',
                'deadline': 'invalid-date'
            },
            project=self.project,
            user=self.manager
        )
        self.assertFalse(form.is_valid())
        self.assertIn('deadline', form.errors)


class TaskUpdateFormTest(BaseTestCase):
    """Test TaskUpdateForm"""
    
    def setUp(self):
        super().setUp()
        self.project = self.create_project()
        self.project.members.add(self.staff1, self.staff2)
        self.task = self.create_task(project=self.project)
        
    def test_valid_update_form(self):
        """Test valid update form"""
        form = TaskUpdateForm(
            data={
                'title': 'Updated Task',
                'description': 'Updated description',
                'assigned_to': self.staff1.id,
                'deadline': '2025-12-31'
            },
            project=self.project,
            user=self.manager,
            instance=self.task
        )
        self.assertTrue(form.is_valid())
        
    def test_update_form_maintains_project_member_choices(self):
        """Test update form maintains project member choices"""
        form = TaskUpdateForm(
            project=self.project,
            user=self.manager,
            instance=self.task
        )
        assigned_to_qs = form.fields['assigned_to'].queryset
        
        self.assertIn(self.manager, assigned_to_qs)
        self.assertIn(self.staff1, assigned_to_qs)
        self.assertNotIn(self.external_user, assigned_to_qs)


class SubTaskFormTest(BaseTestCase):
    """Test SubTaskForm"""
    
    def setUp(self):
        super().setUp()
        self.project = self.create_project()
        self.project.members.add(self.staff1, self.staff2)
        self.parent_task = self.create_task(project=self.project)
        
    def test_valid_subtask_form(self):
        """Test valid subtask form"""
        form = SubTaskForm(
            data={
                'title': 'Subtask',
                'description': 'Subtask description',
                'assigned_to': self.staff1.id
            },
            project=self.project,
            user=self.manager
        )
        self.assertTrue(form.is_valid())
        
    def test_subtask_form_inherits_from_task_form(self):
        """Test subtask form có cùng behavior với TaskCreateForm"""
        form = SubTaskForm(project=self.project, user=self.manager)
        
        # Should have same fields as TaskCreateForm
        self.assertIn('title', form.fields)
        self.assertIn('description', form.fields)
        self.assertIn('assigned_to', form.fields)
        
    def test_subtask_assigned_to_choices(self):
        """Test subtask assigned_to choices"""
        form = SubTaskForm(project=self.project, user=self.manager)
        assigned_to_qs = form.fields['assigned_to'].queryset
        
        self.assertIn(self.manager, assigned_to_qs)
        self.assertIn(self.staff1, assigned_to_qs)
        self.assertNotIn(self.external_user, assigned_to_qs)


class CommentFormTest(BaseTestCase):
    """Test CommentForm"""
    
    def test_valid_comment_form(self):
        """Test valid comment form"""
        form = CommentForm(data={
            'content': 'This is a test comment'
        })
        self.assertTrue(form.is_valid())
        
    def test_empty_content_invalid(self):
        """Test empty content invalid"""
        form = CommentForm(data={
            'content': ''
        })
        self.assertFalse(form.is_valid())
        self.assertIn('content', form.errors)
        
    def test_comment_content_widget(self):
        """Test comment content widget is textarea"""
        form = CommentForm()
        self.assertEqual(
            form.fields['content'].widget.__class__.__name__, 
            'Textarea'
        )


class FileUploadFormTest(BaseTestCase):
    """Test FileUploadForm"""
    
    def test_valid_file_form(self):
        """Test valid file form"""
        test_file = SimpleUploadedFile(
            "test.txt",
            b"Test file content",
            content_type="text/plain"
        )
        
        form = FileUploadForm(
            data={},
            files={'file': test_file}
        )
        self.assertTrue(form.is_valid())
        
    def test_no_file_invalid(self):
        """Test no file invalid"""
        form = FileUploadForm(data={})
        self.assertFalse(form.is_valid())
        self.assertIn('file', form.errors)
        
    def test_file_widget_attributes(self):
        """Test file widget có correct attributes"""
        form = FileUploadForm()
        file_widget = form.fields['file'].widget
        
        self.assertEqual(file_widget.__class__.__name__, 'FileInput')


class ProjectMemberFormTest(BaseTestCase):
    """Test ProjectMemberForm"""
    
    def setUp(self):
        super().setUp()
        self.project = self.create_project()
        self.project.members.add(self.staff1)
        
    def test_valid_member_form(self):
        """Test valid member form"""
        form = ProjectMemberForm(
            data={'user': self.staff2.id},
            project=self.project
        )
        self.assertTrue(form.is_valid())
        
    def test_no_user_selected_invalid(self):
        """Test no user selected invalid"""
        form = ProjectMemberForm(
            data={},
            project=self.project
        )
        self.assertFalse(form.is_valid())
        self.assertIn('user', form.errors)
        
    def test_excludes_existing_members(self):
        """Test form excludes existing members"""
        form = ProjectMemberForm(project=self.project)
        user_qs = form.fields['user'].queryset
        
        # Existing members should be excluded
        self.assertNotIn(self.manager, user_qs)  # creator
        self.assertNotIn(self.staff1, user_qs)   # member
        
        # Non-members should be included
        self.assertIn(self.staff2, user_qs)
        self.assertIn(self.external_user, user_qs)
        
    def test_excludes_superusers(self):
        """Test form excludes superusers"""
        superuser = User.objects.create_superuser(
            username='admin',
            email='admin@test.com', 
            password='admin123'
        )
        
        form = ProjectMemberForm(project=self.project)
        user_qs = form.fields['user'].queryset
        
        self.assertNotIn(superuser, user_qs)


class FormWidgetTest(BaseTestCase):
    """Test form widgets và styling"""
    
    def test_project_form_widgets_have_css_classes(self):
        """Test project form widgets có CSS classes"""
        form = ProjectCreateForm(user=self.manager)
        
        title_widget = form.fields['title'].widget
        description_widget = form.fields['description'].widget
        
        self.assertIn('form-control', title_widget.attrs.get('class', ''))
        self.assertIn('form-control', description_widget.attrs.get('class', ''))
        
    def test_task_form_widgets_have_css_classes(self):
        """Test task form widgets có CSS classes"""
        project = self.create_project()
        form = TaskCreateForm(project=project, user=self.manager)
        
        title_widget = form.fields['title'].widget
        description_widget = form.fields['description'].widget
        
        self.assertIn('form-control', title_widget.attrs.get('class', ''))
        self.assertIn('form-control', description_widget.attrs.get('class', ''))
        
    def test_form_help_texts_exist(self):
        """Test forms có help texts"""
        form = ProjectCreateForm(user=self.manager)
        
        self.assertIsNotNone(form.fields['title'].help_text)
        self.assertIsNotNone(form.fields['description'].help_text)
        self.assertIsNotNone(form.fields['members'].help_text)
        
    def test_form_labels_are_localized(self):
        """Test form labels are in Vietnamese"""
        form = ProjectCreateForm(user=self.manager)
        
        self.assertEqual(form.fields['title'].label, 'Tên dự án')
        self.assertEqual(form.fields['description'].label, 'Mô tả')
        self.assertEqual(form.fields['members'].label, 'Thành viên')


class FormValidationTest(BaseTestCase):
    """Test form validation edge cases"""
    
    def test_project_form_with_special_characters(self):
        """Test project form với special characters"""
        form = ProjectCreateForm(
            data={
                'title': 'Dự án với ký tự đặc biệt: <>&"\'',
                'description': 'Mô tả có HTML <script>alert("xss")</script>'
            },
            user=self.manager
        )
        self.assertTrue(form.is_valid())
        
    def test_task_form_deadline_in_past(self):
        """Test task form với deadline in past"""
        from datetime import date, timedelta
        
        project = self.create_project()
        yesterday = date.today() - timedelta(days=1)
        
        form = TaskCreateForm(
            data={
                'title': 'Test Task',
                'description': 'Task description',
                'deadline': yesterday.strftime('%Y-%m-%d')
            },
            project=project,
            user=self.manager
        )
        
        # Form should be valid (business logic validation should be in views/models)
        self.assertTrue(form.is_valid())
        
    def test_form_with_unicode_content(self):
        """Test forms với Unicode content"""
        form = CommentForm(data={
            'content': 'Bình luận với emoji 🚀 và tiếng Việt có dấu'
        })
        self.assertTrue(form.is_valid())

