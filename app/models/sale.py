from datetime import datetime, date, timezone

from app import db


class Sale(db.Model):
    __tablename__ = "sales"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    invoice_number = db.Column(
        db.String(50),
        unique=True,
        nullable=False,
        index=True
    )

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=True
    )

    sale_date = db.Column(
        db.Date,
        nullable=False,
        default=date.today
    )

    subtotal = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    discount_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    tax_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    total_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    payment_status = db.Column(
        db.String(30),
        nullable=False,
        default="unpaid"
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="draft"
    )

    notes = db.Column(
        db.Text,
        nullable=True
    )

    created_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    customer = db.relationship(
        "Customer",
        backref=db.backref("sales", lazy=True)
    )

    created_by = db.relationship(
        "User",
        backref=db.backref("created_sales", lazy=True)
    )

    def __repr__(self):
        return f"<Sale {self.invoice_number}>"
