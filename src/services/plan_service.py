from __future__ import annotations

from datetime import date
from typing import Any

from src.core.supabase_client import get_supabase_client


class PlanServiceError(RuntimeError):
    """Raised when a study plan operation fails."""


ALLOWED_STATUSES = {"draft", "active", "archived"}


def _validate_name(name: str) -> str:
    name = (name or "").strip()

    if not name:
        raise PlanServiceError("Study plan name is required.")

    if len(name) > 120:
        raise PlanServiceError(
            "Study plan name must be 120 characters or fewer."
        )

    return name


def _validate_date(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PlanServiceError(f"{field_name} is required.")

    value = value.strip()

    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise PlanServiceError(
            f"{field_name} must use YYYY-MM-DD format."
        ) from exc

    return value


def _validate_status(status: str) -> str:
    status = (status or "").strip().lower()

    if status not in ALLOWED_STATUSES:
        raise PlanServiceError("Invalid study plan status.")

    return status


def create_plan(
    user_id: str,
    name: str,
    end_date: str,
    start_date: str | None = None,
    status: str = "draft",
) -> dict[str, Any]:
    """Create a study plan for the authenticated user."""

    if not user_id:
        raise PlanServiceError("User ID is required.")

    name = _validate_name(name)
    end_date = _validate_date(end_date, "End date")
    start_date = (
        _validate_date(start_date, "Start date")
        if start_date
        else date.today().isoformat()
    )
    status = _validate_status(status)

    if date.fromisoformat(end_date) < date.fromisoformat(start_date):
        raise PlanServiceError(
            "End date cannot be earlier than start date."
        )

    payload = {
        "user_id": user_id,
        "name": name,
        "start_date": start_date,
        "end_date": end_date,
        "status": status,
    }

    try:
        response = (
            get_supabase_client()
            .table("study_plans")
            .insert(payload)
            .execute()
        )

        if not response.data:
            raise PlanServiceError("Study plan could not be created.")

        return response.data[0]

    except PlanServiceError:
        raise
    except Exception as exc:
        raise PlanServiceError(
            "Unable to create study plan. Check whether another active "
            "plan already exists."
        ) from exc


def get_plans(
    user_id: str,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch study plans belonging to the user."""

    if not user_id:
        raise PlanServiceError("User ID is required.")

    if status is not None:
        status = _validate_status(status)

    try:
        query = (
            get_supabase_client()
            .table("study_plans")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
        )

        if status:
            query = query.eq("status", status)

        response = query.execute()
        return response.data or []

    except Exception as exc:
        raise PlanServiceError(
            "Unable to fetch study plans."
        ) from exc


def get_plan(
    user_id: str,
    plan_id: str,
) -> dict[str, Any] | None:
    """Fetch one study plan belonging to the user."""

    if not user_id or not plan_id:
        raise PlanServiceError("User ID and plan ID are required.")

    try:
        response = (
            get_supabase_client()
            .table("study_plans")
            .select("*")
            .eq("id", plan_id)
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )

        return response.data

    except Exception as exc:
        raise PlanServiceError(
            "Unable to fetch the study plan."
        ) from exc


def update_plan(
    user_id: str,
    plan_id: str,
    updates: dict[str, Any],
) -> dict[str, Any]:
    """Update an existing study plan."""

    if not user_id or not plan_id:
        raise PlanServiceError("User ID and plan ID are required.")

    if not isinstance(updates, dict) or not updates:
        raise PlanServiceError("Provide at least one field to update.")

    allowed_fields = {"name", "start_date", "end_date", "status"}
    invalid_fields = set(updates) - allowed_fields

    if invalid_fields:
        raise PlanServiceError(
            f"Unsupported fields: {', '.join(sorted(invalid_fields))}"
        )

    payload = dict(updates)

    if "name" in payload:
        payload["name"] = _validate_name(payload["name"])

    if "start_date" in payload:
        payload["start_date"] = _validate_date(
            payload["start_date"], "Start date"
        )

    if "end_date" in payload:
        payload["end_date"] = _validate_date(
            payload["end_date"], "End date"
        )

    if "status" in payload:
        payload["status"] = _validate_status(payload["status"])

    try:
        current = get_plan(user_id, plan_id)

        if not current:
            raise PlanServiceError("Study plan not found.")

        final_start = payload.get("start_date", current["start_date"])
        final_end = payload.get("end_date", current["end_date"])

        if date.fromisoformat(final_end) < date.fromisoformat(final_start):
            raise PlanServiceError(
                "End date cannot be earlier than start date."
            )

        response = (
            get_supabase_client()
            .table("study_plans")
            .update(payload)
            .eq("id", plan_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            raise PlanServiceError("Study plan update failed.")

        return response.data[0]

    except PlanServiceError:
        raise
    except Exception as exc:
        raise PlanServiceError(
            "Unable to update study plan. Check the active-plan restriction."
        ) from exc


def activate_plan(
    user_id: str,
    plan_id: str,
) -> dict[str, Any]:
    """Activate a plan, subject to the one-active-plan database rule."""

    return update_plan(
        user_id,
        plan_id,
        {"status": "active"},
    )


def archive_plan(
    user_id: str,
    plan_id: str,
) -> dict[str, Any]:
    """Archive a study plan."""

    return update_plan(
        user_id,
        plan_id,
        {"status": "archived"},
    )


def delete_plan(
    user_id: str,
    plan_id: str,
) -> bool:
    """Delete a study plan belonging to the user."""

    if not user_id or not plan_id:
        raise PlanServiceError("User ID and plan ID are required.")

    try:
        response = (
            get_supabase_client()
            .table("study_plans")
            .delete()
            .eq("id", plan_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            raise PlanServiceError(
                "Study plan not found or could not be deleted."
            )

        return True

    except PlanServiceError:
        raise
    except Exception as exc:
        raise PlanServiceError(
            "Unable to delete study plan."
        ) from exc