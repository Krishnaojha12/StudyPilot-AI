from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from src.core.supabase_client import get_supabase_client


class StudySessionError(RuntimeError):
    """Raised when a study session operation fails."""


def _validate_minutes(minutes: int) -> int:
    if isinstance(minutes, bool) or not isinstance(minutes, int):
        raise StudySessionError(
            "Study duration must be an integer."
        )

    if not 1 <= minutes <= 720:
        raise StudySessionError(
            "Study duration must be between 1 and 720 minutes."
        )

    return minutes


def _validate_focus_rating(
    focus_rating: int | None,
) -> int | None:
    if focus_rating is None:
        return None

    if (
        isinstance(focus_rating, bool)
        or not isinstance(focus_rating, int)
        or not 1 <= focus_rating <= 5
    ):
        raise StudySessionError(
            "Focus rating must be an integer from 1 to 5."
        )

    return focus_rating


def log_study_session(
    user_id: str,
    minutes: int,
    task_id: str | None = None,
    focus_rating: int | None = None,
    note: str | None = None,
    started_at: str | None = None,
) -> dict[str, Any]:
    """Save a completed study session."""

    if not user_id:
        raise StudySessionError("User ID is required.")

    minutes = _validate_minutes(minutes)
    focus_rating = _validate_focus_rating(focus_rating)

    if note is not None:
        note = note.strip() or None

        if note is not None and len(note) > 1000:
            raise StudySessionError(
                "Session note must be 1000 characters or fewer."
            )

    if started_at is None:
        started_at = datetime.now(timezone.utc).isoformat()
    else:
        try:
            parsed_datetime = datetime.fromisoformat(
                started_at.replace("Z", "+00:00")
            )

            if parsed_datetime.tzinfo is None:
                raise ValueError("Timezone information is required.")

            started_at = parsed_datetime.isoformat()

        except (ValueError, AttributeError) as exc:
            raise StudySessionError(
                "Start time must be a valid timezone-aware ISO datetime."
            ) from exc

    payload = {
        "user_id": user_id,
        "task_id": task_id or None,
        "minutes": minutes,
        "focus_rating": focus_rating,
        "note": note,
        "started_at": started_at,
    }

    try:
        client = get_supabase_client()

        response = (
            client.table("study_sessions")
            .insert(payload)
            .execute()
        )

        if not response.data:
            raise StudySessionError(
                "Study session could not be saved."
            )

        return response.data[0]

    except StudySessionError:
        raise
    except Exception as exc:
        raise StudySessionError(
            "Unable to save the study session. "
            "Check that the selected task belongs to you."
        ) from exc


def get_study_sessions(
    user_id: str,
    task_id: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Fetch study session history for a student."""

    if not user_id:
        raise StudySessionError("User ID is required.")

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= 500
    ):
        raise StudySessionError(
            "Limit must be between 1 and 500."
        )

    try:
        client = get_supabase_client()

        query = (
            client.table("study_sessions")
            .select("*")
            .eq("user_id", user_id)
        )

        if task_id:
            query = query.eq("task_id", task_id)

        response = (
            query.order("started_at", desc=True)
            .limit(limit)
            .execute()
        )

        return response.data or []

    except Exception as exc:
        raise StudySessionError(
            "Unable to load study session history."
        ) from exc


def delete_study_session(
    user_id: str,
    session_id: str,
) -> bool:
    """Delete a study session belonging to a student."""

    if not user_id or not session_id:
        raise StudySessionError(
            "User ID and session ID are required."
        )

    try:
        client = get_supabase_client()

        response = (
            client.table("study_sessions")
            .delete()
            .eq("id", session_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            raise StudySessionError(
                "Session was not found or could not be deleted."
            )

        return True

    except StudySessionError:
        raise
    except Exception as exc:
        raise StudySessionError(
            "Unable to delete the study session."
        ) from exc