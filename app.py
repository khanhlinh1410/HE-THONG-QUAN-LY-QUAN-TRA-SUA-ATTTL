from decimal import Decimal, InvalidOperation
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from sqlalchemy import func
from config import Config
from models import db, User, Product, Customer, Employee, Ingredient, StockMovement, Order, OrderItem

app = Flask(__name__)
app.config.from_object(Config)
if not app.config.get("SQLALCHEMY_DATABASE_URI"):
    raise RuntimeError("Chưa cấu hình DATABASE_URL trong file .env")
db.init_app(app)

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

@app.template_filter("money")
def money(value):
    try:
        return f"{Decimal(value):,.0f} đ"
    except Exception:
        return "0 đ"

@app.route("/")
def home():
    return redirect(url_for("dashboard") if session.get("user_id") else url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username", "").strip(), active=True).first()
        if user and user.check_password(request.form.get("password", "")):
            session.clear()
            session["user_id"] = user.id
            session["username"] = user.username
            session["full_name"] = user.full_name
            session["role"] = user.role
            return redirect(url_for("dashboard"))
        flash("Tên đăng nhập hoặc mật khẩu không đúng.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    revenue = db.session.query(func.coalesce(func.sum(Order.total), 0)).filter(Order.status == "PAID").scalar()
    return render_template("dashboard.html",
        product_count=Product.query.filter_by(active=True).count(),
        customer_count=Customer.query.count(),
        employee_count=Employee.query.filter_by(active=True).count(),
        order_count=Order.query.count(), revenue=revenue)

def crud_list(model, title, endpoint, fields, search_field=None):
    q = model.query
    term = request.args.get("q", "").strip()
    if term and search_field:
        q = q.filter(getattr(model, search_field).like(f"%{term}%"))
    return render_template("list.html", title=title, endpoint=endpoint, fields=fields, rows=q.order_by(model.id.desc()).all(), term=term)

@app.route("/products")
@login_required
def products():
    return crud_list(Product, "Quản lý sản phẩm", "products", [("name","Tên sản phẩm"),("category","Danh mục"),("size","Size"),("price","Giá"),("topping","Topping")], "name")

@app.route("/products/save", methods=["POST"])
@login_required
def product_save():
    pid = request.form.get("id")
    p = db.session.get(Product, int(pid)) if pid else Product()
    p.name = request.form["name"].strip()
    p.category = request.form.get("category", "Lục trà")
    p.size = request.form.get("size", "M")
    p.price = Decimal(request.form.get("price", "0"))
    p.topping = request.form.get("topping", "")
    p.active = True
    db.session.add(p); db.session.commit()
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
    return redirect(url_for("products"))

@app.route("/customers")
@login_required
def customers():
    return crud_list(Customer, "Quản lý khách hàng", "customers", [("name","Họ tên"),("phone","Điện thoại"),("email","Email"),("points","Điểm")], "name")

@app.route("/customers/save", methods=["POST"])
@login_required
def customer_save():
    cid = request.form.get("id")
    c = db.session.get(Customer, int(cid)) if cid else Customer()
    c.name = request.form["name"].strip()
    c.phone = request.form.get("phone") or None
    c.email = request.form.get("email") or None
    db.session.add(c); db.session.commit()
    flash("Đã lưu khách hàng.", "success")
    return redirect(url_for("customers"))

@app.route("/employees")
@login_required
@admin_required
def employees():
    return crud_list(Employee, "Quản lý nhân viên", "employees", [("name","Họ tên"),("phone","Điện thoại"),("position","Chức vụ"),("shift","Ca làm")], "name")

@app.route("/employees/save", methods=["POST"])
@login_required
@admin_required
def employee_save():
    eid = request.form.get("id")
    e = db.session.get(Employee, int(eid)) if eid else Employee()
    e.name = request.form["name"].strip()
    e.phone = request.form.get("phone") or None
    e.position = request.form.get("position", "Nhân viên")
    e.shift = request.form.get("shift", "Chưa xếp ca")
    db.session.add(e); db.session.commit()
    flash("Đã lưu nhân viên.", "success")
    return redirect(url_for("employees"))

@app.route("/inventory")
@login_required
@admin_required
def inventory():
    return crud_list(Ingredient, "Quản lý kho nguyên liệu", "inventory", [("name","Nguyên liệu"),("unit","Đơn vị"),("quantity","Tồn kho"),("min_quantity","Mức cảnh báo"),("supplier","Nhà cung cấp")], "name")

@app.route("/inventory/save", methods=["POST"])
@login_required
@admin_required
def ingredient_save():
    iid = request.form.get("id")
    ing = db.session.get(Ingredient, int(iid)) if iid else Ingredient()
    ing.name = request.form["name"].strip()
    ing.unit = request.form.get("unit", "kg")
    ing.quantity = Decimal(request.form.get("quantity", "0"))
    ing.min_quantity = Decimal(request.form.get("min_quantity", "0"))
    ing.supplier = request.form.get("supplier", "")
    db.session.add(ing); db.session.commit()
    flash("Đã lưu nguyên liệu.", "success")
    return redirect(url_for("inventory"))

@app.route("/inventory/move", methods=["POST"])
@login_required
@admin_required
def inventory_move():
    ing = db.session.get(Ingredient, int(request.form["ingredient_id"]))
    qty = Decimal(request.form["quantity"])
    kind = request.form["movement_type"]
    if not ing or qty <= 0 or kind not in ("IN", "OUT"):
        flash("Thông tin nhập/xuất kho không hợp lệ.", "error")
    elif kind == "OUT" and qty > ing.quantity:
        flash("Không đủ tồn kho để xuất.", "error")
    else:
        ing.quantity = ing.quantity + qty if kind == "IN" else ing.quantity - qty
        db.session.add(StockMovement(ingredient_id=ing.id, movement_type=kind, quantity=qty, note=request.form.get("note","")))
        db.session.commit()
        flash("Đã cập nhật kho.", "success")
    return redirect(url_for("inventory"))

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
        db.session.add(order); db.session.flush()
        total = Decimal("0")
        for pid, qty_text in zip(product_ids, quantities):
            p = db.session.get(Product, int(pid))
            qty = int(qty_text)
            if not p or qty < 1 or not p.active:
                db.session.rollback(); flash("Sản phẩm hoặc số lượng không hợp lệ.", "error"); return redirect(url_for("orders"))
            total += Decimal(p.price) * qty
            db.session.add(OrderItem(order_id=order.id, product_id=p.id, quantity=qty, unit_price=p.price))
        order.total = total
        db.session.commit()
        flash(f"Đã tạo hóa đơn #{order.id} – {money(total)}.", "success")
        return redirect(url_for("orders"))
    return render_template("orders.html", products=Product.query.filter_by(active=True).order_by(Product.name).all(), orders=Order.query.order_by(Order.id.desc()).limit(50).all())

@app.route("/reports")
@login_required
@admin_required
def reports():
    revenue = db.session.query(func.coalesce(func.sum(Order.total), 0)).filter(Order.status == "PAID").scalar()
    return render_template("reports.html", revenue=revenue, order_count=Order.query.filter_by(status="PAID").count(),
                           best= db.session.query(Product.name, func.sum(OrderItem.quantity).label("qty"))
                           .join(OrderItem, Product.id == OrderItem.product_id).group_by(Product.name)
                           .order_by(func.sum(OrderItem.quantity).desc()).limit(5).all())

if __name__ == "__main__":
    app.run(debug=True)
