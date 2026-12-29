from app import db
from app.models.product import Product


def increase_stock(product_id, quantity):
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    product = db.session.get(Product, product_id)

    if product is None:
        raise ValueError("Product not found.")

    product.stock_quantity += quantity

    return product.stock_quantity


def decrease_stock(product_id, quantity):
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    product = db.session.get(Product, product_id)

    if product is None:
        raise ValueError("Product not found.")

    if product.stock_quantity < quantity:
        raise ValueError(
            f"Insufficient stock for {product.name}."
        )

    product.stock_quantity -= quantity

    return product.stock_quantity


def get_low_stock_products():
    return Product.query.filter(
        Product.is_active.is_(True),
        Product.stock_quantity <= Product.reorder_level
    ).order_by(Product.stock_quantity.asc()).all()
