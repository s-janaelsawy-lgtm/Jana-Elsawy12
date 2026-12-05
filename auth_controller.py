from flask import Blueprint, render_template, request, redirect, url_for, session
from models.user import User

auth_bp = Blueprint("auth", __name__)


def home_for(role):
    """Where a user lands after login: Admin -> user list, others -> projects (FR-2)."""
    if role == "admin":
        return url_for("admin.list_users")
    return url_for("project.view_my_projects")


@auth_bp.route("/register", methods=["GET", "POST"])        # FR-1
def register():
    if request.method == "GET":
        return render_template("auth/register.html", error=None, name="", email="")

    name = request.form.get("name", "")
    email = request.form.get("email", "")
    password = request.form.get("password", "")

    error = User.validate_registration(name, email, password)
    if error is None and User.find_by_email(email) is not None:
        error = "This email is already registered"
    if error:
        return render_template("auth/register.html", error=error,
                               name=name, email=email), 400

    User.create(name, email, password)
    return render_template("auth/login.html", error=None, email=email.strip(),
                           message="Account created. You can log in now.")


@auth_bp.route("/login", methods=["GET", "POST"])           # FR-2
def login():
    if request.method == "GET":
        return render_template("auth/login.html", error=None, message=None, email="")

    email = request.form.get("email", "")
    password = request.form.get("password", "")

    user = User.find_by_email(email)
    if user is None or not user.check_password(password):
        return render_template("auth/login.html", error="Invalid email or password",
                               message=None, email=email), 401
    if not user.is_active:
        return render_template("auth/login.html", error="Your account is deactivated",
                               message=None, email=email), 403

    session.clear()
    session["user_id"] = user.id
    session["role"] = user.role
    session["name"] = user.name
    return redirect(home_for(user.role))


@auth_bp.route("/logout")                                   # FR-3
def logout():
    # Works even if the session already expired: no error, just the login page.
    session.clear()
    return redirect(url_for("auth.login"))
