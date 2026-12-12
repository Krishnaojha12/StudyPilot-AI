from __future__ import annotations

from typing import Any

import streamlit as st
from supabase import Client, create_client

from src.core.config import ConfigError, get_settings


class SupabaseConnectionError(RuntimeError):
    """Raised when the Supabase client cannot be initialized."""


ACCESS_TOKEN_KEY = "_supabase_access_token"
REFRESH_TOKEN_KEY = "_supabase_refresh_token"


def save_auth_session(session: Any) -> None:
    """Store authentication tokens in the current Streamlit user session."""
    if not session:
        raise SupabaseConnectionError(
            "Authentication did not return a valid session."
        )

    access_token = getattr(session, "access_token", None)
    refresh_token = getattr(session, "refresh_token", None)

    if not access_token or not refresh_token:
        raise SupabaseConnectionError(
            "Authentication session is missing required tokens."
        )

    st.session_state[ACCESS_TOKEN_KEY] = access_token
    st.session_state[REFRESH_TOKEN_KEY] = refresh_token


def clear_auth_session() -> None:
    """Remove authentication tokens from the current user session."""
    st.session_state.pop(ACCESS_TOKEN_KEY, None)
    st.session_state.pop(REFRESH_TOKEN_KEY, None)


def get_supabase_client() -> Client:
    """
    Create a separate Supabase client for the current Streamlit session.

    Uses only the validated project URL and publishable key.
    Restores the current user's session when available.
    """
    settings = get_settings()

    try:
        supabase_url, supabase_key = settings.require_supabase()
    except ConfigError as exc:
        raise SupabaseConnectionError(str(exc)) from exc

    try:
        client = create_client(supabase_url, supabase_key)

        access_token = st.session_state.get(ACCESS_TOKEN_KEY)
        refresh_token = st.session_state.get(REFRESH_TOKEN_KEY)

        if access_token and refresh_token:
            response = client.auth.set_session(
                access_token,
                refresh_token,
            )

            refreshed_session = getattr(response, "session", None)

            if refreshed_session:
                save_auth_session(refreshed_session)

        return client

    except SupabaseConnectionError:
        raise
    except Exception as exc:
        raise SupabaseConnectionError(
            "Unable to initialize the Supabase client or restore "
            "the current user session. Check configuration and login status."
        ) from exc


def check_supabase_connection() -> dict[str, Any]:
    """
    Check whether the Supabase client can be initialized.

    This does not verify database access, RLS policies,
    or successful authentication.
    """
    try:
        client = get_supabase_client()

        return {
            "connected": True,
            "message": "Supabase client initialized successfully.",
            "client": client,
        }

    except SupabaseConnectionError as exc:
        return {
            "connected": False,
            "message": str(exc),
            "client": None,
        }