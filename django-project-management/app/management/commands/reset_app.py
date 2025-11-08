from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group, Permission
from app.models import Project, Task, Comment, File
from django.db import connection
from django.db.models import Q
from django.core.management import call_command
import sys

class Command(BaseCommand):
    help = 'Đưa ứng dụng về trạng thái ban đầu, xóa tất cả dữ liệu người dùng và khởi tạo lại nhóm'

    def add_arguments(self, parser):
        parser.add_argument(
            '--keep-superuser',
            action='store_true',
            dest='keep_superuser',
            help='Giữ lại tài khoản superuser',
        )
        parser.add_argument(
            '--yes',
            action='store_true',
            dest='skip_confirmation',
            help='Bỏ qua xác nhận và thực thi ngay lập tức',
        )
        parser.add_argument(
            '--skip-groups',
            action='store_true',
            dest='skip_groups',
            help='Bỏ qua việc tạo lại nhóm người dùng',
        )

    def handle(self, *args, **options):
        keep_superuser = options['keep_superuser']
        skip_confirmation = options['skip_confirmation']
        skip_groups = options['skip_groups']
        
        self.stdout.write(self.style.WARNING('⚠️  CẢNH BÁO: Thao tác này sẽ xóa tất cả dữ liệu trong ứng dụng!'))
        self.stdout.write(self.style.WARNING('Các dữ liệu sau sẽ bị xóa:'))
        self.stdout.write(' - Tất cả dự án và thông tin liên quan')
        self.stdout.write(' - Tất cả công việc, công việc con')
        self.stdout.write(' - Tất cả bình luận và tệp đính kèm')
        
        if not keep_superuser:
            self.stdout.write(' - Tất cả tài khoản người dùng (kể cả admin)')
        else:
            self.stdout.write(' - Tất cả tài khoản người dùng (trừ superuser)')
            
        # Đếm số lượng dữ liệu sẽ bị xóa
        projects_count = Project.objects.count()
        tasks_count = Task.objects.count()
        comments_count = Comment.objects.count()
        files_count = File.objects.count()
        
        if keep_superuser:
            users_count = User.objects.filter(is_superuser=False).count()
        else:
            users_count = User.objects.all().count()
            
        self.stdout.write('\nSố lượng bản ghi sẽ bị xóa:')
        self.stdout.write(f' - Dự án: {projects_count}')
        self.stdout.write(f' - Công việc: {tasks_count}')
        self.stdout.write(f' - Bình luận: {comments_count}')
        self.stdout.write(f' - Tệp đính kèm: {files_count}')
        self.stdout.write(f' - Người dùng: {users_count}')
        
        # Yêu cầu xác nhận nếu không có flag --yes
        if not skip_confirmation:
            self.stdout.write('\n')
            confirm = input('Bạn có chắc chắn muốn tiếp tục? Nhập "yes" để xác nhận: ')
            if confirm.lower() != 'yes':
                self.stdout.write(self.style.SUCCESS('Đã hủy thao tác. Không có dữ liệu nào bị xóa.'))
                return
        
        self.stdout.write('Đang xóa dữ liệu...')
        
        # Xóa dữ liệu ứng dụng
        try:
            # Xóa theo thứ tự để tránh lỗi ràng buộc khóa ngoại
            File.objects.all().delete()
            self.stdout.write(' ✓ Đã xóa tất cả tệp đính kèm')
            
            Comment.objects.all().delete()
            self.stdout.write(' ✓ Đã xóa tất cả bình luận')
            
            Task.objects.all().delete()
            self.stdout.write(' ✓ Đã xóa tất cả công việc')
            
            Project.objects.all().delete()
            self.stdout.write(' ✓ Đã xóa tất cả dự án')
            
            # Xóa nhóm người dùng
            Group.objects.all().delete()
            self.stdout.write(' ✓ Đã xóa tất cả nhóm người dùng')
            
            # Xóa người dùng
            if keep_superuser:
                User.objects.filter(is_superuser=False).delete()
                self.stdout.write(' ✓ Đã xóa tất cả người dùng (trừ superuser)')
            else:
                User.objects.all().delete()
                self.stdout.write(' ✓ Đã xóa tất cả người dùng')
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Lỗi khi xóa dữ liệu: {str(e)}'))
            return
        
        # Tạo lại nhóm người dùng nếu cần
        if not skip_groups:
            self.stdout.write('\nĐang khởi tạo lại nhóm người dùng...')
            try:
                call_command('create_groups')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Lỗi khi tạo lại nhóm: {str(e)}'))
                return
        
        if not keep_superuser:
            self.stdout.write(self.style.SUCCESS('\n✓ ĐÃ XÓA TẤT CẢ DỮ LIỆU THÀNH CÔNG!'))
            self.stdout.write('Bạn cần tạo lại tài khoản admin bằng lệnh:')
            self.stdout.write('python manage.py createsuperuser')
        else:
            self.stdout.write(self.style.SUCCESS('\n✓ ĐÃ XÓA TẤT CẢ DỮ LIỆU THÀNH CÔNG! (giữ lại superuser)'))