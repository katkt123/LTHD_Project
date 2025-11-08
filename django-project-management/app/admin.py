from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User, Group
from safedelete.admin import SafeDeleteAdmin, highlight_deleted
from django.utils.translation import gettext_lazy as _
from .models import Project, Task, Comment, File, Profile

class DeletedFilter(admin.SimpleListFilter):
    title = _('status')
    parameter_name = 'status'

    def lookups(self, request, model_admin):
        return (
            ('active', _('Đang hoạt động')),
            ('deleted', _('Đã xóa')),
            ('all', _('Tất cả')),
        )

    def queryset(self, request, queryset):
        if self.value() == 'active':
            return queryset.filter(deleted__isnull=True)
        elif self.value() == 'deleted':
            return queryset.filter(deleted__isnull=False)
        elif self.value() == 'all':
            return queryset
        return queryset.filter(deleted__isnull=True)

    def choices(self, changelist):
        for lookup, title in self.lookup_choices:
            yield {
                'selected': self.value() == lookup if self.value() else lookup == 'active',
                'query_string': changelist.get_query_string({self.parameter_name: lookup}, []),
                'display': title,
            }
class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Role'
    fk_name = 'user'

@admin.register(Project)
class ProjectAdmin(SafeDeleteAdmin):
    list_display = (highlight_deleted, 'title', 'created_by', 'created_at')
    search_fields = ('title', 'description')
    list_filter = (DeletedFilter, 'created_at')
    readonly_fields = ('deleted', 'deleted_by_cascade')
    actions = None

@admin.register(Task)
class TaskAdmin(SafeDeleteAdmin):
    list_display = (highlight_deleted, 'title', 'project', 'assigned_to', 'status', 'deadline')
    list_filter = (DeletedFilter, 'status', 'deadline')
    search_fields = ('title', 'description')
    raw_id_fields = ('project', 'assigned_to', 'created_by')
    readonly_fields = ('deleted', 'deleted_by_cascade')
    
    actions = None

@admin.register(Comment)
class CommentAdmin(SafeDeleteAdmin):
    list_display = (highlight_deleted, 'task', 'author', 'created_at')
    list_filter = (DeletedFilter, 'created_at')
    search_fields = ('content',)
    readonly_fields = ('deleted', 'deleted_by_cascade')
    
    actions = None

@admin.register(File)
class FileAdmin(SafeDeleteAdmin):
    list_display = (highlight_deleted, 'task', 'uploaded_by', 'uploaded_at', 'filename')
    list_filter = (DeletedFilter, 'uploaded_at')
    readonly_fields = ('deleted', 'deleted_by_cascade')
    
    actions = None

admin.site.unregister(User)

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
    list_display = ('username', 'email', 'get_role', 'is_superuser')
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email')}),
        ('Permissions', {
            'fields': ('is_active', 'is_superuser'),
        }),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    def get_role(self, obj):
        if hasattr(obj, 'profile'):
            return obj.profile.get_role_display()
        if obj.is_superuser:
            return 'Admin'
        return 'N/A'
    get_role.short_description = 'Role'

    def get_inline_instances(self, request, obj=None):
        if not obj or obj.is_superuser:
            return list()
        return super().get_inline_instances(request, obj)
