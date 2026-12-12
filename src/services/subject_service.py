from __future__ import annotations

from typing import Any

from src.core.supabase_client import get_supabase_client


class SubjectServiceError(RuntimeError):
    """Raised when a subject operation fails."""


def _validate_subject_name(name: str) -> str:
    name = (name or "").strip()

    if not name:
        raise SubjectServiceError("Subject name is required.")

    if len(name) > 80:
        raise SubjectServiceError(
            "Subject name must be 80 characters or fewer."
        )

    return name


def _validate_difficulty(difficulty: int) -> int:
    if isinstance(difficulty, bool) or not isinstance(difficulty, int):
        raise SubjectServiceError(
            "Difficulty must be an integer from 1 to 5."
        )

    if not 1 <= difficulty <= 5:
        raise SubjectServiceError(
            "Difficulty must be between 1 and 5."
        )

    return difficulty


def _validate_color(color: str) -> str:
    import re

    color = (color or "").strip()

    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise SubjectServiceError(
            "Color must be a valid hexadecimal color, such as #6366f1."
        )

    return color


def create_subject(
    user_id: str,
    name: str,
    difficulty: int = 3,
    exam_date: str | None = None,
    color: str = "#6366f1",
) -> dict[str, Any]:
    """Create a new subject for the authenticated student."""

    if not user_id:
        raise SubjectServiceError("User ID is required.")

    payload = {
        "user_id": user_id,
        "name": _validate_subject_name(name),
        "difficulty": _validate_difficulty(difficulty),
        "exam_date": exam_date,
        "color": _validate_color(color),
        "is_archived": False,
    }

    try:
        client = get_supabase_client()

        response = (
            client.table("subjects")
            .insert(payload)
            .execute()
        )

        if not response.data:
            raise SubjectServiceError(
                "Subject could not be created."
            )

        return response.data[0]

    except SubjectServiceError:
        raise
    except Exception as exc:
        raise SubjectServiceError(
            "Unable to create the subject. Check the details and try again."
        ) from exc


def get_subjects(
    user_id: str,
    include_archived: bool = False,
) -> list[dict[str, Any]]:
    """Fetch subjects belonging to a student."""

    if not user_id:
        raise SubjectServiceError("User ID is required.")

    try:
        client = get_supabase_client()

        query = (
            client.table("subjects")
            .select("*")
            .eq("user_id", user_id)
        )

        if not include_archived:
            query = query.eq("is_archived", False)

        response = query.order(
            "created_at",
            desc=True,
        ).execute()

        return response.data or []

    except Exception as exc:
        raise SubjectServiceError(
            "Unable to load your subjects."
        ) from exc


def update_subject(
    user_id: str,
    subject_id: str,
    updates: dict[str, Any],
) -> dict[str, Any]:
    """Update allowed fields of an existing subject."""

    if not user_id or not subject_id:
        raise SubjectServiceError(
            "User ID and subject ID are required."
        )

    if not isinstance(updates, dict):
        raise SubjectServiceError(
            "Subject updates must be provided as a dictionary."
        )

    allowed_fields = {
        "name",
        "difficulty",
        "exam_date",
        "color",
        "is_archived",
    }

    invalid_fields = set(updates) - allowed_fields

    if invalid_fields:
        raise SubjectServiceError(
            "Unsupported subject fields: "
            + ", ".join(sorted(invalid_fields))
        )

    payload = dict(updates)

    if not payload:
        raise SubjectServiceError(
            "No subject changes were provided."
        )

    if "name" in payload:
        payload["name"] = _validate_subject_name(
            payload["name"]
        )

    if "difficulty" in payload:
        payload["difficulty"] = _validate_difficulty(
            payload["difficulty"]
        )

    if "color" in payload:
        payload["color"] = _validate_color(
            payload["color"]
        )

    if "is_archived" in payload:
        if not isinstance(payload["is_archived"], bool):
            raise SubjectServiceError(
                "is_archived must be True or False."
            )

    try:
        client = get_supabase_client()

        response = (
            client.table("subjects")
            .update(payload)
            .eq("id", subject_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            raise SubjectServiceError(
                "Subject was not found or could not be updated."
            )

        return response.data[0]

    except SubjectServiceError:
        raise
    except Exception as exc:
        raise SubjectServiceError(
            "Unable to update the subject."
        ) from exc


def archive_subject(
    user_id: str,
    subject_id: str,
) -> dict[str, Any]:
    """Archive a subject without deleting its history."""

    return update_subject(
        user_id,
        subject_id,
        {"is_archived": True},
    )


def delete_subject(
    user_id: str,
    subject_id: str,
) -> bool:
    """Permanently delete a subject belonging to a student."""

    if not user_id or not subject_id:
        raise SubjectServiceError(
            "User ID and subject ID are required."
        )

    try:
        client = get_supabase_client()

        response = (
            client.table("subjects")
            .delete()
            .eq("id", subject_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            raise SubjectServiceError(
                "Subject was not found or could not be deleted."
            )

        return True

    except SubjectServiceError:
        raise
    except Exception as exc:
        raise SubjectServiceError(
            "Unable to delete the subject."
        ) from exc