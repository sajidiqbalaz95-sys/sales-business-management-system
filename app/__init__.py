from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect

from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

    from flask import request, redirect, url_for, abort
    from flask_login import current_user

    @app.before_request
    def require_login():
        if request.endpoint in ("static", "auth.login", "auth.setup", "auth.logout", "auth.forgot_password", "auth.verify_otp", "auth.reset_password"):
            return None

        from app.models import User
        from flask_login import logout_user

        if User.query.count() == 0:
            return redirect(url_for("auth.setup"))

        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))

        if not current_user.is_active:
            logout_user()
            return redirect(url_for("auth.login"))

        endpoint = request.endpoint or ""
        role = current_user.role

        # Admin: complete access
        if role == "admin":
            return None

        # Manager: all business modules, no user management
        if role == "manager":
            if endpoint.startswith("users."):
                abort(403)
            return None

        # Sales Staff
        permissions = {
            "sales_staff": (
                "home",
                "sales.",
                "customers.",
            ),

            # Inventory Staff
            "inventory_staff": (
                "home",
                "products",
                "add_product",
                "products.",
                "categories.",
                "suppliers.",
                "purchases.",
                "inventory.",
            ),

            # Accountant: sales and purchases are view-only
            "accountant": (
                "home",
                "reports.",
                "expenses.",
                "payments.",
                "sales.index",
                "purchases.index",
            ),
        }

        allowed = permissions.get(role, ())

        if not any(
            endpoint == item or endpoint.startswith(item)
            for item in allowed
        ):
            abort(403)

        # Accountant cannot create or complete sales/purchases.
        return None

    @app.route("/")
    def home():
        from app.services.dashboard import get_dashboard_data
        dashboard = get_dashboard_data()

        from app.models.sale import Sale
        recent_sales = Sale.query.order_by(
            Sale.sale_date.desc(), Sale.id.desc()
        ).limit(5).all()

        return render_template(
            "index.html",
            dashboard=dashboard,
            recent_sales=recent_sales,
            monthly_sales=dashboard["monthly_sales"]
        )

    @app.route("/products")
    def products():
        from flask import request
        from app.models.product import Product
        from app.models.category import Category

        query = Product.query

        search = request.args.get("search", "").strip()

        if search:
            query = query.filter(
                db.or_(
                    Product.name.ilike(f"%{search}%"),
                    Product.sku.ilike(f"%{search}%")
                )
            )

        category_id = request.args.get("category_id", "").strip()

        if category_id:
            try:
                query = query.filter(
                    Product.category_id == int(category_id)
                )
            except ValueError:
                category_id = ""

        status = request.args.get("status", "all")

        if status == "active":
            query = query.filter(Product.is_active.is_(True))
        elif status == "inactive":
            query = query.filter(Product.is_active.is_(False))

        stock = request.args.get("stock", "all")

        if stock == "low":
            query = query.filter(
                Product.stock_quantity > 0,
                Product.stock_quantity <= Product.reorder_level
            )
        elif stock == "out":
            query = query.filter(Product.stock_quantity == 0)

        products = query.order_by(Product.id.desc()).all()
        categories = Category.query.order_by(Category.name.asc()).all()

        return render_template(
            "products.html",
            products=products,
            categories=categories,
            search=search,
            category_id=category_id,
            status=status,
            stock=stock
        )
    @app.route("/products/add", methods=["GET", "POST"])
    def add_product():
        from flask import request, redirect, url_for, flash
        from decimal import Decimal, InvalidOperation
        from app.models.product import Product
        from app.models.category import Category

        categories = Category.query.filter_by(is_active=True).all()

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            sku = request.form.get("sku", "").strip()
            category_id = request.form.get("category_id", "").strip()
            description = request.form.get("description", "").strip()

            try:
                purchase_price = Decimal(request.form.get("purchase_price", ""))
                selling_price = Decimal(request.form.get("selling_price", ""))
                stock_quantity = int(request.form.get("stock_quantity", ""))
                reorder_level = int(request.form.get("reorder_level", "5"))

                category = db.session.get(Category, int(category_id))

                if not name or not sku or not category or not category.is_active:
                    raise ValueError("Name, SKU and a valid category are required.")

                if Product.query.filter_by(sku=sku).first():
                    raise ValueError("This SKU already exists.")

                if purchase_price < 0 or selling_price < 0 or stock_quantity < 0 or reorder_level < 0:
                    raise ValueError("Prices and stock values cannot be negative.")

                product = Product(
                    name=name,
                    sku=sku,
                    category_id=category.id,
                    description=description or None,
                    purchase_price=purchase_price,
                    selling_price=selling_price,
                    stock_quantity=stock_quantity,
                    reorder_level=reorder_level
                )

                db.session.add(product)
                db.session.commit()
                flash("Product added successfully.", "success")
                return redirect(url_for("products"))

            except (ValueError, InvalidOperation, TypeError):
                db.session.rollback()
                flash("Please check all product details and try again.", "danger")

        return render_template("product_form.html", categories=categories)
    from app.routes.categories import categories_bp
    app.register_blueprint(categories_bp)

    from app.routes.reports import reports_bp
    app.register_blueprint(reports_bp)

    from app.routes.products import products_bp
    app.register_blueprint(products_bp)

    from app.routes.suppliers import suppliers_bp
    app.register_blueprint(suppliers_bp)

    from app.routes.purchases import purchases_bp
    app.register_blueprint(purchases_bp)

    from app.routes.sales import sales_bp
    app.register_blueprint(sales_bp)

    from app.routes.customers import customers_bp
    app.register_blueprint(customers_bp)

    from app.routes.expenses import expenses_bp
    app.register_blueprint(expenses_bp)

    from app.routes.inventory import inventory_bp
    app.register_blueprint(inventory_bp)
    from app.routes.payments import payments_bp
    app.register_blueprint(payments_bp)

    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    from app.routes.users import users_bp
    app.register_blueprint(users_bp)

    return app
