from __future__ import annotations

from typing import Any

from src.core.supabase_client import (
    SupabaseConnectionError,
    clear_auth_session,
    get_supabase_client,
    save_auth_session,
)


class AuthenticationError(RuntimeError):
    """Raised when a Supabase authentication operation fails."""


def sign_up(
    full_name: str,
    email: str,
    password: str,
) -> dict[str, Any]:
    """Register a new student using Supabase Auth."""

    full_name = (full_name or "").strip()
    email = (email or "").strip().lower()
    password = password or ""

    if not full_name:
        raise AuthenticationError("Please enter your full name.")

    if len(full_name) > 80:
        raise AuthenticationError(
            "Your name must be 80 characters or fewer."
        )

    if not email:
        raise AuthenticationError("Please enter your email address.")

    if not password:
        raise AuthenticationError("Please enter a password.")

    if len(password) < 8:
        raise AuthenticationError(
            "Password must contain at least 8 characters."
        )

    try:
        client = get_supabase_client()

        response = client.auth.sign_up({
            "email": email,
            "password": password,
            "options": {
                "data": {
                    "display_name": full_name,
                }
            },
        })

        user = response.user
        session = response.session

        if session is not None:
            save_auth_session(session)

        confirmation_required = (
            user is not None and session is None
        )

        return {
            "success": user is not None,
            "user": user,
            "session": session,
            "confirmation_required": confirmation_required,
            "message": (
                "Account created. Please check your email for confirmation."
                if confirmation_required
                else "Account created successfully."
            ),
        }

    except SupabaseConnectionError as exc:
        raise AuthenticationError(str(exc)) from exc
    except Exception as exc:

        raise AuthenticationError(
            f"Signup diagnostic: {type(exc).__name__}: {exc}"
        ) from exc


def sign_in(email: str, password: str) -> dict[str, Any]:
    """Sign in an existing student and save their session."""

    email = (email or "").strip().lower()
    password = password or ""

    if not email or not password:
        raise AuthenticationError(
            "Email and password are required."
        )

    try:
        client = get_supabase_client()

        response = client.auth.sign_in_with_password({
            "email": email,
            "password": password,
        })

        if response.user is None or response.session is None:
            raise AuthenticationError(
                "Login did not return a valid user session."
            )

        save_auth_session(response.session)

        return {
            "success": True,
            "user": response.user,
            "session": response.session,
            "message": "Login successful.",
        }

    except AuthenticationError:
        raise
    except SupabaseConnectionError as exc:
        raise AuthenticationError(str(exc)) from exc
    except Exception as exc:
        raise AuthenticationError(
            f"Login diagnostic:{type(exc).__name__}:{exc}"
        ) from exc


def sign_out() -> bool:
    """Sign out the current student and clear local session tokens."""

    try:
        client = get_supabase_client()
        client.auth.sign_out()
        return True

    except SupabaseConnectionError as exc:
        raise AuthenticationError(str(exc)) from exc
    except Exception as exc:
        raise AuthenticationError(
            "Unable to log out. Please try again."
        ) from exc
    finally:
        clear_auth_session()


def get_current_user() -> Any | None:
    """Return the authenticated user for the current Streamlit session."""

    try:
        client = get_supabase_client()
        response = client.auth.get_user()
        return response.user

    except SupabaseConnectionError as exc:
        raise AuthenticationError(str(exc)) from exc
    except Exception as exc:
        raise AuthenticationError(
            "Unable to verify the current login session. Please sign in again."
        ) from exc