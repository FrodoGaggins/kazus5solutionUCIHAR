from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from app.services.auth_service import authenticate_user_account, logout_user_account, register_user_account

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated: return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        ok, errors, _ = register_user_account(request.form.to_dict(), auto_login=True)
        if ok: return redirect(url_for("main.dashboard"))
        for err in errors: flash(err, "danger")
    return render_template("pages/register.html")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated: return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        ok, errors, _ = authenticate_user_account(request.form.to_dict())
        if ok: return redirect(url_for("main.dashboard"))
        for err in errors: flash(err, "danger")
    return render_template("pages/login.html")

@auth_bp.post("/logout")
@login_required
def logout():
    logout_user_account()
    return redirect(url_for("main.index"))
