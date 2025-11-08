from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy
from .models import Project, Task, Comment, File, STATUS_CHOICES
from .forms import ProjectCreateForm, ProjectUpdateForm, TaskCreateForm, TaskUpdateForm, SubTaskForm, CommentForm, FileUploadForm, ProjectMemberForm, CustomAuthenticationForm
from django.http import HttpResponse
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.files.storage import FileSystemStorage
from django.db.models import Count, Q
from django.db import IntegrityError
from datetime import timedelta
import json

class CustomLoginView(LoginView):
    """Custom login view"""
    form_class = CustomAuthenticationForm
    template_name = 'registration/login.html'
    
    def get_success_url(self):
        """Custom redirect sau khi đăng nhập thành công"""
        if self.request.user.is_superuser:
            return reverse_lazy('admin:index')
        return reverse_lazy('dashboard')
    
    def form_invalid(self, form):
        """Dữ liệu không hợp lệ"""
        return super().form_invalid(form)

@login_required
def dashboard(request):
    projects = Project.objects.filter(
        Q(created_by=request.user) | 
        Q(members=request.user)
    ).distinct()
    tasks = Task.objects.filter(project__in=projects)
    active_tasks = tasks.exclude(status='Cancelled')
    total_projects = projects.count()
    total_tasks = tasks.count()
    active_tasks_count = active_tasks.count()

    completed_tasks = active_tasks.filter(status='Done').count()
    completion_rate = int(completed_tasks / active_tasks_count * 100) if active_tasks_count > 0 else 0
    recent_projects = projects.order_by('-created_at')[:5]
    

    upcoming_deadline = timezone.now().date() + timedelta(days=7)
    upcoming_tasks = tasks.filter(
        status__in=['To Do', 'In Progress', 'Pending Approval'],
        deadline__lte=upcoming_deadline
    ).order_by('deadline')[:5]
    
    task_status = tasks.values('status').annotate(count=Count('status')).order_by('status')
    status_map = {
        'To Do': '#FF9800',
        'In Progress': '#2196F3',
        'Pending Approval': '#FFC107',
        'Done': '#4CAF50',
        'Cancelled': '#F44336'
    }
    
    status_labels = [item['status'] for item in task_status]
    status_data = [item['count'] for item in task_status]
    status_colors = [status_map.get(status, '#9E9E9E') for status in status_labels]

    project_progress = []
    for project in recent_projects:
        project_active_tasks = active_tasks.filter(project=project)
        tasks_count = project_active_tasks.count()
        completed_count = project_active_tasks.filter(status='Done').count()
        
        if tasks_count > 0:
            progress = int(completed_count / tasks_count * 100)
        else:
            progress = 0
            
        project_progress.append({
            'project': project,
            'progress': progress,
            'tasks_count': tasks_count,
            'completed_count': completed_count
        })
    context = {
        'total_projects': total_projects,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'completion_rate': completion_rate,
        'recent_projects': recent_projects,
        'upcoming_tasks': upcoming_tasks,
        'project_progress': project_progress,
        'status_labels': json.dumps(status_labels),
        'status_data': json.dumps(status_data),
        'status_colors': json.dumps(status_colors)
    }
    
    return render(request, 'app/dashboard.html', context)

@login_required
def project_list(request):
    projects = Project.objects.filter(
        Q(created_by=request.user) | 
        Q(members=request.user)
    ).distinct()
    context = {'projects': projects}
    return render(request, 'app/project_list.html', context)

@login_required
def create_project(request):
    if not request.user.profile.role == 'MANAGER':
        return render(request, 'app/403.html', status=403)
        
    if request.method == 'POST':
        form = ProjectCreateForm(request.POST, user=request.user)
        if form.is_valid():
            try:
                project = form.save(commit=False)
                project.created_by = request.user
                project.save()
                form.save_m2m()
                
                project.members.add(request.user)
                return redirect('project_list')
            except IntegrityError:
                form.add_error('title', 'Tên dự án phải duy nhất.')
    else:
        form = ProjectCreateForm(user=request.user)
        
    context = {'form': form}
    return render(request, 'app/create_project.html', context)

@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project, pk=pk)
    
    if request.user not in project.members.all() and project.created_by != request.user:
        return render(request, 'app/403.html', status=403)
    
    all_tasks = project.tasks.all()
    tasks = all_tasks
    
    status_filter = request.GET.get('status')
    if status_filter:
        tasks = tasks.filter(status=status_filter)
        
    assigned_to_filter = request.GET.get('assigned_to')
    if assigned_to_filter:
        tasks = tasks.filter(assigned_to_id=assigned_to_filter)
    
    is_filtered = bool(status_filter or assigned_to_filter)
    has_tasks = all_tasks.exists()
    
    context = {
        'project': project, 
        'tasks': tasks,
        'is_filtered': is_filtered,
        'has_tasks': has_tasks
    }
    return render(request, 'app/project_detail.html', context)


@login_required
def update_project(request, pk):
    project = get_object_or_404(Project, pk=pk)
    
    if project.created_by != request.user:
        return render(request, 'app/403.html', status=403)
    
    if request.method == 'POST':
        form = ProjectUpdateForm(request.POST, instance=project)
        if form.is_valid():
            try:
                form.save()
                return redirect('project_detail', pk=project.pk)
            except IntegrityError:
                form.add_error('title', 'Tên dự án phải duy nhất.')
    else:
        form = ProjectUpdateForm(instance=project)

    context = {
        'project': project,
        'form': form
    }
    return render(request, 'app/update_project.html', context)


@login_required
def delete_project(request, pk):
    project = get_object_or_404(Project, pk=pk)
    
    if project.created_by != request.user:
        return render(request, 'app/403.html', status=403)
        
    if request.method == 'POST':
        confirm_name = request.POST.get('confirm_name', '')
        
        if confirm_name == project.title:
            project.delete()
            return redirect('project_list')
        else:
            context = {
                'project': project, 
                'error': 'Tên dự án không chính xác. Vui lòng thử lại.'
            }
            return render(request, 'app/delete_project_confirm.html', context)
    
    context = {'project': project}
    return render(request, 'app/delete_project_confirm.html', context)


@login_required
def manage_members(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk)
    
    if project.created_by != request.user:
        return render(request, 'app/403.html', status=403)
    
    if request.method == 'POST':
        form = ProjectMemberForm(request.POST, project=project)
        if form.is_valid():
            user = form.cleaned_data['user']
            project.members.add(user)
            return redirect('manage_members', project_pk=project.pk)
    else:
        form = ProjectMemberForm(project=project)
    
    context = {
        'project': project,
        'form': form
    }
    return render(request, 'app/manage_members.html', context)


@login_required
def remove_member(request, project_pk, user_pk):
    project = get_object_or_404(Project, pk=project_pk)
    user_to_remove = get_object_or_404(User, pk=user_pk)
    
    if project.created_by != request.user:
        return render(request, 'app/403.html', status=403)
    
    if user_to_remove != project.created_by:
        if request.method == 'POST':
            project.members.remove(user_to_remove)
    
    return redirect('manage_members', project_pk=project.pk)

@login_required
def create_task(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk)
    
    if project.created_by != request.user:
        return render(request, 'app/403.html', status=403)
    
    if request.method == 'POST':
        form = TaskCreateForm(request.POST, project=project, user=request.user)
        if form.is_valid():
            try:
                task = form.save(commit=False)
                task.project = project
                task.created_by = request.user
                task.status = 'In Progress' if task.assigned_to else 'To Do'
                task.save()
                
                return redirect('project_detail', pk=project.pk)
            except IntegrityError:
                form.add_error('title', 'Tên công việc phải duy nhất.')
    else:
        form = TaskCreateForm(project=project, user=request.user)
    
    context = {
        'project': project,
        'form': form
    }
    return render(request, 'app/create_task.html', context)

@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)
    project = task.project
    
    if request.user not in project.members.all() and project.created_by != request.user:
        return render(request, 'app/403.html', status=403)
      
    if project.created_by == request.user:
        subtasks = task.subtasks.all().order_by('created_at')
    else:
        subtasks = task.subtasks.filter(assigned_to=request.user).order_by('created_at')

    comments = task.comments.all().order_by('-created_at')
    files = task.files.all().order_by('-uploaded_at')

    has_permission = (request.user == task.created_by or request.user == task.assigned_to)
    
    context = {
        'task': task,
        'project': project,
        'subtasks': subtasks,
        'has_permission': has_permission,
    }
    
    if has_permission:
        context.update({
            'comments': comments,
            'files': files,
            'comment_form': CommentForm(),
            'file_upload_form': FileUploadForm()
        })
    
    return render(request, 'app/task_detail.html', context)

@login_required
def add_subtask(request, parent_pk):
    parent_task = get_object_or_404(Task, pk=parent_pk)
    project = parent_task.project
    
    if project.created_by != request.user:
        return render(request, 'app/403.html', status=403)
    
    if request.method == 'POST':
        form = SubTaskForm(request.POST, project=project)
        if form.is_valid():
            try:
                task = form.save(commit=False)
                task.project = project
                task.created_by = request.user
                task.parent = parent_task
                task.status = 'In Progress' if task.assigned_to else 'To Do'
                task.save()

                return redirect('task_detail', pk=parent_task.pk)
            except IntegrityError:
                form.add_error('title', 'Tên công việc phải duy nhất.')
    else:
        form = SubTaskForm(project=project)
    
    context = {
        'parent_task': parent_task,
        'project': project,
        'form': form
    }
    return render(request, 'app/create_subtask.html', context)


@login_required
def update_task(request, pk):
    task = get_object_or_404(Task, pk=pk)
    project = task.project
    
    if task.created_by != request.user:
        return render(request, 'app/403.html', status=403)
    
    if request.method == 'POST':
        form = TaskUpdateForm(request.POST, instance=task, project=project, user=request.user)
        if form.is_valid():
            try:
                task = form.save(commit=False)
                task.status = 'In Progress' if task.assigned_to else 'To Do'
                task.save()
                return redirect('task_detail', pk=task.pk)
            except IntegrityError:
                form.add_error('title', 'Tên công việc phải duy nhất.')
    else:
        form = TaskUpdateForm(instance=task, project=project, user=request.user)
    
    context = {
        'task': task,
        'project': project,
        'form': form
    }
    return render(request, 'app/update_task.html', context)

@login_required
def delete_task(request, pk):
    task = get_object_or_404(Task, pk=pk)
    project = task.project
    
    if task.created_by != request.user:
        return render(request, 'app/403.html', status=403)
    
    if request.method == 'POST':
        project_pk = task.project.pk
        task.status = 'Cancelled'
        task.save()
        return redirect('project_detail', pk=project_pk)
    
    context = {'task': task}
    return render(request, 'app/delete_task_confirm.html', context)

@login_required
def update_task_status(request, pk):
    task = get_object_or_404(Task, pk=pk)
    action = request.POST.get('action')
    
    if action == 'complete':
        if task.assigned_to != request.user:
            return render(request, 'app/403.html', status=403)
    elif action in ['approve', 'reject']:
        if task.created_by != request.user:
            return render(request, 'app/403.html', status=403)
    else:
        return HttpResponse("Hành động không hợp lệ.", status=400)
    
    status_map = {
        'complete': 'Pending Approval',
        'approve': 'Done',
        'reject': 'In Progress'
    }
    
    if action in status_map:
        task.status = status_map[action]
        task.save()
    
    next_page = request.POST.get('next')
    if next_page == 'project_detail':
        return redirect('project_detail', pk=task.project.pk)
    
    return redirect('task_detail', pk=task.pk)

@login_required
def add_comment(request, task_pk):
    task = get_object_or_404(Task, pk=task_pk)
    
    if not (request.user == task.created_by or request.user == task.assigned_to):
        return HttpResponse("Bạn không có quyền thêm bình luận.", status=403)
    
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.task = task
            comment.author = request.user
            comment.save()
            return redirect('task_detail', pk=task.pk)
    
    return redirect('task_detail', pk=task.pk)

@login_required
def delete_comment(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    task = comment.task
    
    if not (comment.author == request.user or task.created_by == request.user):
        return render(request, 'app/403.html', status=403)
    
    if request.method == 'POST':
        comment.delete()
        
    return redirect('task_detail', pk=task.pk)

@login_required
def upload_file(request, task_pk):
    task = get_object_or_404(Task, pk=task_pk)
    
    if not (request.user == task.created_by or request.user == task.assigned_to):
        return render(request, 'app/403.html', status=403)
    
    if request.method == 'POST':
        form = FileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            file_obj = form.save(commit=False)
            file_obj.task = task
            file_obj.uploaded_by = request.user
            file_obj.save()
            return redirect('task_detail', pk=task.pk)
    
    return redirect('task_detail', pk=task.pk)

@login_required
def delete_file(request, pk):
    file = get_object_or_404(File, pk=pk)
    task = file.task

    if not (file.uploaded_by == request.user or task.created_by == request.user):
        return render(request, 'app/403.html', status=403)
    
    if request.method == 'POST':
        fs = FileSystemStorage()
        if fs.exists(file.file.name):
            fs.delete(file.file.name)
        
        file.delete()
        
    return redirect('task_detail', pk=task.pk)
