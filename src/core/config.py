from __future__ import annotations

import base64
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping
from urllib.parse import urlsplit

from dotenv import load_dotenv

# ---------------------------------------------------------------------
# Paths and one-time .env loading
# ---------------------------------------------------------------------
# src/core/config.py -> parents[2] is the repository root.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"

# Does not override variables that are already set in the real environment.
load_dotenv(ENV_FILE)

# Anything containing one of these markers counts as "not filled in yet".
PLACEHOLDER_MARKERS = (
    "<",
    ">",
    "your-",
    "your_",
    "changeme",
    "placeholder",
    "example.com",
    ".example",
    "xxxx",
)

TRUTHY = {"1", "true", "yes", "on"}
FALSY = {"", "0", "false", "no", "off"}
LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}

# Every variable the application understands. Anything else is ignored, so a
# stray variable in the environment cannot change behaviour.
#
# This tuple doubles as the allow-list for typo detection: see
# ``_unknown_variables`` below, which reports names that carry one of our
# prefixes but are not listed here (``SUPABASE_ANONKEY`` and friends).
KNOWN_VARIABLES = (
    "APP_ENV",
    "LOG_LEVEL",
    "SUPABASE_URL",
    "SUPABASE_ANON_KEY",
    "ADAPTION_ENABLED",
    "ADAPTION_BASE_URL",
    "ADAPTION_MODEL",
    "ADAPTION_API_KEY",
)

# Prefixes reserved for this application. Only used to spot likely typos; it
# never changes which variables are read.
VARIABLE_PREFIXES = ("APP_", "SUPABASE_", "ADAPTION_")

# Supabase key prefixes that bypass Row Level Security. ``sb_secret_`` is the
# current secret-key format, ``sbp_`` is a personal access token.
PRIVILEGED_KEY_PREFIXES = ("sb_secret_", "sbp_")

# A Supabase project URL looks like https://<project-ref>.supabase.co
# (``.supabase.in`` is the legacy regional domain).
SUPABASE_HOST_PATTERN = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+supabase\.(?:co|in)$"
)


class ConfigError(RuntimeError):
    """Configuration is missing, malformed, or unsafe."""


# ---------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------
def _read_streamlit_secrets() -> Mapping[str, object]:
    """Return ``st.secrets`` as a plain dict, or ``{}`` when unavailable.

    Imported lazily so this module also works in plain scripts and tests,
    where there is no Streamlit runtime and therefore no secrets context.
    """
    try:
        import streamlit as st
    except ModuleNotFoundError:
        return {}
    try:
        return dict(st.secrets)
    except Exception as exc:
        if _is_missing_secrets_error(exc):
            return {}
        # Malformed TOML. Failing loudly here is deliberate: silently
        # returning {} would report every setting as "not configured" and
        # send the reader hunting for a missing key instead of a broken file.
        cause = exc.__cause__
        detail = (
            str(cause).strip()
            if cause is not None
            else "the file could not be parsed as TOML"
        )
        raise ConfigError(
            f"Malformed .streamlit/secrets.toml: {detail}. Quote every value "
            "and check for a missing '=' on the reported line, then restart "
            "the app. The expected variables are listed in .env.example."
        ) from exc


def _raw(name: str, secrets: Mapping[str, object]) -> str:
    """First non-empty value for ``name``, from st.secrets then environment."""
    for candidate in (secrets.get(name), os.environ.get(name)):
        if candidate is not None:
            text = str(candidate).strip()
            if text:
                return text
    return ""


def _is_placeholder(raw: str) -> bool:
    """True when a value is empty or still looks like a template value."""
    if not raw:
        return True
    lowered = raw.lower()
    return any(marker in lowered for marker in PLACEHOLDER_MARKERS)


def _as_bool(name: str, raw: str) -> bool:
    value = raw.strip().lower()
    if value in TRUTHY:
        return True
    if value in FALSY:
        return False
    raise ConfigError(f"{name} must be a boolean (true/false), got {raw!r}.")


def _jwt_role(key: str) -> str:
    """Read the ``role`` claim from a Supabase-style JWT, or '' if not a JWT.

    Used only to REFUSE a service_role key. No verification happens here -
    this is a guard rail, not an authentication mechanism.
    """
    parts = key.split(".")
    if len(parts) != 3:
        return ""
    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        claims = json.loads(base64.urlsafe_b64decode(payload))
    except Exception:
        return ""
    return str(claims.get("role", "")) if isinstance(claims, dict) else ""


def _safe_origin(url: str) -> str:
    """Scheme and host only - safe to display, even if a path was pasted."""
    parts = urlsplit(url)
    if not parts.scheme or not parts.netloc:
        return "<invalid URL>"
    return f"{parts.scheme}://{parts.netloc}"


def _is_missing_secrets_error(exc: BaseException) -> bool:
    """True when the failure means "no secrets yet", not "secrets are broken".

    Streamlit reports a MISSING ``secrets.toml`` and a MALFORMED one with the
    same exception class (``StreamlitSecretNotFoundError``, which subclasses
    ``FileNotFoundError``), so the class alone cannot separate them. Only the
    malformed case is raised with ``raise ... from toml_error``, so a chained
    ``__cause__`` is the discriminator. The message check is a defensive
    second signal in case a future Streamlit version stops chaining.
    """
    if exc.__cause__ is not None:
        return False
    if "error parsing" in str(exc).lower():
        return False
    return isinstance(exc, FileNotFoundError) or type(exc).__name__ == (
        "StreamlitSecretNotFoundError"
    )


def _assert_not_privileged_key(key: str) -> None:
    """Refuse any Supabase key that bypasses Row Level Security.

    Two shapes exist today: a JWT whose ``role`` claim is ``service_role``,
    and the newer ``sb_secret_...`` / ``sbp_...`` keys. They are equally
    dangerous, so both are rejected before anything else touches them.
    """
    lowered = key.strip().lower()
    for prefix in PRIVILEGED_KEY_PREFIXES:
        if lowered.startswith(prefix):
            raise ConfigError(
                "SUPABASE_ANON_KEY holds a privileged Supabase key "
                f"({prefix}...). That key bypasses Row Level Security and must "
                "never be used by this application. Replace it with the anon / "
                "publishable key (sb_publishable_...) from Project Settings -> "
                "API, and keep the secret key out of this repository entirely."
            )
    if _jwt_role(key) == "service_role":
        raise ConfigError(
            "SUPABASE_ANON_KEY contains a service_role key. That key bypasses "
            "Row Level Security and must never be used by this application. "
            "Replace it with the anon / publishable key from "
            "Project Settings -> API, and keep the service_role key out of "
            "this repository entirely."
        )


def _validate_supabase_url(raw: str) -> str:
    """Return a normalised Supabase project URL, or raise ``ConfigError``.

    Only ``https://<project-ref>.supabase.co`` is accepted. The checks target
    the three mistakes that actually happen in practice: ``http://``, pasting
    the REST endpoint (``.../rest/v1``) instead of the project URL, and
    pasting a dashboard link with a query string. All three would otherwise
    fail later as a confusing connection error.
    """
    url = raw.strip().rstrip("/")
    parts = urlsplit(url)

    if parts.scheme != "https":
        raise ConfigError(
            "SUPABASE_URL must start with https:// (got "
            f"{parts.scheme or '<no scheme>'}://). The anon key travels in "
            "every request, so plain http would expose it."
        )
    if parts.username or parts.password:
        raise ConfigError(
            "SUPABASE_URL must not contain a username or password."
        )
    if parts.query or parts.fragment:
        raise ConfigError(
            "SUPABASE_URL must be the plain project URL. Remove the query "
            "string or fragment - that looks like a copied dashboard link."
        )
    if parts.path:
        raise ConfigError(
            f"SUPABASE_URL must not contain a path (got {parts.path!r}). Use "
            "the project URL, e.g. https://abcdefghijklmnop.supabase.co - not "
            "the /rest/v1 endpoint."
        )
    try:
        port = parts.port
    except ValueError as exc:
        raise ConfigError(f"SUPABASE_URL has an invalid port: {exc}") from exc
    if port is not None:
        raise ConfigError("SUPABASE_URL must not specify a port.")

    host = (parts.hostname or "").lower()
    if not SUPABASE_HOST_PATTERN.match(host):
        raise ConfigError(
            f"SUPABASE_URL host {host!r} is not a Supabase project URL. "
            "Expected https://<project-ref>.supabase.co - copy it from "
            "Project Settings -> API -> Project URL in the Supabase dashboard."
        )
    return f"https://{host}"


def _unknown_variables(source: Mapping[str, object]) -> tuple[str, ...]:
    """Names that look like our settings but are not recognised.

    Almost always a typo (``SUPABASE_ANONKEY``, ``ADAPTION_URL``), which would
    otherwise be ignored in silence and read as "not configured". This is
    reported for diagnosis and is never fatal.
    """
    known = set(KNOWN_VARIABLES)
    candidates = {str(name) for name in source} | set(os.environ)
    return tuple(
        sorted(
            name
            for name in candidates
            if name.upper() not in known
            and name.upper().startswith(VARIABLE_PREFIXES)
        )
    )


# ---------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------
@dataclass(frozen=True)
class Settings:
    """Immutable snapshot of the application configuration."""

    app_env: str = "development"
    log_level: str = "INFO"

    supabase_url: str = ""
    supabase_anon_key: str = ""

    adaption_enabled: bool = False
    adaption_base_url: str = ""
    adaption_model: str = ""
    adaption_api_key: str = ""

    # Diagnostic only: names that look like ours but are not known (typos).
    unknown_variables: tuple[str, ...] = ()

    # -- construction --------------------------------------------------
    @classmethod
    def load(cls, secrets: Mapping[str, object] | None = None) -> "Settings":
        """Build Settings from st.secrets and the environment.

        Raises ConfigError on unsafe or malformed values. Missing optional
        values are allowed here; use the ``require_*`` methods at the point
        of use so the app can start without the optional AI mentor.
        """
        source = _read_streamlit_secrets() if secrets is None else secrets

        def value(name: str) -> str:
            return _raw(name, source)

        app_env = (value("APP_ENV") or "development").strip().lower()

        log_level = (value("LOG_LEVEL") or "INFO").strip().upper()
        if log_level not in LOG_LEVELS:
            raise ConfigError(
                f"LOG_LEVEL must be one of {sorted(LOG_LEVELS)}, got {log_level!r}."
            )

        supabase_url = value("SUPABASE_URL")
        supabase_anon_key = value("SUPABASE_ANON_KEY")

        # Security guard: never let a privileged key into the app.
        if supabase_anon_key:
            _assert_not_privileged_key(supabase_anon_key)

        # Validate the URL only when a real value was supplied. An unset or
        # placeholder URL is a Phase 1 problem, not a startup error, so the
        # app can still be imported before Supabase exists.
        if not _is_placeholder(supabase_url):
            supabase_url = _validate_supabase_url(supabase_url)

        adaption_raw = value("ADAPTION_ENABLED")
        adaption_enabled = (
            False if _is_placeholder(adaption_raw) else _as_bool("ADAPTION_ENABLED", adaption_raw)
        )

        return cls(
            app_env=app_env,
            log_level=log_level,
            supabase_url=supabase_url,
            supabase_anon_key=supabase_anon_key,
            adaption_enabled=adaption_enabled,
            adaption_base_url=value("ADAPTION_BASE_URL"),
            adaption_model=value("ADAPTION_MODEL"),
            adaption_api_key=value("ADAPTION_API_KEY"),
            unknown_variables=_unknown_variables(source),
        )

    # -- derived state -------------------------------------------------
    @property
    def has_supabase(self) -> bool:
        """True when a real project URL and anon key are present."""
        return not _is_placeholder(self.supabase_url) and not _is_placeholder(
            self.supabase_anon_key
        )

    @property
    def has_adaption_credentials(self) -> bool:
        """True when all three Adaption values look real (switch ignored)."""
        return (
            not _is_placeholder(self.adaption_api_key)
            and not _is_placeholder(self.adaption_base_url)
            and not _is_placeholder(self.adaption_model)
        )

    @property
    def adaption_ready(self) -> bool:
        """True only when the AI mentor is switched ON *and* configured.

        Phase 6 must check this and fall back to the deterministic
        explanation when it is False. The app never depends on the AI to
        produce a study plan.
        """
        return self.adaption_enabled and self.has_adaption_credentials

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    # -- guards --------------------------------------------------------
    def require_supabase(self) -> tuple[str, str]:
        """Return ``(url, anon_key)`` or raise with an actionable message."""
        if self.has_supabase:
            return self.supabase_url, self.supabase_anon_key
        missing = [
            name
            for name, current in (
                ("SUPABASE_URL", self.supabase_url),
                ("SUPABASE_ANON_KEY", self.supabase_anon_key),
            )
            if _is_placeholder(current)
        ]
        raise ConfigError(
            "Supabase is not configured yet. Missing or still a placeholder: "
            + ", ".join(missing)
            + ". Add real values to .streamlit/secrets.toml (recommended) or "
            ".env - see .env.example."
        )

    def require_adaption(self) -> tuple[str, str, str]:
        """Return ``(base_url, model, api_key)`` or raise."""
        if not self.adaption_ready:
            raise ConfigError(
                "The AI Study Mentor is disabled or not configured. Set "
                "ADAPTION_ENABLED=true and provide ADAPTION_BASE_URL, "
                "ADAPTION_MODEL and ADAPTION_API_KEY."
            )
        return self.adaption_base_url, self.adaption_model, self.adaption_api_key

    # -- diagnostics ---------------------------------------------------
    def describe(self) -> dict[str, object]:
        """Configuration summary that is safe to display or log.

        Secret values never appear here - only whether each one is set.
        """
        return {
            "app_env": self.app_env,
            "log_level": self.log_level,
            "supabase_url": (
                "<not set>" if _is_placeholder(self.supabase_url)
                else _safe_origin(self.supabase_url)
            ),
            "supabase_anon_key": (
                "not set" if _is_placeholder(self.supabase_anon_key) else "set"
            ),
            "supabase_configured": self.has_supabase,
            "adaption_enabled": self.adaption_enabled,
            "adaption_ready": self.adaption_ready,
            "adaption_base_url": (
                "<not set>" if _is_placeholder(self.adaption_base_url)
                else _safe_origin(self.adaption_base_url)
            ),
            "adaption_model": self.adaption_model or "<not set>",
            "adaption_api_key": (
                "not set" if _is_placeholder(self.adaption_api_key) else "set"
            ),
            "unknown_variables": self.unknown_variables,
        }

    def __repr__(self) -> str:
        """Never expose secrets through repr, logs, or tracebacks."""
        return (
            f"Settings(app_env={self.app_env!r}, "
            f"supabase={'configured' if self.has_supabase else 'not configured'}, "
            f"adaption_ready={self.adaption_ready})"
        )


# ---------------------------------------------------------------------
# Cached accessor
# ---------------------------------------------------------------------
_SETTINGS: Settings | None = None


def get_settings(*, refresh: bool = False) -> Settings:
    """Return the process-wide Settings object, loading it on first use.

    ``refresh=True`` re-reads the sources (useful after editing .env).
    Safe to cache: it holds no user data and no database connection.
    """
    global _SETTINGS
    if _SETTINGS is None or refresh:
        _SETTINGS = Settings.load()
    return _SETTINGS


def get_log_level() -> str:
    """Convenience helper for logging setup in later phases."""
    return get_settings().log_level


if __name__ == "__main__":
    # Phase 0 sanity check:  python -m src.core.config
    # Prints whether configuration was found - never the secret values.
    for key, shown in get_settings().describe().items():
        print(f"{key:24} {shown}")
