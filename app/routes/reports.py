from datetime import date, timedelta

from flask import Blueprint, render_template, request

from app.services.analytics import get_analytics_data

from app.services.reports import (
    daily_sales_report,
    monthly_sales_report,
    purchase_report,
    expense_report
)


reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/reports"
)


@reports_bp.route("/")
def index():

    today = date.today()

    default_start = today - timedelta(days=29)

    try:
        start_date = date.fromisoformat(
            request.args.get(
                "start_date",
                default_start.isoformat()
            )
        )

        end_date = date.fromisoformat(
            request.args.get(
                "end_date",
                today.isoformat()
            )
        )

        if start_date > end_date:
            raise ValueError

        if (end_date - start_date).days > 365:
            raise ValueError

    except (ValueError, TypeError):
        start_date = default_start
        end_date = today

    analytics = get_analytics_data(
        start_date,
        end_date
    )

    return render_template(
        "reports/index.html",
        analytics=analytics,
        start_date=start_date,
        end_date=end_date
    )


@reports_bp.route("/daily-sales")
def daily_sales():

    report_date = request.args.get(
        "date",
        date.today().isoformat()
    )

    try:
        report_date = date.fromisoformat(report_date)
    except (ValueError, TypeError):
        report_date = date.today()

    report = daily_sales_report(report_date)

    return render_template(
        "reports/daily_sales.html",
        report=report,
        report_date=report_date
    )


@reports_bp.route("/monthly-sales")
def monthly_sales():

    today = date.today()

    try:
        year = int(request.args.get("year", today.year))
        month = int(request.args.get("month", today.month))

        if month < 1 or month > 12:
            raise ValueError

    except (ValueError, TypeError):
        year = today.year
        month = today.month

    report = monthly_sales_report(year, month)

    return render_template(
        "reports/monthly_sales.html",
        report=report,
        year=year,
        month=month
    )


@reports_bp.route("/purchases")
def purchases():

    today = date.today()

    try:
        start_date = date.fromisoformat(
            request.args.get("start_date", today.isoformat())
        )

        end_date = date.fromisoformat(
            request.args.get("end_date", today.isoformat())
        )

        if start_date > end_date:
            raise ValueError

    except (ValueError, TypeError):
        start_date = today
        end_date = today

    report = purchase_report(start_date, end_date)

    return render_template(
        "reports/purchases.html",
        report=report,
        start_date=start_date,
        end_date=end_date
    )


@reports_bp.route("/expenses")
def expenses():

    today = date.today()

    try:
        start_date = date.fromisoformat(
            request.args.get("start_date", today.isoformat())
        )

        end_date = date.fromisoformat(
            request.args.get("end_date", today.isoformat())
        )

        if start_date > end_date:
            raise ValueError

    except (ValueError, TypeError):
        start_date = today
        end_date = today

    report = expense_report(start_date, end_date)

    return render_template(
        "reports/expenses.html",
        report=report,
        start_date=start_date,
        end_date=end_date
    )
