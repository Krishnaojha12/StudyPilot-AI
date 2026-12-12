from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from src.core.supabase_client import get_supabase_client


class TaskServiceError(RuntimeError):
    """Raised when a study task operation fails."""


ALLOWED_STATUSES = {
    "pending",
    "in_progress",
    "completed",
    "missed",
    "skipped",
}

MIN_PRIORITY = 1
MAX_PRIORITY = 5


def _validate_text(
    value: str,
    field_name: str,
    max_length: int,
) -> str:
    value = (value or "").strip()

    if not value:
        raise TaskServiceError(f"{field_name} is required.")

    if len(value) > max_length:
        raise TaskServiceError(
            f"{field_name} must be {max_length} characters or fewer."
        )

    return value


def _validate_date(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TaskServiceError(f"{field_name} is required.")

    value = value.strip()

    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise TaskServiceError(
            f"{field_name} must use YYYY-MM-DD format."
        ) from exc

    return value


def _validate_priority(priority: int) -> int:
    if isinstance(priority, bool) or not isinstance(priority, int):
        raise TaskServiceError(
            "Priority must be an integer from 1 to 5."
        )

    if not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        raise TaskServiceError(
            "Priority must be between 1 and 5."
        )

    return priority


def _validate_estimated_minutes(minutes: int) -> int:
    if isinstance(minutes, bool) or not isinstance(minutes, int):
        raise TaskServiceError(
            "Estimated minutes must be an integer."
        )

    if not 5 <= minutes <= 600:
        raise TaskServiceError(
            "Estimated minutes must be between 5 and 600."
        )

    return minutes


def _validate_status(status: str) -> str:
    status = (status or "").strip().lower()

    if status not in ALLOWED_STATUSES:
        raise TaskServiceError("Invalid task status.")

    return status


def create_task(
    user_id: str,
    plan_id: str,
    title: str,
    due_date: str,
    subject_id: str | None = None,
    notes: str = "",
    priority: int = 3,
    estimated_minutes: int = 45,
) -> dict[str, Any]:
    """Create a study task inside a student's study plan."""

    if not user_id or not plan_id:
        raise TaskServiceError(
            "User ID and plan ID are required."
        )

    title = _validate_text(title, "Task title", 160)

    if notes is None:
        notes = ""

    notes = notes.strip()

    if len(notes) > 2000:
        raise TaskServiceError(
            "Task notes must be 2000 characters or fewer."
        )

    payload = {
        "user_id": user_id,
        "plan_id": plan_id,
        "subject_id": subject_id or None,
        "title": title,
        "notes": notes or None,
        "priority": _validate_priority(priority),
        "estimated_minutes": _validate_estimated_minutes(
            estimated_minutes
        ),
        "due_date": _validate_date(due_date, "Due date"),
        "status": "pending",
        "completed_at": None,
    }

    try:
        client = get_supabase_client()

        response = (
            client.table("study_tasks")
            .insert(payload)
            .execute()
        )

        if not response.data:
            raise TaskServiceError(
                "Task could not be created."
            )

        return response.data[0]

    except TaskServiceError:
        raise
    except Exception as exc:
        raise TaskServiceError(
            "Unable to create the study task. "
            "Check that the selected plan and subject belong to you."
        ) from exc


def get_tasks(
    user_id: str,
    subject_id: str | None = None,
    status: str | None = None,
    plan_id: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch tasks belonging to a student."""

    if not user_id:
        raise TaskServiceError("User ID is required.")

    if status is not None:
        status = _validate_status(status)

    try:
        client = get_supabase_client()

        query = (
            client.table("study_tasks")
            .select("*")
            .eq("user_id", user_id)
        )

        if subject_id:
            query = query.eq("subject_id", subject_id)

        if plan_id:
            query = query.eq("plan_id", plan_id)

        if status:
            query = query.eq("status", status)

        response = (
            query.order("due_date", desc=False)
            .order("created_at", desc=True)
            .execute()
        )

        return response.data or []

    except Exception as exc:
        raise TaskServiceError(
            "Unable to load study tasks."
        ) from exc


def update_task(
    user_id: str,
    task_id: str,
    updates: dict[str, Any],
) -> dict[str, Any]:
    """Update allowed fields of an existing study task."""

    if not user_id or not task_id:
        raise TaskServiceError(
            "User ID and task ID are required."
        )

    if not isinstance(updates, dict):
        raise TaskServiceError(
            "Task updates must be provided as a dictionary."
        )

    allowed_fields = {
        "title",
        "notes",
        "priority",
        "estimated_minutes",
        "due_date",
        "status",
        "subject_id",
    }

    invalid_fields = set(updates) - allowed_fields

    if invalid_fields:
        raise TaskServiceError(
            "Unsupported task fields: "
            + ", ".join(sorted(invalid_fields))
        )

    payload = dict(updates)

    if not payload:
        raise TaskServiceError(
            "No task changes were provided."
        )

    if "title" in payload:
        payload["title"] = _validate_text(
            payload["title"],
            "Task title",
            160,
        )

    if "notes" in payload:
        notes = payload["notes"]

        if notes is not None:
            notes = str(notes).strip()

            if len(notes) > 2000:
                raise TaskServiceError(
                    "Task notes must be 2000 characters or fewer."
                )

        payload["notes"] = notes or None

    if "priority" in payload:
        payload["priority"] = _validate_priority(
            payload["priority"]
        )

    if "estimated_minutes" in payload:
        payload["estimated_minutes"] = (
            _validate_estimated_minutes(
                payload["estimated_minutes"]
            )
        )

    if "due_date" in payload:
        payload["due_date"] = _validate_date(
            payload["due_date"],
            "Due date",
        )

    if "subject_id" in payload:
        payload["subject_id"] = payload["subject_id"] or None

    if "status" in payload:
        payload["status"] = _validate_status(
            payload["status"]
        )

        if payload["status"] == "completed":
            payload["completed_at"] = (
                datetime.now(timezone.utc).isoformat()
            )
        else:
            payload["completed_at"] = None

    try:
        client = get_supabase_client()

        response = (
            client.table("study_tasks")
            .update(payload)
            .eq("id", task_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            raise TaskServiceError(
                "Task was not found or could not be updated."
            )

        return response.data[0]

    except TaskServiceError:
        raise
    except Exception as exc:
        raise TaskServiceError(
            "Unable to update the study task."
        ) from exc


def complete_task(
    user_id: str,
    task_id: str,
) -> dict[str, Any]:
    """Mark a study task as completed."""

    return update_task(
        user_id=user_id,
        task_id=task_id,
        updates={"status": "completed"},
    )


def delete_task(
    user_id: str,
    task_id: str,
) -> bool:
    """Delete a task belonging to a student."""

    if not user_id or not task_id:
        raise TaskServiceError(
            "User ID and task ID are required."
        )

    try:
        client = get_supabase_client()

        response = (
            client.table("study_tasks")
            .delete()
            .eq("id", task_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            raise TaskServiceError(
                "Task was not found or could not be deleted."
            )

        return True

    except TaskServiceError:
        raise
    except Exception as exc:
        raise TaskServiceError(
            "Unable to delete the study task."
        ) from exc




def apply_recovery_actions(
    plan_id: str,
    actions: list[dict[str, Any]],
    reason: str = "manual",
    summary: str | None = None,
) -> dict[str, Any]:
    """Apply a validated recovery schedule through Supabase RPC."""

    if not isinstance(plan_id, str) or not plan_id.strip():
        raise TaskServiceError("Study plan ID is required.")

    if not isinstance(actions, list) or not actions:
        raise TaskServiceError(
            "At least one recovery action is required."
        )

    if reason not in {
        "missed_tasks",
        "low_adherence",
        "exam_pressure",
        "manual",
    }:
        raise TaskServiceError("Invalid recovery reason.")

    if summary is not None:
        if not isinstance(summary, str) or len(summary) > 1000:
            raise TaskServiceError(
                "Recovery summary must be 1000 characters or fewer."
            )

    validated_actions = []
    seen_ids = set()

    for action in actions:
        if not isinstance(action, dict):
            raise TaskServiceError(
                "Every recovery action must be a dictionary."
            )

        task_id = action.get("task_id")
        expected_due_date = action.get("expected_due_date")
        expected_status = action.get("expected_status")
        suggested_due_date = action.get("suggested_due_date")

        if not isinstance(task_id, str) or not task_id.strip():
            raise TaskServiceError(
                "Every recovery action requires a task ID."
            )

        task_id = task_id.strip()

        if task_id in seen_ids:
            raise TaskServiceError(
                "Duplicate task IDs are not allowed."
            )

        seen_ids.add(task_id)

        if expected_status not in {
            "pending",
            "missed",
            "in_progress",
        }:
            raise TaskServiceError(
                "Invalid expected task status."
            )

        validated_actions.append({
            "task_id": task_id,
            "expected_due_date": _validate_date(
                expected_due_date,
                "Expected due date",
            ),
            "expected_status": expected_status,
            "suggested_due_date": _validate_date(
                suggested_due_date,
                "Suggested due date",
            ),
        })

    try:
        client = get_supabase_client()

        response = client.rpc(
            "apply_recovery_schedule",
            {
                "p_plan_id": plan_id,
                "p_actions": validated_actions,
                "p_reason": reason,
                "p_summary": summary,
            },
        ).execute()

        result = response.data

        if not isinstance(result, dict) or not result.get("success"):
            raise TaskServiceError(
                "Recovery schedule could not be applied."
            )

        return result

    except TaskServiceError:
        raise
    except Exception as exc:
        raise TaskServiceError(
            "Unable to apply the recovery schedule."
        ) from exc
