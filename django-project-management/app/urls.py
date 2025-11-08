from django.urls import path
from . import views

urlpatterns = [
    # Trang dashboard
    path('', views.dashboard, name='dashboard'),
    
    # QUẢN LÝ DỰ ÁN
    path('projects/', views.project_list, name='project_list'),
    path('projects/create/', views.create_project, name='create_project'),
    path('projects/<int:pk>/', views.project_detail, name='project_detail'),
    path('projects/<int:pk>/update/', views.update_project, name='update_project'),
    path('projects/<int:pk>/delete/', views.delete_project, name='delete_project'),
    
    # QUẢN LÝ THÀNH VIÊN
    path('projects/<int:project_pk>/members/', views.manage_members, name='manage_members'),
    path('projects/<int:project_pk>/members/remove/<int:user_pk>/', views.remove_member, name='remove_member'),
    
    # QUẢN LÝ CÔNG VIỆC
    path('projects/<int:project_pk>/tasks/create/', views.create_task, name='create_task'),
    path('tasks/<int:parent_pk>/add_subtask/', views.add_subtask, name='add_subtask'),
    path('tasks/<int:pk>/', views.task_detail, name='task_detail'),
    path('tasks/<int:pk>/update/', views.update_task, name='update_task'),
    path('tasks/<int:pk>/delete/', views.delete_task, name='delete_task'),
    path('tasks/<int:pk>/status/', views.update_task_status, name='update_task_status'),
    
    # QUẢN LÝ BÌNH LUẬN
    path('tasks/<int:task_pk>/comments/add/', views.add_comment, name='add_comment'),
    path('comments/<int:pk>/delete/', views.delete_comment, name='delete_comment'),
    
    # QUẢN LÝ TỆP ĐÍNH KÈM
    path('tasks/<int:task_pk>/files/upload/', views.upload_file, name='upload_file'),
    path('files/<int:pk>/delete/', views.delete_file, name='delete_file'),
]
