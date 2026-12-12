from __future__ import annotations

from typing import Any

from src.core.supabase_client import get_supabase_client


class ProfileServiceError(RuntimeError):
    """Raised when a student profile operation fails."""


def get_student_profile(user_id: str) -> dict[str, Any] | None:
    """Fetch the authenticated student's profile."""

    if not user_id:
        raise ProfileServiceError("User ID is required.")

    try:
        client = get_supabase_client()

        response = (
            client.table("profiles")
            .select("*")
            .eq("id", user_id)
            .maybe_single()
            .execute()
        )

        return response.data

    except Exception as exc:
        raise ProfileServiceError(
            "Unable to load your student profile."
        ) from exc


def update_student_profile(
    user_id: str,
    display_name: str,
    timezone: str | None = None,
    daily_capacity_minutes: int | None = None,
) -> dict[str, Any]:
    """Update the student's profile using actual schema columns."""

    if not user_id:
        raise ProfileServiceError("User ID is required.")

    display_name = display_name.strip()

    if not 1 <= len(display_name) <= 80:
        raise ProfileServiceError(
            "Display name must contain 1 to 80 characters."
        )

    payload: dict[str, Any] = {
        "display_name": display_name,
    }

    if timezone is not None:
        timezone = timezone.strip()

        if not 1 <= len(timezone) <= 64:
            raise ProfileServiceError("Invalid timezone.")

        payload["timezone"] = timezone

    if daily_capacity_minutes is not None:
        if not 15 <= daily_capacity_minutes <= 960:
            raise ProfileServiceError(
                "Daily study capacity must be between 15 and 960 minutes."
            )

        payload["daily_capacity_minutes"] = daily_capacity_minutes

    try:
        client = get_supabase_client()

        response = (
            client.table("profiles")
            .update(payload)
            .eq("id", user_id)
            .execute()
        )

        if not response.data:
            raise ProfileServiceError(
                "Profile was not found or could not be updated."
            )

        return response.data[0]

    except ProfileServiceError:
        raise
    except Exception as exc:
        raise ProfileServiceError(
            "Unable to update your student profile."
        ) from exc