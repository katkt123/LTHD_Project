from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from app.models import Project, Task, Comment, File
from django.contrib.auth.models import User
import sys

class Command(BaseCommand):
    help = 'Khởi tạo các nhóm Manager và Staff với phân quyền mặc định cho hệ thống'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('Bắt đầu khởi tạo nhóm và phân quyền...'))
        
        # Xác nhận tồn tại của các content type
        try:
            project_content_type = ContentType.objects.get_for_model(Project)
            task_content_type = ContentType.objects.get_for_model(Task)
            comment_content_type = ContentType.objects.get_for_model(Comment)
            file_content_type = ContentType.objects.get_for_model(File)
            self.stdout.write('✓ Đã xác nhận các content type')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Lỗi khi lấy content type: {str(e)}'))
            sys.exit(1)
        
        # Tạo nhóm Manager nếu chưa tồn tại
        manager_group, created = Group.objects.get_or_create(name='Manager')
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Tạo nhóm "Manager" thành công'))
        else:
            self.stdout.write(self.style.WARNING(f'! Nhóm "Manager" đã tồn tại'))
        
        # Tạo nhóm Staff nếu chưa tồn tại
        staff_group, created = Group.objects.get_or_create(name='Staff')
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Tạo nhóm "Staff" thành công'))
        else:
            self.stdout.write(self.style.WARNING(f'! Nhóm "Staff" đã tồn tại'))

        # Thiết lập quyền cho Manager
        self.stdout.write('Đang thiết lập quyền cho các nhóm...')
        
        # Quyền cho Manager
        try:
            manager_permissions = [
                Permission.objects.get(codename='add_project', content_type=project_content_type),
            ]
            self.stdout.write(f'✓ Đã cấu hình {len(manager_permissions)} quyền cho nhóm Manager')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Lỗi khi thiết lập quyền cho Manager: {str(e)}'))
            sys.exit(1)

        try:
            # Gán quyền cho nhóm Manager
            manager_group.permissions.clear()
            for perm in manager_permissions:
                manager_group.permissions.add(perm)
            self.stdout.write(f'✓ Đã gán {len(manager_permissions)} quyền cho nhóm Manager')
            
            self.stdout.write(self.style.SUCCESS('✓ ĐÃ KHỞI TẠO NHÓM VÀ PHÂN QUYỀN THÀNH CÔNG!'))
            
            # Thông báo quan trọng về Django Guardian
            self.stdout.write('')
            self.stdout.write(self.style.WARNING('! CHÚ Ý VỀ MÔ HÌNH PHÂN QUYỀN:'))
            self.stdout.write('Chúng ta sử dụng kết hợp cả 2 hệ thống phân quyền:')
            self.stdout.write('1. Quyền tạo dự án: Chỉ có nhóm Manager được cấp quyền tạo dự án mới')
            self.stdout.write('2. Tất cả các quyền khác: Sử dụng django-guardian để cấp quyền đối tượng')
            self.stdout.write('')
            self.stdout.write('Để sử dụng đúng với Django Guardian, bạn nên:')
            self.stdout.write('1. Kiểm tra quyền tạo dự án: request.user.groups.filter(name="Manager").exists()')
            self.stdout.write('2. Với mọi quyền khác: request.user.has_perm("permission_name", object)')
            
            self.stdout.write('')
            self.stdout.write(self.style.NOTICE('HƯỚNG DẪN TIẾP THEO:'))
            self.stdout.write('1. Truy cập Admin Panel (http://localhost:8000/admin/)')
            self.stdout.write('2. Đăng nhập với tài khoản admin')
            self.stdout.write('3. Tạo người dùng mới và gán vào nhóm Manager hoặc Staff')
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Lỗi khi gán quyền: {str(e)}'))