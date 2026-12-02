from app import app
from models import db, User

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username="admin").first():
        user = User(username="admin", full_name="Quản trị viên", role="admin", active=True)
        user.set_password("Admin@123")
        db.session.add(user)
        db.session.commit()
        print("Đã tạo tài khoản admin / Admin@123")
    else:
        print("Database đã có tài khoản admin.")
    print("Khởi tạo database hoàn tất.")
