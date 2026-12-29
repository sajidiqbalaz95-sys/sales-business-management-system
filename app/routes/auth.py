import requests
import hashlib
import hmac
import secrets
import smtplib
import time
from email.message import EmailMessage
from sqlalchemy import or_

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, session, current_app
)
from flask_login import (
    login_user, logout_user, login_required, current_user
)

from app import db
from app.models import User


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def make_otp_hash(user_id, otp):
    secret = current_app.config["SECRET_KEY"]
    value = f"{user_id}:{otp}".encode()
    return hmac.new(
        str(secret).encode(),
        value,
        hashlib.sha256
    ).hexdigest()


def send_otp_email(email, otp):
    api_key = current_app.config.get("RESEND_API_KEY")
    sender = current_app.config.get("RESEND_FROM_EMAIL")

    if not api_key or not sender:
        raise RuntimeError("Resend email configuration is missing.")

    payload = {
        "from": sender,
        "to": [email],
        "subject": "Password Reset Verification Code",
        "text": f"""Hello,

Your password reset verification code is:

{otp}

This code expires in 10 minutes.

If you did not request a password reset, please ignore this email.

Regards,
Sales Business System
"""
    }

    response = requests.post(
        "https://api.resend.com/emails",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=20
    )

    if not response.ok:
        raise RuntimeError(
            f"Resend API error: {response.status_code} "
            f"{response.text[:300]}"
        )

    return response.json()
@auth_bp.route("/setup", methods=["GET", "POST"])
def setup():
    if User.query.count() > 0:
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not all([full_name, username, email, password]):
            flash("All fields are required.", "danger")
        elif len(password) < 10:
            flash("Password must contain at least 10 characters.", "danger")
        elif password != confirm:
            flash("Passwords do not match.", "danger")
        elif (
            User.query.filter_by(username=username).first()
            or User.query.filter_by(email=email).first()
        ):
            flash("Username or email already exists.", "danger")
        else:
            user = User(
                full_name=full_name,
                username=username,
                email=email,
                role="admin",
                is_active=True
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

            login_user(user)
            flash("Admin account created successfully.", "success")
            return redirect(url_for("home"))

    return render_template("auth/setup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if User.query.count() == 0:
        return redirect(url_for("auth.setup"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and user.is_active and user.check_password(password):
            remember = request.form.get("remember") == "1"
            login_user(user, remember=remember)
            return redirect(url_for("home"))

        flash(
            "Invalid username or password, or account is inactive.",
            "danger"
        )

    return render_template("auth/login.html")


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":
        now = int(time.time())
        last_request = session.get("otp_last_request", 0)

        if now - last_request < 60:
            flash(
                "Please wait one minute before requesting another code.",
                "warning"
            )
            return redirect(url_for("auth.forgot_password"))

        identifier = request.form.get("identifier", "").strip()

        user = User.query.filter(
            or_(
                User.username == identifier,
                User.email == identifier.lower()
            )
        ).first()

        session["otp_last_request"] = now

        # Generic response: do not reveal whether account exists.
        if user and user.is_active and user.email:
            otp = str(secrets.randbelow(900000) + 100000)

            session["reset_user_id"] = user.id
            session["reset_otp_hash"] = make_otp_hash(user.id, otp)
            session["reset_otp_expiry"] = now + 600
            session["reset_otp_attempts"] = 0
            session["reset_verified"] = False

            try:
                send_otp_email(user.email, otp)
            except Exception:
                current_app.logger.exception(
                    "Password reset email could not be sent."
                )
                session.pop("reset_user_id", None)
                session.pop("reset_otp_hash", None)
                session.pop("reset_otp_expiry", None)
                session.pop("reset_otp_attempts", None)
                session.pop("reset_verified", None)

        flash(
            "If an active account matches the details, "
            "a verification code has been sent to its registered email.",
            "info"
        )
        return redirect(url_for("auth.verify_otp"))

    return render_template("auth/forgot_password.html")


@auth_bp.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():
    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if not session.get("reset_user_id"):
        flash("Please request a password reset code first.", "warning")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        now = int(time.time())

        if now > session.get("reset_otp_expiry", 0):
            session.pop("reset_user_id", None)
            session.pop("reset_otp_hash", None)
            session.pop("reset_otp_expiry", None)
            session.pop("reset_otp_attempts", None)
            session.pop("reset_verified", None)

            flash("Verification code expired. Please request a new one.", "danger")
            return redirect(url_for("auth.forgot_password"))

        attempts = session.get("reset_otp_attempts", 0)

        if attempts >= 5:
            session.pop("reset_user_id", None)
            session.pop("reset_otp_hash", None)
            session.pop("reset_otp_expiry", None)
            session.pop("reset_otp_attempts", None)
            session.pop("reset_verified", None)

            flash("Too many incorrect attempts. Request a new code.", "danger")
            return redirect(url_for("auth.forgot_password"))

        otp = request.form.get("otp", "").strip()
        user_id = session.get("reset_user_id")
        submitted_hash = make_otp_hash(user_id, otp)

        if hmac.compare_digest(
            submitted_hash,
            session.get("reset_otp_hash", "")
        ):
            session["reset_verified"] = True
            return redirect(url_for("auth.reset_password"))

        session["reset_otp_attempts"] = attempts + 1
        flash("Incorrect verification code.", "danger")

    return render_template("auth/verify_otp.html")


@auth_bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if not session.get("reset_verified"):
        flash("Please verify your email code first.", "warning")
        return redirect(url_for("auth.forgot_password"))

    if int(time.time()) > session.get("reset_otp_expiry", 0):
        session.clear()
        flash("Verification session expired. Please start again.", "danger")
        return redirect(url_for("auth.forgot_password"))

    user = db.session.get(User, session.get("reset_user_id"))

    if not user or not user.is_active:
        session.clear()
        flash("Unable to complete password reset.", "danger")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if len(password) < 10:
            flash("Password must contain at least 10 characters.", "danger")
        elif password != confirm:
            flash("Passwords do not match.", "danger")
        else:
            user.set_password(password)
            db.session.commit()

            session.pop("reset_user_id", None)
            session.pop("reset_otp_hash", None)
            session.pop("reset_otp_expiry", None)
            session.pop("reset_otp_attempts", None)
            session.pop("reset_verified", None)

            flash(
                "Password changed successfully. Please log in.",
                "success"
            )
            return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
