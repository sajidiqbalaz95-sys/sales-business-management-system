from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app import db
from app.models import User

users_bp = Blueprint("users", __name__, url_prefix="/users")


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@users_bp.route("/")
@admin_required
def index():
    users = User.query.order_by(User.id.asc()).all()
    return render_template("users/index.html", users=users)


@users_bp.route("/add", methods=["GET", "POST"])
@admin_required
def add():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "sales_staff")

        allowed_roles = ["admin", "manager", "sales_staff", "inventory_staff", "accountant"]

        if not all([full_name, username, email, password]):
            flash("All fields are required.", "danger")
        elif len(password) < 10:
            flash("Password must contain at least 10 characters.", "danger")
        elif role not in allowed_roles:
            flash("Invalid role selected.", "danger")
        elif User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            flash("Username or email already exists.", "danger")
        else:
            user = User(
                full_name=full_name,
                username=username,
                email=email,
                role=role,
                is_active=True
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("User created successfully.", "success")
            return redirect(url_for("users.index"))

    return render_template("users/form.html", user=None)


@users_bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(user_id):
    user = db.session.get(User, user_id)
    if not user:
        abort(404)

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "")
        active = request.form.get("is_active") == "on"
        allowed_roles = ["admin", "manager", "sales_staff", "inventory_staff", "accountant"]

        duplicate_username = User.query.filter(User.username == username, User.id != user.id).first()
        duplicate_email = User.query.filter(User.email == email, User.id != user.id).first()

        if not all([full_name, username, email]):
            flash("Name, username and email are required.", "danger")
        elif role not in allowed_roles or duplicate_username or duplicate_email:
            flash("Invalid role or duplicate username/email.", "danger")
        elif password and len(password) < 10:
            flash("New password must contain at least 10 characters.", "danger")
        elif user.id == current_user.id and (not active or role != "admin"):
            flash("You cannot deactivate or remove your own admin access.", "danger")
        elif user.role == "admin" and (not active or role != "admin"):
            other_admins = User.query.filter(
                User.role == "admin",
                User.is_active.is_(True),
                User.id != user.id
            ).count()
            if other_admins == 0:
                flash("At least one active admin must remain.", "danger")
            else:
                user.full_name, user.username, user.email = full_name, username, email
                user.role, user.is_active = role, active
                if password:
                    user.set_password(password)
                db.session.commit()
                flash("User updated successfully.", "success")
                return redirect(url_for("users.index"))
        else:
            user.full_name, user.username, user.email = full_name, username, email
            user.role, user.is_active = role, active
            if password:
                user.set_password(password)
            db.session.commit()
            flash("User updated successfully.", "success")
            return redirect(url_for("users.index"))

    return render_template("users/form.html", user=user)


@users_bp.route("/<int:user_id>/deactivate", methods=["POST"])
@admin_required
def deactivate(user_id):
    user = db.session.get(User, user_id)
    if not user:
        abort(404)
    if user.id == current_user.id:
        flash("You cannot deactivate your own account.", "danger")
    elif user.role == "admin" and User.query.filter_by(role="admin", is_active=True).count() <= 1:
        flash("At least one active admin must remain.", "danger")
    else:
        user.is_active = False
        db.session.commit()
        flash("User deactivated.", "success")
    return redirect(url_for("users.index"))
