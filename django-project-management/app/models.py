from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from safedelete.models import SafeDeleteModel, SOFT_DELETE_CASCADE

# Định nghĩa các lựa chọn cho trạng thái công việc
STATUS_CHOICES = [
    ('To Do', 'To Do'),
    ('In Progress', 'In Progress'),
    ('Pending Approval', 'Pending Approval'),
    ('Done', 'Done'),
    ('Cancelled', 'Cancelled'),
]
# Quản lý role với profile
class Profile(SafeDeleteModel):
    _safedelete_policy = SOFT_DELETE_CASCADE
    ROLE_CHOICES = (
        ('STAFF', 'Staff'),
        ('MANAGER', 'Manager'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='STAFF')

    def __str__(self):
        return f"{self.user.username}"

# Tự động tạo Profile khi User được tạo
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created and not instance.is_superuser:
        Profile.objects.create(user=instance)

class Project(SafeDeleteModel):
    """
    Mô hình Project (Dự án)
    Mỗi dự án có người tạo và nhiều thành viên.
    """
    _safedelete_policy = SOFT_DELETE_CASCADE

    class Meta:
        unique_together = ('title', 'created_by')

    title = models.CharField(max_length=200)
    description = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_projects')
    members = models.ManyToManyField(User, related_name='projects')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Task(SafeDeleteModel):
    """
    Mô hình Task (Công việc)
    Mỗi công việc thuộc về một dự án cụ thể.
    """
    _safedelete_policy = SOFT_DELETE_CASCADE

    class Meta:
        unique_together = ('title', 'project')

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='tasks')
    title = models.CharField(max_length=200)
    description = models.TextField()
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tasks')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='To Do')
    deadline = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_tasks')
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='subtasks'
    )

    # Hàm tính tiến độ công việc
    @property
    def progress(self):
        """
        Tính toán tiến độ của công việc cha dựa trên các công việc con.
        """
        subtasks = self.subtasks.all()
        if not subtasks.exists():
            # Nếu không có sub-task, tiến độ dựa vào trạng thái của chính nó
            if self.status == 'Done':
                return 100
            elif self.status == 'Cancelled':
                return 0
            else:
                return 0

        # Lọc ra các công việc con không bị hủy để tính tiến độ
        active_subtasks = subtasks.exclude(status='Cancelled')
        if not active_subtasks.exists():
            # Nếu tất cả công việc con đều bị hủy
            return 0
            
        completed_subtasks = active_subtasks.filter(status='Done').count()
        total_subtasks = active_subtasks.count()
        
        if total_subtasks == 0:
            return 0
            
        return int((completed_subtasks / total_subtasks) * 100)

    @property
    def is_overdue(self):
        """Kiểm tra nhiệm vụ có quá hạn không"""
        from django.utils import timezone
        if self.deadline and self.status not in ['Done', 'Cancelled']:
            return timezone.now().date() > self.deadline
        return False
    
    def __str__(self):
        return self.title

class Comment(SafeDeleteModel):
    """
    Mô hình Comment (Bình luận)
    Mỗi bình luận thuộc về một công việc.
    """
    _safedelete_policy = SOFT_DELETE_CASCADE
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Bình luận của {self.author.username} trên công việc '{self.task.title}'"

class File(SafeDeleteModel):
    """
    Mô hình File (Tệp đính kèm)
    Mỗi tệp đính kèm thuộc về một công việc.
    """
    _safedelete_policy = SOFT_DELETE_CASCADE
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='files')
    file = models.FileField(upload_to='task_files/')
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.file.name
    
    def filename(self):
        """
        Trả về tên tệp không bao gồm đường dẫn
        """
        return self.file.name.split('/')[-1]

