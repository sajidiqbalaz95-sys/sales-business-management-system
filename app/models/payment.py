from datetime import date, datetime, timezone

from app import db


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)

    payment_type = db.Column(db.String(20), nullable=False)

    sale_id = db.Column(
        db.Integer,
        db.ForeignKey("sales.id"),
        nullable=True,
        index=True
    )

    purchase_id = db.Column(
        db.Integer,
        db.ForeignKey("purchases.id"),
        nullable=True,
        index=True
    )

    amount = db.Column(db.Numeric(12, 2), nullable=False)

    payment_date = db.Column(db.Date, nullable=False, default=date.today)

    payment_method = db.Column(
        db.String(30),
        nullable=False,
        default="cash"
    )

    reference_number = db.Column(db.String(100), nullable=True)

    notes = db.Column(db.Text, nullable=True)

    created_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True,
        index=True
    )

    created_by = db.relationship(
        "User",
        foreign_keys=[created_by_id]
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    sale = db.relationship(
        "Sale",
        backref=db.backref("payments", lazy=True)
    )

    purchase = db.relationship(
        "Purchase",
        backref=db.backref("payments", lazy=True)
    )

    __table_args__ = (
        db.CheckConstraint(
            "amount > 0",
            name="ck_payment_amount_positive"
        ),
        db.CheckConstraint(
            "(sale_id IS NOT NULL AND purchase_id IS NULL AND payment_type = 'customer') "
            "OR "
            "(purchase_id IS NOT NULL AND sale_id IS NULL AND payment_type = 'supplier')",
            name="ck_payment_target_type"
        ),
    )
