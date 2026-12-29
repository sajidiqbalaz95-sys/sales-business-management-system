from flask import Blueprint, render_template, request, redirect, url_for, flash

from app import db
from app.models.product import Product
from app.models.category import Category
from app.services.inventory import increase_stock, decrease_stock, get_low_stock_products


inventory_bp = Blueprint(
    "inventory",
    __name__,
    url_prefix="/inventory"
)


@inventory_bp.route("/")
def index():
    search = request.args.get("q", "").strip()
    category_id = request.args.get("category_id", "").strip()
    stock_status = request.args.get("stock_status", "all").strip()

    base_query = Product.query.filter_by(is_active=True)

    # Overall inventory statistics (not affected by filters)
    total_active_products = base_query.count()

    all_products = base_query.all()

    total_stock_units = sum(
        product.stock_quantity for product in all_products
    )

    # Filtered product query
    query = Product.query.filter_by(is_active=True)

    if search:
        query = query.filter(
            db.or_(
                Product.name.ilike(f"%{search}%"),
                Product.sku.ilike(f"%{search}%")
            )
        )

    if category_id.isdigit():
        query = query.filter(
            Product.category_id == int(category_id)
        )
    else:
        category_id = ""

    if stock_status == "in_stock":
        query = query.filter(
            Product.stock_quantity > Product.reorder_level
        )

    elif stock_status == "low_stock":
        query = query.filter(
            Product.stock_quantity > 0,
            Product.stock_quantity <= Product.reorder_level
        )

    elif stock_status == "out_of_stock":
        query = query.filter(
            Product.stock_quantity == 0
        )

    elif stock_status != "all":
        stock_status = "all"

    products = query.order_by(Product.name.asc()).all()

    categories = Category.query.filter_by(
        is_active=True
    ).order_by(Category.name.asc()).all()

    low_stock_products = get_low_stock_products()

    return render_template(
        "inventory/index.html",
        products=products,
        categories=categories,
        low_stock_products=low_stock_products,
        total_stock_units=total_stock_units,
        total_active_products=total_active_products,
        search=search,
        selected_category=category_id,
        stock_status=stock_status
    )


@inventory_bp.route("/adjust/<int:product_id>", methods=["POST"])
def adjust(product_id):
    product = db.get_or_404(Product, product_id)

    if not product.is_active:
        flash("Inactive products cannot be adjusted.", "danger")
        return redirect(url_for("inventory.index"))

    try:
        quantity = int(request.form.get("quantity", ""))
        adjustment = request.form.get("adjustment", "").strip()

        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")

        if adjustment == "increase":
            new_stock = increase_stock(product.id, quantity)

        elif adjustment == "decrease":
            new_stock = decrease_stock(product.id, quantity)

        else:
            raise ValueError("Invalid stock adjustment type.")

        db.session.commit()

        flash(
            f"{product.name} stock updated. New stock: {new_stock}",
            "success"
        )

    except (ValueError, TypeError) as error:
        db.session.rollback()
        flash(str(error), "danger")

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("inventory.index"))
