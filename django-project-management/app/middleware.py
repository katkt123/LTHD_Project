from django.http import HttpResponseRedirect
from django.urls import resolve, reverse
from django.contrib.auth import logout

class AdminRedirectMiddleware:
    """
    Middleware để chặn admin truy cập các trang ứng dụng thông thường.
    Admin chỉ được phép truy cập admin panel và các tài nguyên liên quan.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Chỉ xử lý khi người dùng đã đăng nhập và là superuser
        if request.user.is_authenticated and request.user.is_superuser:
            current_path = request.path
            
            # Định nghĩa các paths được phép cho admin
            allowed_paths = [
                '/admin/',
                '/accounts/login/',
                '/accounts/logout/', 
                '/static/',
                '/media/',
                '/favicon.ico'
            ]
            
            # Kiểm tra xem path hiện tại có được phép không
            is_allowed = any(current_path.startswith(path) for path in allowed_paths)
            
            # Nếu không được phép, redirect về admin panel
            if not is_allowed:
                return HttpResponseRedirect(reverse('admin:index'))
        
        # Xử lý request bình thường cho các trường hợp khác
        return self.get_response(request)