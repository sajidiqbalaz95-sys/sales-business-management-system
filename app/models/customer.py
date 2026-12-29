from datetime import datetime, timezone

from app import db


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    full_name = db.Column(
        db.String(120),
        nullable=False,
        index=True
    )

    phone = db.Column(
        db.String(30),
        nullable=True
    )

    email = db.Column(
        db.String(120),
        nullable=True,
        index=True
    )

    address = db.Column(
        db.Text,
        nullable=True
    )

    city = db.Column(
        db.String(80),
        nullable=True
    )

    opening_balance = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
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

    def __repr__(self):
        return f"<Customer {self.full_name}>"
