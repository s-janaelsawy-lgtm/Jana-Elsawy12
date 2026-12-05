from flask import Blueprint, render_template, session
from models.user import User
from services.access_guard import AccessGuard

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/users")                                   # FR-19
@AccessGuard.require_role("admin")
def list_users():
    return render_template("admin/users.html", users=User.get_all())
