
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from src.planner.recovery import (
    RecoveryPlanningError,
    build_recovery_schedule,
    find_pending_tasks,
)
from src.services.profile_service import (
    ProfileServiceError,
    get_student_profile,
)
from src.services.plan_service import (
    PlanServiceError,
    get_plan,
)
from src.services.task_service import (
    TaskServiceError,
    apply_recovery_actions,
    get_tasks,
)


class RecoveryServiceError(RuntimeError):
    """Raised when recovery planning or application fails."""


def _student_today(timezone_name: Any) -> date:
    """Return today's date in the student's own timezone.

    Mirrors the same calculation public.apply_recovery_schedule performs
    from profiles.timezone, so the preview and the database validation
    never disagree about which day the recovery starts. Falls back to UTC
    when the stored timezone cannot be resolved.
    """

    name = timezone_name.strip() if isinstance(timezone_name, str) else ""

    if name:
        try:
            return datetime.now(ZoneInfo(name)).date()
        except (ZoneInfoNotFoundError, ValueError):
            pass

    return datetime.now(timezone.utc).date()


def _task_snapshot(task: dict[str, Any]) -> dict[str, Any]:
    """Capture task state for stale-preview protection."""

    return {
        "id": task.get("id"),
        "status": task.get("status"),
        "due_date": str(task.get("due_date")),
        "estimated_minutes": task.get("estimated_minutes"),
        "priority": task.get("priority"),
        "subject_id": task.get("subject_id"),
    }


def generate_recovery_plan(
    user_id: str,
    available_minutes: int,
    plan_id: str,
    subject_id: str | None = None,
) -> dict[str, Any]:
    """Generate a multi-day recovery preview without modifying tasks."""

    if not user_id:
        raise RecoveryServiceError("User ID is required.")

    if not plan_id:
        raise RecoveryServiceError("Study plan ID is required.")

    if (
        isinstance(available_minutes, bool)
        or not isinstance(available_minutes, int)
        or not 1 <= available_minutes <= 960
    ):
        raise RecoveryServiceError(
            "Available study time must be between 1 and 960 minutes."
        )

    try:
        plan = get_plan(user_id, plan_id)

        if not plan or plan.get("status") != "active":
            raise RecoveryServiceError(
                "Select an active study plan."
            )

        profile = get_student_profile(user_id) or {}
        daily_capacity = profile.get(
            "daily_capacity_minutes",
            120,
        )

        if (
            isinstance(daily_capacity, bool)
            or not isinstance(daily_capacity, int)
            or not 15 <= daily_capacity <= 960
        ):
            raise RecoveryServiceError(
                "Your daily study capacity is invalid. Update your profile."
            )

        today = _student_today(profile.get("timezone"))
        end_date = date.fromisoformat(str(plan["end_date"]))

        if end_date < today:
            raise RecoveryServiceError(
                "This study plan has already ended."
            )

        tasks = get_tasks(
            user_id,
            subject_id=subject_id,
            plan_id=plan_id,
        )

        eligible_tasks = find_pending_tasks(tasks)

        if not eligible_tasks:
            raise RecoveryServiceError(
                "There are no pending or missed tasks to recover."
            )

        schedule = build_recovery_schedule(
            tasks=eligible_tasks,
            available_minutes=available_minutes,
            daily_capacity_minutes=daily_capacity,
            start_date=today,
            end_date=end_date,
        )

        return {
            **schedule,
            "user_id": user_id,
            "plan_id": plan_id,
            "subject_id": subject_id,
            "start_date": today.isoformat(),
            "end_date": end_date.isoformat(),
            "available_minutes": available_minutes,
            "daily_capacity_minutes": daily_capacity,
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "task_snapshots": [
                _task_snapshot(task)
                for task in eligible_tasks
            ],
        }

    except RecoveryServiceError:
        raise
    except (
        RecoveryPlanningError,
        ProfileServiceError,
        PlanServiceError,
        TaskServiceError,
    ) as exc:
        raise RecoveryServiceError(str(exc)) from exc
    except Exception as exc:
        raise RecoveryServiceError(
            "Unable to generate the recovery preview."
        ) from exc


def apply_recovery_plan(
    user_id: str,
    recovery_plan: dict[str, Any],
) -> dict[str, Any]:
    """Validate a recovery preview and safely apply its scheduled tasks."""

    if not isinstance(recovery_plan, dict):
        raise RecoveryServiceError("Invalid recovery preview.")

    if recovery_plan.get("user_id") != user_id:
        raise RecoveryServiceError(
            "This recovery preview belongs to another user."
        )

    plan_id = recovery_plan.get("plan_id")

    if not isinstance(plan_id, str) or not plan_id:
        raise RecoveryServiceError("Invalid study plan.")

    try:
        profile = get_student_profile(user_id) or {}
        today = _student_today(profile.get("timezone"))

        if recovery_plan.get("start_date") != today.isoformat():
            raise RecoveryServiceError(
                "This preview has expired. Generate a new recovery plan."
            )

        plan = get_plan(user_id, plan_id)

        if not plan or plan.get("status") != "active":
            raise RecoveryServiceError(
                "The study plan is no longer active."
            )

        current_end_date = str(plan.get("end_date"))

        if recovery_plan.get("end_date") != current_end_date:
            raise RecoveryServiceError(
                "The study plan dates changed. Generate a new preview."
            )

        end_date = date.fromisoformat(current_end_date)

        if end_date < today:
            raise RecoveryServiceError(
                "The study plan has ended."
            )

        current_tasks = get_tasks(
            user_id,
            subject_id=recovery_plan.get("subject_id"),
            plan_id=plan_id,
        )

        eligible_tasks = find_pending_tasks(current_tasks)

        current_by_id = {
            str(task["id"]): task
            for task in eligible_tasks
        }

        snapshots = recovery_plan.get("task_snapshots")

        if not isinstance(snapshots, list) or not snapshots:
            raise RecoveryServiceError(
                "Recovery preview has no valid task snapshots."
            )

        snapshot_by_id = {}

        for snapshot in snapshots:
            if not isinstance(snapshot, dict):
                raise RecoveryServiceError(
                    "Invalid task snapshot."
                )

            task_id = str(snapshot.get("id"))

            if task_id in snapshot_by_id:
                raise RecoveryServiceError(
                    "Duplicate task snapshots are not allowed."
                )

            snapshot_by_id[task_id] = snapshot

        if set(snapshot_by_id) != set(current_by_id):
            raise RecoveryServiceError(
                "Your tasks changed after this preview. Generate a new preview."
            )

        for task_id, current in current_by_id.items():
            if snapshot_by_id[task_id] != _task_snapshot(current):
                raise RecoveryServiceError(
                    "A task changed after this preview. Generate a new one."
                )

        scheduled_tasks = recovery_plan.get("scheduled_tasks")
        unscheduled_tasks = recovery_plan.get("unscheduled_tasks")
        daily_schedule = recovery_plan.get("daily_schedule")

        if not all(
            isinstance(value, list)
            for value in (
                scheduled_tasks,
                unscheduled_tasks,
                daily_schedule,
            )
        ):
            raise RecoveryServiceError(
                "Recovery schedule data is invalid."
            )

        all_ids = set(current_by_id)
        scheduled_ids = [
            str(task.get("id"))
            for task in scheduled_tasks
            if isinstance(task, dict)
        ]
        unscheduled_ids = [
            str(task.get("id"))
            for task in unscheduled_tasks
            if isinstance(task, dict)
        ]

        if len(scheduled_ids) != len(scheduled_tasks):
            raise RecoveryServiceError("Invalid scheduled task.")

        if len(unscheduled_ids) != len(unscheduled_tasks):
            raise RecoveryServiceError("Invalid unscheduled task.")

        if len(set(scheduled_ids)) != len(scheduled_ids):
            raise RecoveryServiceError(
                "A task appears more than once in the schedule."
            )

        if len(set(unscheduled_ids)) != len(unscheduled_ids):
            raise RecoveryServiceError(
                "A task appears more than once in the unscheduled list."
            )

        if (
            set(scheduled_ids) & set(unscheduled_ids)
            or set(scheduled_ids) | set(unscheduled_ids) != all_ids
        ):
            raise RecoveryServiceError(
                "The recovery schedule does not match the current tasks."
            )

        if not scheduled_ids:
            raise RecoveryServiceError(
                "There are no scheduled tasks to apply."
            )

        start_date = today
        daily_capacity = recovery_plan.get(
            "daily_capacity_minutes"
        )
        first_day_capacity = recovery_plan.get(
            "available_minutes"
        )

        if (
            isinstance(daily_capacity, bool)
            or not isinstance(daily_capacity, int)
            or not 15 <= daily_capacity <= 960
        ):
            raise RecoveryServiceError(
                "Invalid daily study capacity."
            )

        if (
            isinstance(first_day_capacity, bool)
            or not isinstance(first_day_capacity, int)
            or not 1 <= first_day_capacity <= 960
        ):
            raise RecoveryServiceError(
                "Invalid first-day study capacity."
            )

        scheduled_dates = {}
        previous_day = None

        for index, day in enumerate(daily_schedule):
            if not isinstance(day, dict):
                raise RecoveryServiceError(
                    "Invalid daily schedule entry."
                )

            try:
                day_date = date.fromisoformat(
                    str(day.get("date"))
                )
            except (TypeError, ValueError) as exc:
                raise RecoveryServiceError(
                    "Invalid schedule date."
                ) from exc

            if not start_date <= day_date <= end_date:
                raise RecoveryServiceError(
                    "Schedule date is outside the study plan."
                )

            if previous_day is not None:
                if (day_date - previous_day).days != 1:
                    raise RecoveryServiceError(
                        "Recovery schedule dates must be consecutive."
                    )

            if index == 0 and day_date != start_date:
                raise RecoveryServiceError(
                    "Recovery schedule must begin today."
                )

            previous_day = day_date

            day_tasks = day.get("tasks")

            if not isinstance(day_tasks, list):
                raise RecoveryServiceError(
                    "Invalid tasks in daily schedule."
                )

            capacity = (
                first_day_capacity
                if index == 0
                else daily_capacity
            )

            used_minutes = 0

            for item in day_tasks:
                if not isinstance(item, dict):
                    raise RecoveryServiceError(
                        "Invalid scheduled task entry."
                    )

                task_id = str(item.get("id"))

                if task_id not in scheduled_ids:
                    raise RecoveryServiceError(
                        "Schedule contains an unknown task."
                    )

                if task_id in scheduled_dates:
                    raise RecoveryServiceError(
                        "A task is scheduled more than once."
                    )

                current = current_by_id[task_id]

                if item.get("estimated_minutes") != current.get(
                    "estimated_minutes"
                ):
                    raise RecoveryServiceError(
                        "Task duration changed in the preview."
                    )

                try:
                    minutes = int(item["estimated_minutes"])
                except (KeyError, TypeError, ValueError) as exc:
                    raise RecoveryServiceError(
                        "Invalid scheduled task duration."
                    ) from exc

                if minutes <= 0:
                    raise RecoveryServiceError(
                        "Task duration must be positive."
                    )

                used_minutes += minutes
                scheduled_dates[task_id] = day_date.isoformat()

            if used_minutes > capacity:
                raise RecoveryServiceError(
                    "A day's schedule exceeds available study time."
                )

            if day.get("used_minutes") != used_minutes:
                raise RecoveryServiceError(
                    "Daily schedule totals do not match."
                )

        if set(scheduled_dates) != set(scheduled_ids):
            raise RecoveryServiceError(
                "Some scheduled tasks are missing from daily schedule."
            )

        actions = []

        for task_id in scheduled_ids:
            current = current_by_id[task_id]

            actions.append({
                "task_id": task_id,
                "expected_due_date": str(current["due_date"]),
                "expected_status": current["status"],
                "suggested_due_date": scheduled_dates[task_id],
            })

        reason = (
            "missed_tasks"
            if any(
                current_by_id[task_id]["status"] == "missed"
                for task_id in scheduled_ids
            )
            else "manual"
        )

        database_result = apply_recovery_actions(
            plan_id=plan_id,
            actions=actions,
            reason=reason,
            summary=(
                f"Adaptive recovery scheduled "
                f"{len(actions)} tasks."
            ),
        )

        return {
            "success": True,
            "scheduled_count": len(actions),
            "unscheduled_count": len(unscheduled_ids),
            "updated_count": database_result.get(
                "updated_count",
                0,
            ),
            "event_id": database_result.get("event_id"),
        }

    except RecoveryServiceError:
        raise
    except (
        RecoveryPlanningError,
        ProfileServiceError,
        PlanServiceError,
        TaskServiceError,
    ) as exc:
        raise RecoveryServiceError(str(exc)) from exc
    except Exception as exc:
        raise RecoveryServiceError(
            "Unable to apply the recovery plan."
        ) from exc
