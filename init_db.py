
from app import app
from models import db, User

with app.app_context():
    print("Đang kết nối database...")

    db.create_all()
    print("Đã kiểm tra và tạo các bảng còn thiếu.")

    admin = User.query.filter_by(username="admin").first()

    if not admin:
        admin = User(
            username="admin",
            full_name="Quản trị viên",
            role="admin",
            active=True
        )
        admin.set_password("Admin@123")
        db.session.add(admin)
        db.session.commit()
        print("Đã tạo tài khoản admin / Admin@123")
    else:
        print("Database đã có tài khoản admin.")

    print("Khởi tạo database hoàn tất.")
