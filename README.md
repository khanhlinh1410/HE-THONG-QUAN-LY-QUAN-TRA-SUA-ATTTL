
# HỆ THỐNG QUẢN LÝ QUÁN TRÀ SỮA ATTTL

Ứng dụng web quản lý quán trà sữa được xây dựng bằng Python Flask và SQL Server.

## Chức năng hiện có
- Đăng nhập / đăng xuất, mật khẩu được băm.
- Dashboard tổng quan.
- CRUD sản phẩm, khách hàng, nhân viên, nguyên liệu.
- Tạo đơn hàng, tính tổng tiền, lưu chi tiết hóa đơn và trừ tồn nguyên liệu ở mức cơ bản.
- Báo cáo doanh thu theo dữ liệu hóa đơn đã thanh toán.

## Yêu cầu
- Python 3.11 trở lên
- SQL Server
- ODBC Driver 18 for SQL Server
- VS Code và Git

## Cài đặt trên Windows
1. Tạo database trong SQL Server bằng `database/create_database.sql`.
2. Mở thư mục này bằng VS Code.
3. Tạo môi trường ảo:
   `py -m venv .venv`
4. Kích hoạt:
   `.\.venv\Scripts\Activate.ps1`
5. Cài thư viện:
   `pip install -r requirements.txt`
6. Sao chép `.env.example` thành `.env`, chỉnh `DATABASE_URL` đúng máy của bạn.
7. Khởi tạo bảng và tài khoản quản trị:
   `py init_db.py`
8. Chạy ứng dụng:
   `py app.py`
9. Mở `http://127.0.0.1:5000`

Tài khoản mặc định sau khi khởi tạo:
- Username: `admin`
- Password: `Admin@123`

Đổi mật khẩu ngay sau lần đăng nhập đầu tiên trước khi dùng dữ liệu thật.

## Lưu ý quan trọng
Đây là bản nền MVP để nhóm phát triển tiếp, chưa phải hệ thống POS triển khai thương mại. Chức năng trừ nguyên liệu cần được hoàn thiện theo định mức công thức pha chế; thanh toán điện tử, in hóa đơn máy in và phân quyền chi tiết cần tích hợp riêng.

