# Hệ thống Quản lý Nhân sự (HR Management System)

Hệ thống quản lý nhân sự toàn diện được xây dựng bằng Django Framework.

## Tính năng chính

### 1. Quản lý Nhân viên
- Thêm, sửa, xóa thông tin nhân viên
- Quản lý hồ sơ cá nhân chi tiết
- Upload ảnh đại diện
- Theo dõi lịch sử công tác
- Quản lý tài liệu nhân viên

### 2. Quản lý Phòng ban
- Tạo và quản lý cơ cấu tổ chức
- Phân cấp phòng ban cha-con
- Gán trưởng phòng
- Thống kê nhân sự theo phòng ban

### 3. Quản lý Chức vụ
- Định nghĩa các chức vụ
- Phân cấp bậc chức vụ
- Gán chức vụ cho nhân viên

### 4. Quản lý Nghỉ phép
- Tạo đơn xin nghỉ phép
- Phê duyệt/Từ chối đơn nghỉ phép
- Theo dõi số ngày phép còn lại
- Thống kê nghỉ phép theo loại
- Nhiều loại nghỉ phép: Phép năm, ốm, thai sản, không lương...

### 5. Dashboard & Báo cáo
- Tổng quan nhân sự
- Thống kê theo phòng ban
- Biểu đồ phân bổ nhân sự
- Danh sách sinh nhật trong tháng
- Báo cáo nghỉ phép

### 6. API RESTful
- API đầy đủ cho tất cả chức năng
- Authentication & Authorization
- Filtering & Searching
- Pagination

## Yêu cầu hệ thống

- Python 3.8+
- Django 4.2+
- PostgreSQL 12+ (hoặc SQLite cho development)
- Redis (cho Celery tasks)

## Cài đặt

### 1. Clone repository

```bash
git clone <repository-url>
cd hr-management-system
