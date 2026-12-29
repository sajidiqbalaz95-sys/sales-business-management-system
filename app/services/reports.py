from sqlalchemy import func

from app import db
from app.models.sale import Sale
from app.models.purchase import Purchase
from app.models.expense import Expense


def daily_sales_report(report_date):
    return db.session.query(
        func.count(Sale.id).label("total_invoices"),
        func.coalesce(func.sum(Sale.subtotal), 0).label("subtotal"),
        func.coalesce(func.sum(Sale.discount_amount), 0).label("discount"),
        func.coalesce(func.sum(Sale.tax_amount), 0).label("tax"),
        func.coalesce(func.sum(Sale.total_amount), 0).label("total_sales")
    ).filter(
        Sale.sale_date == report_date,
        Sale.status == "completed"
    ).first()


def monthly_sales_report(year, month):
    return db.session.query(
        func.count(Sale.id).label("total_invoices"),
        func.coalesce(func.sum(Sale.total_amount), 0).label("total_sales")
    ).filter(
        func.extract("year", Sale.sale_date) == year,
        func.extract("month", Sale.sale_date) == month,
        Sale.status == "completed"
    ).first()


def purchase_report(start_date, end_date):
    return db.session.query(
        func.count(Purchase.id).label("total_purchases"),
        func.coalesce(func.sum(Purchase.total_amount), 0).label("total_amount")
    ).filter(
        Purchase.purchase_date.between(start_date, end_date)
    ).first()


def expense_report(start_date, end_date):
    return db.session.query(
        func.count(Expense.id).label("total_expenses"),
        func.coalesce(func.sum(Expense.amount), 0).label("total_amount")
    ).filter(
        Expense.expense_date.between(start_date, end_date)
    ).first()
