from flask import Blueprint, render_template, request, redirect, url_for, flash
from decimal import Decimal, InvalidOperation

from app import db
from app.models.product import Product
from app.models.category import Category

products_bp = Blueprint(
    "products",
    __name__,
    url_prefix="/products"
)


@products_bp.route("/edit/<int:product_id>", methods=["GET", "POST"])
def edit(product_id):
    product = db.get_or_404(Product, product_id)
    categories = Category.query.filter_by(is_active=True).all()

    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            sku = request.form.get("sku", "").strip()
            category_id = int(request.form.get("category_id", ""))
            purchase_price = Decimal(request.form.get("purchase_price", ""))
            selling_price = Decimal(request.form.get("selling_price", ""))
            stock_quantity = int(request.form.get("stock_quantity", ""))
            reorder_level = int(request.form.get("reorder_level", "5"))
            description = request.form.get("description", "").strip()

            category = db.session.get(Category, category_id)

            existing_sku = Product.query.filter(
                Product.sku == sku,
                Product.id != product.id
            ).first()

            if not name or not sku or not category or not category.is_active:
                raise ValueError("Enter valid product details.")

            if existing_sku:
                raise ValueError("This SKU already exists.")

            if (
                not purchase_price.is_finite()
                or not selling_price.is_finite()
                or purchase_price < 0
                or selling_price < 0
                or stock_quantity < 0
                or reorder_level < 0
            ):
                raise ValueError("Invalid price or stock value.")

            product.name = name
            product.sku = sku
            product.category_id = category.id
            product.purchase_price = purchase_price
            product.selling_price = selling_price
            product.stock_quantity = stock_quantity
            product.reorder_level = reorder_level
            product.description = description or None

            db.session.commit()
            flash("Product updated successfully.", "success")
            return redirect(url_for("products"))

        except (ValueError, InvalidOperation, TypeError):
            db.session.rollback()
            flash("Please check all product details and try again.", "danger")

    return render_template(
        "product_form.html",
        categories=categories,
        product=product
    )


@products_bp.route("/deactivate/<int:product_id>", methods=["POST"])
def deactivate(product_id):
    product = db.get_or_404(Product, product_id)

    product.is_active = False
    db.session.commit()

    flash("Product deactivated successfully.", "success")
    return redirect(url_for("products"))


@products_bp.route("/reactivate/<int:product_id>", methods=["POST"])
def reactivate(product_id):
    product = db.get_or_404(Product, product_id)

    product.is_active = True
    db.session.commit()

    flash("Product reactivated successfully.", "success")
    return redirect(url_for("products"))
