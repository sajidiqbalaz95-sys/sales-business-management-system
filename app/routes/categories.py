from flask import Blueprint, render_template, request, redirect, url_for, flash
from app import db
from app.models.category import Category

categories_bp = Blueprint(
    "categories",
    __name__,
    url_prefix="/categories"
)


@categories_bp.route("/")
def index():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "all")

    query = Category.query

    if search:
        query = query.filter(
            db.or_(
                Category.name.ilike(f"%{search}%"),
                Category.description.ilike(f"%{search}%")
            )
        )

    if status == "active":
        query = query.filter(Category.is_active.is_(True))
    elif status == "inactive":
        query = query.filter(Category.is_active.is_(False))

    categories = query.order_by(Category.id.desc()).all()

    total_count = Category.query.count()
    active_count = Category.query.filter_by(is_active=True).count()
    inactive_count = Category.query.filter_by(is_active=False).count()

    return render_template(
        "categories/index.html",
        categories=categories,
        search=search,
        status=status,
        total_count=total_count,
        active_count=active_count,
        inactive_count=inactive_count
    )

@categories_bp.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("Category name is required.", "danger")
            return render_template("categories/form.html", category=None)

        existing = Category.query.filter(
            db.func.lower(Category.name) == name.lower()
        ).first()

        if existing:
            flash("This category already exists.", "danger")
            return render_template("categories/form.html", category=None)

        category = Category(
            name=name,
            description=description or None
        )

        db.session.add(category)
        db.session.commit()

        flash("Category added successfully.", "success")
        return redirect(url_for("categories.index"))

    return render_template("categories/form.html", category=None)


@categories_bp.route("/edit/<int:category_id>", methods=["GET", "POST"])
def edit(category_id):
    category = db.get_or_404(Category, category_id)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        existing = Category.query.filter(
            db.func.lower(Category.name) == name.lower(),
            Category.id != category.id
        ).first()

        if not name or existing:
            flash("Enter a valid, unique category name.", "danger")
            return render_template("categories/form.html", category=category)

        category.name = name
        category.description = description or None

        db.session.commit()
        flash("Category updated successfully.", "success")
        return redirect(url_for("categories.index"))

    return render_template("categories/form.html", category=category)


@categories_bp.route("/delete/<int:category_id>", methods=["POST"])
def delete(category_id):
    category = db.get_or_404(Category, category_id)

    category.is_active = False
    db.session.commit()

    flash("Category deactivated successfully.", "success")
    return redirect(url_for("categories.index"))
