## 🚀 Cài đặt nhanh

### Yêu cầu
- Python 3.10+
- pip

### Các bước cài đặt

```bash
# 1. Clone dự án và di chuyển vào thư mục
git clone <repository_url>
cd <repository_folder>

# 2. Tạo và kích hoạt môi trường ảo
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# 3. Cài đặt thư viện
pip install -r requirements.txt

# 4. Thiết lập cơ sở dữ liệu
python manage.py migrate
python manage.py create_groups

# 5. Tạo tài khoản admin
python manage.py createsuperuser
# → Nhập username, email, password khi được yêu cầu

# 6. Khởi động server
python manage.py runserver
```

Truy cập: http://127.0.0.1:8000/

### 🔑 Tạo và quản lý người dùng

#### Tạo tài khoản Admin (Superuser)

```bash
# Tạo superuser từ terminal
python manage.py createsuperuser
```
* Nhập username (ví dụ: admin)
* Nhập email (tùy chọn)
* Nhập và xác nhận mật khẩu

#### Tạo tài khoản Manager và Staff

1. **Đăng nhập vào trang admin**:
   - Truy cập http://127.0.0.1:8000/admin/
   - Đăng nhập với tài khoản admin vừa tạo

2. **Tạo người dùng mới**:
   - Chọn "Users" > "Add user"
   - Nhập username và password
   - Nhấp "Save" để tiếp tục

3. **Thêm thông tin chi tiết**:
   - Điền First name, Last name, Email
   - Chọn "Active" để kích hoạt tài khoản

4. **Phân quyền**:
   - **Cho Manager**: Chọn nhóm "Managers" trong mục "Groups"
   - **Cho Staff**: Chọn nhóm "Staff" trong mục "Groups"
   - KHÔNG chọn "Staff status" cho người dùng thông thường

5. **Lưu lại**: Nhấp "Save" để hoàn tất