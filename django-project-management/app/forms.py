from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate
from .models import Project, Task, Comment, File

class CustomAuthenticationForm(AuthenticationForm):
    """Custom authentication form"""
    
    error_messages = {
        'invalid_login': 'Tên đăng nhập hoặc mật khẩu không đúng. Vui lòng thử lại.',
        'inactive': 'Tài khoản này đã bị vô hiệu hóa.',
    }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Tên đăng nhập'
        })
        self.fields['password'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Mật khẩu'
        })

class ProjectCreateForm(forms.ModelForm):
    """Form để tạo dự án"""
    
    class Meta:
        model = Project
        fields = ['title', 'description', 'members']
        labels = {
            'title': 'Tên dự án',
            'description': 'Mô tả',
            'members': 'Thành viên'
        }
        help_texts = {
            'title': 'Nhập tên dự án (tối đa 200 ký tự)',
            'description': 'Mô tả chi tiết về dự án',
            'members': 'Giữ Ctrl để chọn nhiều thành viên (Cmd trên Mac)'
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tên dự án'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Mô tả dự án'
            }),
            'members': forms.SelectMultiple(attrs={
                'class': 'form-control',
                'size': '6'
            })
        }
        
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['members'].required = False
        
        if user:
            self.fields['members'].queryset = User.objects.exclude(pk=user.pk).exclude(is_superuser=True)

class ProjectUpdateForm(forms.ModelForm):
    """Form để cập nhật dự án"""

    class Meta:
        model = Project
        fields = ['title', 'description']
        labels = {
            'title': 'Tên dự án',
            'description': 'Mô tả'
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tên dự án'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Mô tả dự án'
            })
        }

class TaskCreateForm(forms.ModelForm):
    """Form để tạo công việc mới"""
    
    class Meta:
        model = Task
        fields = ['title', 'description', 'assigned_to', 'deadline']
        labels = {
            'title': 'Tên công việc',
            'description': 'Mô tả',
            'assigned_to': 'Giao cho',
            'deadline': 'Hạn chót'
        }
        help_texts = {
            'title': 'Nhập tên công việc (tối đa 200 ký tự)',
            'description': 'Mô tả chi tiết về công việc cần thực hiện',
            'assigned_to': 'Chọn người được giao công việc này',
            'deadline': 'Ngày cần hoàn thành công việc (không bắt buộc)'
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tên công việc'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Mô tả công việc'
            }),
            'assigned_to': forms.Select(attrs={
                'class': 'form-control'
            }),
            'deadline': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            })
        }
    
    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Chỉ hiển thị members của project cho trường assigned_to
        if project:
            project_members = project.members.all()
            self.fields['assigned_to'].queryset = project_members
            self.fields['assigned_to'].empty_label = "Chưa giao việc"

class TaskUpdateForm(forms.ModelForm):
    """Form để chỉnh sửa task"""
    
    class Meta:
        model = Task
        fields = ['title', 'description', 'assigned_to', 'deadline']
        labels = {
            'title': 'Tên công việc',
            'description': 'Mô tả',
            'assigned_to': 'Giao cho',
            'deadline': 'Hạn chót'
        }
        help_texts = {
            'title': 'Nhập tên công việc (tối đa 200 ký tự)',
            'description': 'Mô tả chi tiết về công việc cần thực hiện',
            'assigned_to': 'Chọn người được giao công việc này',
            'deadline': 'Ngày cần hoàn thành công việc (không bắt buộc)'
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tên công việc'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Mô tả công việc'
            }),
            'assigned_to': forms.Select(attrs={
                'class': 'form-control'
            }),
            'deadline': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            })
        }
    
    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Chỉ hiển thị members của project cho trường assigned_to
        if project:
            project_members = project.members.all()
            self.fields['assigned_to'].queryset = project_members
            self.fields['assigned_to'].empty_label = "Chưa giao việc"
        
        # Disable fields khi task đang ở trạng thái pending approval
        if self.instance and self.instance.pk and self.instance.status == 'Pending Approval':
            self.fields['assigned_to'].disabled = True
            self.fields['deadline'].disabled = True

class SubTaskForm(forms.ModelForm):
    """Form để tạo subtask"""
    
    class Meta:
        model = Task
        fields = ['title', 'description', 'assigned_to', 'deadline']
        labels = {
            'title': 'Tên công việc con',
            'description': 'Mô tả',
            'assigned_to': 'Giao cho',
            'deadline': 'Hạn chót'
        }
        help_texts = {
            'title': 'Nhập tên công việc con (tối đa 200 ký tự)',
            'description': 'Mô tả chi tiết về công việc con này',
            'assigned_to': 'Chọn người được giao công việc con này',
            'deadline': 'Ngày cần hoàn thành công việc con (không bắt buộc)'
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tên subtask'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Mô tả subtask'
            }),
            'assigned_to': forms.Select(attrs={
                'class': 'form-control'
            }),
            'deadline': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            })
        }
    
    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if project:
            project_members = project.members.all()
            self.fields['assigned_to'].queryset = project_members
            self.fields['assigned_to'].empty_label = "Chưa giao việc"

class CommentForm(forms.ModelForm):
    """Form để thêm bình luận"""
    
    class Meta:
        model = Comment
        fields = ['content']
        labels = {
            'content': 'Nội dung bình luận'
        }
        help_texts = {
            'content': 'Nhập nội dung bình luận của bạn'
        }
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Nhập bình luận...'
            })
        }

class FileUploadForm(forms.ModelForm):
    """Form để upload file"""
    
    class Meta:
        model = File
        fields = ['file']
        labels = {
            'file': 'Chọn tệp'
        }
        help_texts = {
            'file': 'Chọn tệp để tải lên (PDF, DOC, TXT, JPG, PNG, ZIP, RAR)'
        }
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.doc,.docx,.txt,.jpg,.jpeg,.png,.gif,.zip,.rar'
            })
        }

class ProjectMemberForm(forms.Form):
    """Form để thêm member vào project"""
    user = forms.ModelChoiceField(
        queryset=User.objects.all(),
        label='Thành viên mới',
        widget=forms.Select(attrs={
            'class': 'form-control'
        }),
        empty_label="Chọn thành viên"
    )
    
    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)
        
        if project:
            # Loại trừ những user đã là member
            existing_members = project.members.all()
            self.fields['user'].queryset = User.objects.exclude(
                pk__in=existing_members.values_list('pk', flat=True)
            ).exclude(is_superuser=True)