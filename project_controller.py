from flask import Blueprint, render_template, request, redirect, url_for, session
from models.project import Project
from models.membership import Membership
from models.task import Task
from models.user import User
from models.activity_log import ActivityLog
from services.access_guard import AccessGuard

project_bp = Blueprint("project", __name__, url_prefix="/projects")


def show_board(project_id, error=None, status=200):
    """Render the board page. Also used by TaskController to show form errors."""
    project = Project.get_by_id(project_id)
    if project is None:
        return render_template("error.html", message="Project not found"), 404
    if not AccessGuard.is_member(project_id):
        return render_template("error.html", message="Access denied"), 403

    tasks = Task.get_for_project(project_id)
    tasks_by_stage = {}
    for stage in Task.STAGES:
        tasks_by_stage[stage] = [t for t in tasks if t.stage == stage]

    return render_template("project/board.html", project=project,
                           members=Membership.get_members(project_id),
                           tasks=tasks, tasks_by_stage=tasks_by_stage,
                           stages=Task.STAGES,
                           is_owner=AccessGuard.is_owner(project_id),
                           error=error), status


@project_bp.route("/")                                      # FR-10
@AccessGuard.require_login
def view_my_projects():
    projects = Project.get_for_user(session["user_id"])
    return render_template("project/list.html", projects=projects)


@project_bp.route("/new", methods=["GET", "POST"])          # FR-5
@AccessGuard.require_login
def create_project():
    if request.method == "GET":
        return render_template("project/new.html", error=None, name="", description="")

    name = request.form.get("name", "")
    description = request.form.get("description", "")

    error = Project.validate_name(name)
    if error is None and Project.name_used_by_owner(session["user_id"], name):
        error = "You already have a project with this name"
    if error:
        return render_template("project/new.html", error=error,
                               name=name, description=description), 400

    project_id = Project.create(name, description, session["user_id"])
    return redirect(url_for("project.view_board", project_id=project_id))


@project_bp.route("/<int:project_id>")
@AccessGuard.require_login
def view_board(project_id):
    return show_board(project_id)


@project_bp.route("/<int:project_id>/members", methods=["POST"])   # FR-6
@AccessGuard.require_login
def add_member(project_id):
    if Project.get_by_id(project_id) is None:
        return render_template("error.html", message="Project not found"), 404
    if not AccessGuard.is_owner(project_id):
        return render_template("error.html", message="Access denied"), 403

    email = request.form.get("email", "")
    user = User.find_by_email(email)
    error = None
    if user is None:
        error = "User not found"
    elif not user.is_active:
        error = "This account is deactivated and cannot be added"
    elif Membership.find(project_id, user.id) is not None:
        error = "This user is already a member of the project"

    if error:
        return show_board(project_id, error=error, status=400)

    Membership.create(project_id, user.id, "member")
    ActivityLog.record(project_id, session["user_id"], "added member " + user.name)
    return redirect(url_for("project.view_board", project_id=project_id))
