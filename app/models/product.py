from datetime import datetime, timezone

from app import db


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(150),
        nullable=False,
        index=True
    )

    sku = db.Column(
        db.String(50),
        unique=True,
        nullable=False,
        index=True
    )

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id"),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    purchase_price = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    selling_price = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    stock_quantity = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    reorder_level = db.Column(
        db.Integer,
        nullable=False,
        default=5
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    category = db.relationship(
        "Category",
        backref=db.backref("products", lazy=True)
    )

    def __repr__(self):
        return f"<Product {self.name}>"
