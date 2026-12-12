
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any


class RecoveryPlanningError(ValueError):
    """Raised when recovery planning input is invalid."""


ELIGIBLE_STATUSES = {
    "pending",
    "missed",
    "in_progress",
}


def _validate_positive_integer(
    value: Any,
    field_name: str,
    maximum: int | None = None,
) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise RecoveryPlanningError(
            f"{field_name} must be an integer."
        )

    if value <= 0:
        raise RecoveryPlanningError(
            f"{field_name} must be positive."
        )

    if maximum is not None and value > maximum:
        raise RecoveryPlanningError(
            f"{field_name} cannot exceed {maximum}."
        )

    return value


def _validate_date(value: Any, field_name: str) -> date:
    # Accept Python date objects, but not datetime objects.
    if isinstance(value, date) and not isinstance(value, datetime):
        return value

    # Accept dates in YYYY-MM-DD string format.
    if not isinstance(value, str) or not value.strip():
        raise RecoveryPlanningError(
            f"{field_name} must use YYYY-MM-DD format."
        )

    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise RecoveryPlanningError(
            f"{field_name} must use YYYY-MM-DD format."
        ) from exc


def find_pending_tasks(
    tasks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return tasks eligible for recovery."""

    if not isinstance(tasks, list):
        raise RecoveryPlanningError("Tasks must be a list.")

    eligible = []

    for task in tasks:
        if not isinstance(task, dict):
            raise RecoveryPlanningError(
                "Every task must be a dictionary."
            )

        status = task.get("status", "")

        if not isinstance(status, str):
            raise RecoveryPlanningError("Invalid task status.")

        if status.lower() in ELIGIBLE_STATUSES:
            eligible.append(task.copy())

    return eligible


def sort_tasks_by_priority(
    tasks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Sort by priority, then earliest due date."""

    validated = []

    for task in tasks:
        priority = task.get("priority", 3)

        if (
            isinstance(priority, bool)
            or not isinstance(priority, int)
            or not 1 <= priority <= 5
        ):
            raise RecoveryPlanningError(
                "Task priority must be an integer from 1 to 5."
            )

        due_date = _validate_date(
            task.get("due_date"),
            "Task due date",
        )

        validated_task = task.copy()
        validated_task["_sort_due_date"] = due_date
        validated.append(validated_task)

    validated.sort(
        key=lambda task: (
            -task.get("priority", 3),
            task["_sort_due_date"],
        )
    )

    for task in validated:
        task.pop("_sort_due_date", None)

    return validated


def build_recovery_schedule(
    tasks: list[dict[str, Any]],
    available_minutes: int,
    daily_capacity_minutes: int,
    start_date: str,
    end_date: str,
) -> dict[str, Any]:
    """
    Build a multi-day recovery preview.

    No database records are modified by this function.
    """

    available_minutes = _validate_positive_integer(
        available_minutes,
        "Available minutes",
        960,
    )

    daily_capacity_minutes = _validate_positive_integer(
        daily_capacity_minutes,
        "Daily capacity",
        960,
    )

    recovery_start = _validate_date(
        start_date,
        "Recovery start date",
    )

    recovery_end = _validate_date(
        end_date,
        "Plan end date",
    )

    if recovery_end < recovery_start:
        raise RecoveryPlanningError(
            "Plan end date cannot be before recovery start date."
        )

    pending_tasks = find_pending_tasks(tasks)
    sorted_tasks = sort_tasks_by_priority(pending_tasks)

    scheduled_tasks = []
    unscheduled_tasks = []
    daily_schedule = []

    current_day = recovery_start

    while current_day <= recovery_end:
        capacity = (
            available_minutes
            if current_day == recovery_start
            else daily_capacity_minutes
        )

        remaining_minutes = capacity
        day_tasks = []

        for task in sorted_tasks:
            if task.get("_recovery_scheduled"):
                continue

            duration = task.get("estimated_minutes", 45)

            duration = _validate_positive_integer(
                duration,
                "Task duration",
                600,
            )

            if duration <= remaining_minutes:
                scheduled_task = task.copy()
                scheduled_task.pop("_recovery_scheduled", None)

                scheduled_task["suggested_due_date"] = (
                    current_day.isoformat()
                )
                scheduled_task["schedule_status"] = (
                    "recommended"
                )

                day_tasks.append(scheduled_task)
                scheduled_tasks.append(scheduled_task)

                remaining_minutes -= duration
                task["_recovery_scheduled"] = True

        daily_schedule.append({
            "date": current_day.isoformat(),
            "capacity_minutes": capacity,
            "used_minutes": capacity - remaining_minutes,
            "unused_minutes": remaining_minutes,
            "tasks": day_tasks,
        })

        # Every eligible task has a day now, so the remaining days would only
        # add empty entries to the preview and to the per-day validation.
        if len(scheduled_tasks) == len(sorted_tasks):
            break

        current_day += timedelta(days=1)

    for task in sorted_tasks:
        if not task.get("_recovery_scheduled"):
            unscheduled_task = task.copy()
            unscheduled_task.pop("_recovery_scheduled", None)
            unscheduled_task["schedule_status"] = "unscheduled"
            unscheduled_tasks.append(unscheduled_task)

    return {
        "start_date": recovery_start.isoformat(),
        "end_date": recovery_end.isoformat(),
        "available_minutes": available_minutes,
        "daily_capacity_minutes": daily_capacity_minutes,
        "scheduled_tasks": scheduled_tasks,
        "unscheduled_tasks": unscheduled_tasks,
        "daily_schedule": daily_schedule,
        "used_minutes": sum(
            day["used_minutes"] for day in daily_schedule
        ),
        "total_pending": len(pending_tasks),
        "total_scheduled": len(scheduled_tasks),
        "total_unscheduled": len(unscheduled_tasks),
    }
