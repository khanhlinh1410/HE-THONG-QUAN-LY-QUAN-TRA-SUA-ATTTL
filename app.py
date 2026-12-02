
from decimal import Decimal, InvalidOperation
from functools import wraps
from datetime import date, datetime, time, timedelta

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from sqlalchemy import func

from config import Config
from models import (
    db, User, Product, Customer, Employee,
    Ingredient, StockMovement, Order, OrderItem
)

app = Flask(__name__)
app.config.from_object(Config)

if not app.config.get("SQLALCHEMY_DATABASE_URI"):
    raise RuntimeError("Chưa cấu hình DATABASE_URL trong file .env")

db.init_app(app)


# =========================
# PHÂN QUYỀN
# =========================

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Bạn không có quyền thực hiện thao tác này.", "error")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped


# =========================
# ĐỊNH DẠNG TIỀN
# =========================

@app.template_filter("money")
def money(value):
    try:
        return f"{Decimal(value):,.0f} đ"
    except Exception:
        return "0 đ"


# =========================
# TRANG CHỦ
# =========================

@app.route("/")
def home():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# =========================
# ĐĂNG NHẬP
# =========================

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(
            username=username,
            active=True
        ).first()

        if user and user.check_password(password):
            session.clear()
            session["user_id"] = user.id
            session["username"] = user.username
            session["full_name"] = user.full_name
            session["role"] = user.role

            return redirect(url_for("dashboard"))

        flash("Tên đăng nhập hoặc mật khẩu không đúng.", "error")

    return render_template("login.html")


# =========================
# ĐĂNG KÝ TÀI KHOẢN
# =========================

@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not username or not password:
            flash("Vui lòng nhập đầy đủ thông tin.", "error")
            return render_template("register.html")

        if len(full_name) > 120:
            flash("Họ tên không được vượt quá 120 ký tự.", "error")
            return render_template("register.html")

        if len(username) < 3 or len(username) > 50:
            flash("Tên đăng nhập phải từ 3 đến 50 ký tự.", "error")
            return render_template("register.html")

        if len(password) < 8:
            flash("Mật khẩu phải có ít nhất 8 ký tự.", "error")
            return render_template("register.html")

        if password != confirm_password:
            flash("Mật khẩu xác nhận không khớp.", "error")
            return render_template("register.html")

        existing_user = User.query.filter_by(
            username=username
        ).first()

        if existing_user:
            flash("Tên đăng nhập đã tồn tại.", "error")
            return render_template("register.html")

        try:
            new_user = User(
                username=username,
                full_name=full_name,
                role="staff",
                active=True
            )

            new_user.set_password(password)

            db.session.add(new_user)
            db.session.commit()

            flash("Đăng ký thành công. Hãy đăng nhập.", "success")
            return redirect(url_for("login"))

        except Exception:
            db.session.rollback()
            flash("Không thể đăng ký tài khoản. Vui lòng thử lại.", "error")

    return render_template("register.html")


# =========================
# ĐĂNG XUẤT
# =========================

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# =========================
# DASHBOARD
# =========================

@app.route("/dashboard")
@login_required
def dashboard():
    revenue = db.session.query(
        func.coalesce(func.sum(Order.total), 0)
    ).filter(
        Order.status == "PAID"
    ).scalar()

    return render_template(
        "dashboard.html",
        product_count=Product.query.filter_by(active=True).count(),
        customer_count=Customer.query.count(),
        employee_count=Employee.query.filter_by(active=True).count(),
        order_count=Order.query.count(),
        revenue=revenue
    )


# =========================
# HÀM HIỂN THỊ DANH SÁCH
# =========================

def crud_list(model, title, endpoint, fields, search_field=None):
    q = model.query

    if endpoint == "products":
        q = q.filter(model.active == True)
    elif endpoint == "employees":
        q = q.filter(model.active == True)

    term = request.args.get("q", "").strip()

    if term and search_field:
        q = q.filter(
            getattr(model, search_field).like(f"%{term}%")
        )

    rows = q.order_by(model.id.desc()).all()

    return render_template(
        "list.html",
        title=title,
        endpoint=endpoint,
        fields=fields,
        rows=rows,
        term=term
    )


# =========================
# QUẢN LÝ SẢN PHẨM
# =========================

@app.route("/products")
@login_required
def products():
    return crud_list(
        Product,
        "Quản lý sản phẩm",
        "products",
        [
            ("name", "Tên sản phẩm"),
            ("category", "Danh mục"),
            ("size", "Size"),
            ("price", "Giá bán"),
            ("topping", "Topping")
        ],
        "name"
    )


@app.route("/products/save", methods=["POST"])
@login_required
def product_save():
    pid = request.form.get("id")
    p = db.session.get(Product, int(pid)) if pid else Product()

    if pid and not p:
        flash("Không tìm thấy sản phẩm.", "error")
        return redirect(url_for("products"))

    p.name = request.form["name"].strip()
    p.category = request.form.get("category", "Trà sữa").strip()
    p.size = request.form.get("size", "M")
    p.price = Decimal(request.form.get("price", "0"))
    p.topping = request.form.get("topping", "").strip()
    p.active = True

    db.session.add(p)
    db.session.commit()

    flash("Đã lưu sản phẩm.", "success")
    return redirect(url_for("products"))


@app.route("/products/delete/<int:pid>", methods=["POST"])
@login_required
@admin_required
def product_delete(pid):
    p = db.session.get(Product, pid)

    if p:
        p.active = False
        db.session.commit()
        flash("Đã ngừng kinh doanh sản phẩm.", "success")
    else:
        flash("Không tìm thấy sản phẩm.", "error")

    return redirect(url_for("products"))


# =========================
# QUẢN LÝ KHÁCH HÀNG
# =========================

@app.route("/customers")
@login_required
def customers():
    return crud_list(
        Customer,
        "Quản lý khách hàng",
        "customers",
        [
            ("name", "Họ tên"),
            ("phone", "Điện thoại"),
            ("email", "Email"),
            ("points", "Điểm")
        ],
        "name"
    )


@app.route("/customers/save", methods=["POST"])
@login_required
def customer_save():
    cid = request.form.get("id")
    c = db.session.get(Customer, int(cid)) if cid else Customer()

    if cid and not c:
        flash("Không tìm thấy khách hàng.", "error")
        return redirect(url_for("customers"))

    c.name = request.form["name"].strip()
    c.phone = request.form.get("phone", "").strip() or None
    c.email = request.form.get("email", "").strip() or None
    c.points = max(0, int(request.form.get("points", 0) or 0))

    db.session.add(c)
    db.session.commit()

    flash("Đã lưu thông tin khách hàng.", "success")
    return redirect(url_for("customers"))


@app.route("/customers/delete/<int:cid>", methods=["POST"])
@login_required
@admin_required
def customer_delete(cid):
    customer = db.session.get(Customer, cid)

    if not customer:
        flash("Không tìm thấy khách hàng.", "error")
        return redirect(url_for("customers"))

    if Order.query.filter_by(customer_id=cid).first():
        flash("Không thể xóa khách hàng đã có hóa đơn.", "error")
        return redirect(url_for("customers"))

    db.session.delete(customer)
    db.session.commit()

    flash("Đã xóa khách hàng thành công.", "success")
    return redirect(url_for("customers"))


# =========================
# QUẢN LÝ NHÂN VIÊN
# =========================

@app.route("/employees")
@login_required
@admin_required
def employees():
    return crud_list(
        Employee,
        "Quản lý nhân viên",
        "employees",
        [
            ("name", "Họ tên"),
            ("phone", "Điện thoại"),
            ("position", "Chức vụ"),
            ("shift", "Ca làm")
        ],
        "name"
    )


@app.route("/employees/save", methods=["POST"])
@login_required
@admin_required
def employee_save():
    eid = request.form.get("id")
    e = db.session.get(Employee, int(eid)) if eid else Employee()

    if eid and not e:
        flash("Không tìm thấy nhân viên.", "error")
        return redirect(url_for("employees"))

    e.name = request.form["name"].strip()
    e.phone = request.form.get("phone", "").strip() or None
    e.position = request.form.get("position", "Nhân viên").strip()
    e.shift = request.form.get("shift", "Chưa xếp ca").strip()
    e.active = True

    db.session.add(e)
    db.session.commit()

    flash("Đã lưu thông tin nhân viên.", "success")
    return redirect(url_for("employees"))


@app.route("/employees/delete/<int:eid>", methods=["POST"])
@login_required
@admin_required
def employee_delete(eid):
    employee = db.session.get(Employee, eid)

    if not employee:
        flash("Không tìm thấy nhân viên.", "error")
        return redirect(url_for("employees"))

    employee.active = False
    db.session.commit()

    flash("Đã ngừng hoạt động nhân viên.", "success")
    return redirect(url_for("employees"))


# =========================
# QUẢN LÝ KHO
# =========================

@app.route("/inventory")
@login_required
@admin_required
def inventory():
    return crud_list(
        Ingredient,
        "Quản lý kho nguyên liệu",
        "inventory",
        [
            ("name", "Nguyên liệu"),
            ("unit", "Đơn vị"),
            ("quantity", "Tồn kho"),
            ("min_quantity", "Mức cảnh báo"),
            ("supplier", "Nhà cung cấp")
        ],
        "name"
    )


@app.route("/inventory/save", methods=["POST"])
@login_required
@admin_required
def ingredient_save():
    iid = request.form.get("id")
    ing = db.session.get(Ingredient, int(iid)) if iid else Ingredient()

    if iid and not ing:
        flash("Không tìm thấy nguyên liệu.", "error")
        return redirect(url_for("inventory"))

    ing.name = request.form["name"].strip()
    ing.unit = request.form.get("unit", "kg").strip()
    ing.quantity = Decimal(request.form.get("quantity", "0"))
    ing.min_quantity = Decimal(request.form.get("min_quantity", "0"))
    ing.supplier = request.form.get("supplier", "").strip()

    db.session.add(ing)
    db.session.commit()

    flash("Đã lưu nguyên liệu.", "success")
    return redirect(url_for("inventory"))


@app.route("/inventory/move", methods=["POST"])
@login_required
@admin_required
def inventory_move():
    try:
        ing = db.session.get(
            Ingredient,
            int(request.form["ingredient_id"])
        )

        qty = Decimal(request.form["quantity"])
        kind = request.form["movement_type"]

    except (ValueError, InvalidOperation, KeyError):
        flash("Thông tin nhập/xuất kho không hợp lệ.", "error")
        return redirect(url_for("inventory"))

    if not ing or qty <= 0 or kind not in ("IN", "OUT"):
        flash("Thông tin nhập/xuất kho không hợp lệ.", "error")

    elif kind == "OUT" and qty > ing.quantity:
        flash("Không đủ tồn kho để xuất.", "error")

    else:
        if kind == "IN":
            ing.quantity += qty
        else:
            ing.quantity -= qty

        db.session.add(
            StockMovement(
                ingredient_id=ing.id,
                movement_type=kind,
                quantity=qty,
                note=request.form.get("note", "")
            )
        )

        db.session.commit()
        flash("Đã cập nhật kho.", "success")

    return redirect(url_for("inventory"))


# =========================
# QUẢN LÝ HÓA ĐƠN
# =========================

@app.route("/orders", methods=["GET", "POST"])
@login_required
def orders():
    if request.method == "POST":
        product_ids = request.form.getlist("product_id")
        quantities = request.form.getlist("quantity")

        if not product_ids:
            flash("Hãy chọn ít nhất một sản phẩm.", "error")
            return redirect(url_for("orders"))

        order = Order(total=0, status="PAID")
        db.session.add(order)
        db.session.flush()

        total = Decimal("0")

        for pid, qty_text in zip(product_ids, quantities):
            try:
                p = db.session.get(Product, int(pid))
                qty = int(qty_text)
            except (ValueError, TypeError):
                db.session.rollback()
                flash("Sản phẩm hoặc số lượng không hợp lệ.", "error")
                return redirect(url_for("orders"))

            if not p or qty < 1 or not p.active:
                db.session.rollback()
                flash("Sản phẩm hoặc số lượng không hợp lệ.", "error")
                return redirect(url_for("orders"))

            total += Decimal(p.price) * qty

            db.session.add(
                OrderItem(
                    order_id=order.id,
                    product_id=p.id,
                    quantity=qty,
                    unit_price=p.price
                )
            )

        order.total = total
        db.session.commit()

        flash(
            f"Đã tạo hóa đơn #{order.id} – {money(total)}.",
            "success"
        )
        return redirect(url_for("orders"))

    return render_template(
        "orders.html",
        products=Product.query.filter_by(active=True).order_by(Product.name).all(),
        orders=Order.query.order_by(Order.id.desc()).limit(50).all()
    )


# =========================
# BÁO CÁO VÀ THỐNG KÊ
# =========================

@app.route("/reports")
@login_required
@admin_required
def reports():
    period = request.args.get("period", "all")
    start_text = request.args.get("start_date", "").strip()
    end_text = request.args.get("end_date", "").strip()

    today = date.today()
    start_date = None
    end_date = None

    if period == "today":
        start_date = today
        end_date = today

    elif period == "month":
        start_date = today.replace(day=1)
        end_date = today

    elif period == "year":
        start_date = today.replace(month=1, day=1)
        end_date = today

    elif period == "custom":
        try:
            if start_text:
                start_date = datetime.strptime(
                    start_text, "%Y-%m-%d"
                ).date()

            if end_text:
                end_date = datetime.strptime(
                    end_text, "%Y-%m-%d"
                ).date()

        except ValueError:
            flash("Ngày lọc không hợp lệ.", "error")
            return redirect(url_for("reports"))

        if start_date and end_date and start_date > end_date:
            flash("Ngày bắt đầu không được sau ngày kết thúc.", "error")
            return redirect(url_for("reports"))

    else:
        period = "all"

    filters = [Order.status == "PAID"]

    if start_date:
        filters.append(
            Order.created_at >= datetime.combine(
                start_date, time.min
            )
        )

    if end_date:
        filters.append(
            Order.created_at < datetime.combine(
                end_date + timedelta(days=1), time.min
            )
        )

    revenue = db.session.query(
        func.coalesce(func.sum(Order.total), 0)
    ).filter(*filters).scalar()

    order_count = Order.query.filter(*filters).count()

    best = db.session.query(
        Product.name,
        func.sum(OrderItem.quantity).label("qty")
    ).join(
        OrderItem,
        Product.id == OrderItem.product_id
    ).join(
        Order,
        Order.id == OrderItem.order_id
    ).filter(
        *filters
    ).group_by(
        Product.name
    ).order_by(
        func.sum(OrderItem.quantity).desc()
    ).limit(5).all()

    return render_template(
        "reports.html",
        revenue=revenue,
        order_count=order_count,
        best=best,
        period=period,
        start_date=start_date.isoformat() if start_date else "",
        end_date=end_date.isoformat() if end_date else ""
    )


# =========================
# CHI TIẾT HÓA ĐƠN
# =========================

@app.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    order = db.session.get(Order, order_id)

    if not order:
        flash("Không tìm thấy hóa đơn.", "error")
        return redirect(url_for("orders"))

    return render_template(
        "order_detail.html",
        order=order
    )


if __name__ == "__main__":
    app.run(debug=True)
