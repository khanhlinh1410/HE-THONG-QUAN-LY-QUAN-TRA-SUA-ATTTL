from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.Unicode(120), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="staff")
    active = db.Column(db.Boolean, default=True, nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(80), nullable=False, default="Lục trà")
    size = db.Column(db.String(10), nullable=False, default="M")
    price = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    topping = db.Column(db.String(120), default="")
    active = db.Column(db.Boolean, nullable=False, default=True)

class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), unique=True)
    email = db.Column(db.String(120))
    points = db.Column(db.Integer, nullable=False, default=0)

class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20))
    position = db.Column(db.String(60), default="Nhân viên")
    shift = db.Column(db.String(60), default="Chưa xếp ca")
    active = db.Column(db.Boolean, nullable=False, default=True)

class Ingredient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    unit = db.Column(db.String(30), nullable=False, default="kg")
    quantity = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    min_quantity = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    supplier = db.Column(db.String(120), default="")

class StockMovement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ingredient_id = db.Column(db.Integer, db.ForeignKey("ingredient.id"), nullable=False)
    movement_type = db.Column(db.String(10), nullable=False)  # IN / OUT
    quantity = db.Column(db.Numeric(12, 2), nullable=False)
    note = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    ingredient = db.relationship("Ingredient")

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employee.id"))
    total = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    status = db.Column(db.String(20), nullable=False, default="PAID")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    customer = db.relationship("Customer")
    employee = db.relationship("Employee")
    items = db.relationship("OrderItem", cascade="all, delete-orphan", backref="order")

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    product = db.relationship("Product")
