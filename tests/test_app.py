
import pytest

import app as app_module
from models import (
    db, User, Product, Customer,
    Employee, Ingredient, Order
)


@pytest.fixture
def client():
    """
    Tạo cơ sở dữ liệu SQLite riêng để kiểm thử.
    Không sử dụng hoặc xóa dữ liệu SQL Server thật.
    """
    app_module.app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite://",
        WTF_CSRF_ENABLED=False
    )

    with app_module.app.app_context():
        db.create_all()

        yield app_module.app.test_client()

        db.session.remove()
        db.drop_all()


def create_user(
    username="test_admin",
    password="Admin@123",
    role="admin",
    active=True
):
    """
    Tạo tài khoản kiểm thử.
    Nếu tài khoản đã tồn tại thì cập nhật thay vì tạo trùng.
    """
    user = User.query.filter_by(username=username).first()

    if user:
        user.set_password(password)
        user.role = role
        user.active = active
    else:
        user = User(
            username=username,
            full_name="Nguyễn Văn Test",
            role=role,
            active=active
        )
        user.set_password(password)
        db.session.add(user)

    db.session.commit()
    return user


def login(
    client,
    username="test_admin",
    password="Admin@123"
):
    return client.post(
        "/login",
        data={
            "username": username,
            "password": password
        },
        follow_redirects=True
    )


# =========================
# KIỂM THỬ ĐĂNG NHẬP
# =========================

def test_login_success(client):
    create_user()

    response = login(client)

    assert response.status_code == 200


def test_login_wrong_password(client):
    create_user()

    response = client.post(
        "/login",
        data={
            "username": "test_admin",
            "password": "wrong-password"
        }
    )

    assert response.status_code == 200
    assert "Tên đăng nhập hoặc mật khẩu không đúng.".encode() in response.data


def test_login_inactive_user(client):
    create_user(active=False)

    response = client.post(
        "/login",
        data={
            "username": "test_admin",
            "password": "Admin@123"
        }
    )

    assert response.status_code == 200
    assert b"dashboard" not in response.data.lower()


def test_protected_page_redirects_to_login(client):
    response = client.get("/dashboard")

    assert response.status_code == 302
    assert "/login" in response.location


# =========================
# KIỂM THỬ PHÂN QUYỀN
# =========================

def test_staff_cannot_access_reports(client):
    create_user(role="staff")
    login(client)

    response = client.get("/reports")

    assert response.status_code == 302
    assert "/dashboard" in response.location


def test_staff_cannot_access_inventory(client):
    create_user(role="staff")
    login(client)

    response = client.get("/inventory")

    assert response.status_code == 302
    assert "/dashboard" in response.location


# =========================
# KIỂM THỬ QUẢN LÝ SẢN PHẨM
# =========================

def test_add_product(client):
    create_user()
    login(client)

    response = client.post(
        "/products/save",
        data={
            "name": "Trà sữa Test",
            "category": "Trà sữa",
            "size": "M",
            "price": "35000",
            "topping": "Trân châu"
        }
    )

    assert response.status_code == 302

    product = Product.query.filter_by(
        name="Trà sữa Test"
    ).first()

    assert product is not None
    assert product.price == 35000


def test_delete_product(client):
    create_user()
    login(client)

    product = Product(
        name="Sản phẩm cần ngừng",
        category="Trà sữa",
        size="M",
        price=30000,
        active=True
    )

    db.session.add(product)
    db.session.commit()

    response = client.post(
        f"/products/delete/{product.id}"
    )

    db.session.refresh(product)

    assert response.status_code == 302
    assert product.active is False


# =========================
# KIỂM THỬ KHÁCH HÀNG
# =========================

def test_add_customer(client):
    create_user()
    login(client)

    response = client.post(
        "/customers/save",
        data={
            "name": "Khách hàng Test",
            "phone": "0900000000",
            "email": "test@example.com",
            "points": "10"
        }
    )

    assert response.status_code == 302

    customer = Customer.query.filter_by(
        name="Khách hàng Test"
    ).first()

    assert customer is not None
    assert customer.points == 10


# =========================
# KIỂM THỬ NHÂN VIÊN
# =========================

def test_add_employee(client):
    create_user()
    login(client)

    response = client.post(
        "/employees/save",
        data={
            "name": "Nhân viên Test",
            "phone": "0911111111",
            "position": "Nhân viên",
            "shift": "Ca sáng"
        }
    )

    assert response.status_code == 302

    employee = Employee.query.filter_by(
        name="Nhân viên Test"
    ).first()

    assert employee is not None
    assert employee.shift == "Ca sáng"


# =========================
# KIỂM THỬ QUẢN LÝ KHO
# =========================

def test_add_ingredient(client):
    create_user()
    login(client)

    response = client.post(
        "/inventory/save",
        data={
            "name": "Trân châu",
            "unit": "kg",
            "quantity": "10",
            "min_quantity": "2",
            "supplier": "Nhà cung cấp Test"
        }
    )

    assert response.status_code == 302

    ingredient = Ingredient.query.filter_by(
        name="Trân châu"
    ).first()

    assert ingredient is not None
    assert ingredient.quantity == 10


def test_stock_increases_when_imported(client):
    create_user()
    login(client)

    ingredient = Ingredient(
        name="Sữa tươi",
        unit="lít",
        quantity=10,
        min_quantity=2
    )

    db.session.add(ingredient)
    db.session.commit()

    response = client.post(
        "/inventory/move",
        data={
            "ingredient_id": ingredient.id,
            "movement_type": "IN",
            "quantity": "5",
            "note": "Nhập kho kiểm thử"
        }
    )

    db.session.refresh(ingredient)

    assert response.status_code == 302
    assert ingredient.quantity == 15


def test_cannot_export_more_than_stock(client):
    create_user()
    login(client)

    ingredient = Ingredient(
        name="Bột trà",
        unit="kg",
        quantity=5,
        min_quantity=1
    )

    db.session.add(ingredient)
    db.session.commit()

    response = client.post(
        "/inventory/move",
        data={
            "ingredient_id": ingredient.id,
            "movement_type": "OUT",
            "quantity": "10",
            "note": "Xuất kho kiểm thử"
        },
        follow_redirects=True
    )

    db.session.refresh(ingredient)

    assert response.status_code == 200
    assert ingredient.quantity == 5


# =========================
# KIỂM THỬ HÓA ĐƠN
# =========================

def test_create_order(client):
    create_user()
    login(client)

    product = Product(
        name="Trà đào Test",
        category="Trà trái cây",
        size="M",
        price=30000,
        active=True
    )

    db.session.add(product)
    db.session.commit()

    response = client.post(
        "/orders",
        data={
            "product_id": [str(product.id)],
            "quantity": ["2"]
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    order = Order.query.order_by(Order.id.desc()).first()

    assert order is not None
    assert order.total == 60000
    assert order.status == "PAID"


# =========================
# KIỂM THỬ BÁO CÁO
# =========================

def test_reports_page(client):
    create_user()
    login(client)

    response = client.get("/reports")

    assert response.status_code == 200
    assert "Báo cáo và thống kê".encode() in response.data


def test_reports_filter_by_today(client):
    create_user()
    login(client)

    from datetime import date

    today = date.today().isoformat()

    response = client.get(
        f"/reports?period=custom&start_date={today}&end_date={today}"
    )

    assert response.status_code == 200


def test_reports_reject_invalid_date_range(client):
    create_user()
    login(client)

    response = client.get(
        "/reports?period=custom"
        "&start_date=2026-12-10"
        "&end_date=2026-12-01"
    )

    assert response.status_code == 302
    assert "/reports" in response.location
