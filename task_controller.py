from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify
from models.task import Task
from models.project import Project
from models.activity_log import ActivityLog
from services.access_guard import AccessGuard
from controllers.project_controller import show_board

task_bp = Blueprint("task", __name__, url_prefix="/tasks")


def board_url(project_id):
    return url_for("project.view_board", project_id=project_id)


def load_task_for_member(task_id):
    """Return (task, error_response). error_response is None when access is allowed."""
    task = Task.get_by_id(task_id)
    if task is None:
        return None, (render_template("error.html", message="Task not found"), 404)
    if not AccessGuard.is_member(task.project_id):
        return None, (render_template("error.html", message="Access denied"), 403)
    return task, None


@task_bp.route("/create/<int:project_id>", methods=["POST"])        # FR-11 (+ optional FR-14)
@AccessGuard.require_login
def create_task(project_id):
    if Project.get_by_id(project_id) is None:
        return render_template("error.html", message="Project not found"), 404
    if not AccessGuard.is_member(project_id):
        return render_template("error.html", message="Access denied"), 403

    title = request.form.get("title", "")
    description = request.form.get("description", "")
    error = Task.validate_title(title)
    due_date = None
    if error is None:
        due_date, error = Task.parse_due_date(request.form.get("due_date", ""))
    if error:
        return show_board(project_id, error=error, status=400)

    Task.create(project_id, title, description, due_date)
    ActivityLog.record(project_id, session["user_id"], "created task '" + title.strip() + "'")
    return redirect(board_url(project_id))


@task_bp.route("/<int:task_id>/edit", methods=["POST"])             # FR-12
@AccessGuard.require_login
def edit_task(task_id):
    task, denied = load_task_for_member(task_id)
    if denied:
        return denied

    title = request.form.get("title", "")
    description = request.form.get("description", "")
    error = Task.validate_title(title)
    if error:
        
        return show_board(task.project_id, error=error, status=400)

    Task.update(task_id, title, description)
    ActivityLog.record(task.project_id, session["user_id"],
                       "edited task '" + title.strip() + "'")
    return redirect(board_url(task.project_id))


@task_bp.route("/<int:task_id>/due-date", methods=["POST"])         # FR-14
@AccessGuard.require_login
def set_due_date(task_id):
    task, denied = load_task_for_member(task_id)
    if denied:
        return denied

    due_date, error = Task.parse_due_date(request.form.get("due_date", ""))
    if error:
        return show_board(task.project_id, error=error, status=400)

    Task.set_due_date(task_id, due_date)
    if due_date is None:
        action = "cleared the due date of '" + task.title + "'"
    else:
        action = "set the due date of '" + task.title + "' to " + str(due_date)
    ActivityLog.record(task.project_id, session["user_id"], action)
    return redirect(board_url(task.project_id))


@task_bp.route("/<int:task_id>/move", methods=["POST"])             # FR-13 (drag and drop)
def move_task(task_id):
    
    if "user_id" not in session:
        return jsonify({"error": "Please log in again"}), 401

    task = Task.get_by_id(task_id)
    if task is None:
        return jsonify({"error": "Task not found"}), 404
    if not AccessGuard.is_member(task.project_id):
        return jsonify({"error": "Access denied"}), 403

    data = request.get_json(silent=True) or {}
    new_stage = data.get("stage")
    if new_stage not in Task.STAGES:
        return jsonify({"error": "Unknown stage"}), 400

    old_stage = task.stage
    try:
        Task.move_to(task_id, new_stage)
    except Exception:
        return jsonify({"error": "Could not save the move"}), 500

    if new_stage != old_stage:
        ActivityLog.record(task.project_id, session["user_id"],
                           "moved '" + task.title + "' from " + old_stage + " to " + new_stage)
    task.stage = new_stage
    return jsonify({"ok": True, "stage": new_stage, "overdue": task.is_overdue()})
