from __future__ import annotations

import re
from typing import Any

MAX_LIMIT = 1000
MAX_OFFSET = 10_000_000
ORDER_TYPES = ("buy", "sell")

_TOKEN_PATTERNS = (
    re.compile(r"(Bearer\s+)\S+", re.IGNORECASE),
    re.compile(r"(Token\s+)\S+", re.IGNORECASE),
    re.compile(
        r'("?(?:api[_-]?token|access_token|refresh_token|token|api[_-]?key|'
        r'x-api-key|authorization2?|secret|password)"?\s*[:=]\s*"?)([^",}\s]+)',
        re.IGNORECASE,
    ),
)

_SENSITIVE_KEYS = frozenset(
    {
        "api_token",
        "token",
        "access_token",
        "refresh_token",
        "authorization",
        "authorization2",
        "api_key",
        "apikey",
        "x-api-key",
        "secret",
        "password",
    }
)

_REDACTED = "***REDACTED***"


class GuardrailError(ValueError):
    """Raised when an input fails validation before reaching the API."""


class TradingDisabledError(Exception):
    """Raised when an order tool runs on a non-trading instance.

    Carries a structured refusal payload (see
    :data:`ramzinex_mcp.guardrails.TRADING_DISABLED_PAYLOAD`) that tools return
    verbatim instead of contacting the API.
    """


class WithdrawalsDisabledError(Exception):
    """Raised when a withdrawal tool runs on a non-withdrawal instance.

    Carries a structured refusal payload (see
    :data:`ramzinex_mcp.guardrails.WITHDRAWALS_DISABLED_PAYLOAD`) that tools
    return verbatim instead of contacting the API.
    """


class AccountControlDisabledError(Exception):
    """Raised when an access-management tool runs on a non-account-control instance.

    Carries a structured refusal payload (see
    :data:`ramzinex_mcp.guardrails.ACCOUNT_CONTROL_DISABLED_PAYLOAD`) that tools
    return verbatim instead of contacting the API.
    """


TRADING_DISABLED_PAYLOAD: dict[str, str] = {
    "error": "trading_disabled",
    "message": (
        "Set enable_trading=true (and read_only=false) on this instance to "
        "allow order placement/cancellation."
    ),
}

WITHDRAWALS_DISABLED_PAYLOAD: dict[str, str] = {
    "error": "withdrawals_disabled",
    "message": (
        "Set enable_withdrawals=true (and read_only=false) to allow withdrawals "
        "and deposit-address allocation."
    ),
}

ACCOUNT_CONTROL_DISABLED_PAYLOAD: dict[str, str] = {
    "error": "account_control_disabled",
    "message": (
        "Set account_control=true (and read_only=false) on this instance to "
        "allow API-key access management (editGeneralAccess / editPrivateAccess)."
    ),
}


def _trading_allowed(config: Any) -> bool:
    """Effective trading permission for ``config`` (false when read_only)."""
    allowed = getattr(config, "trading_allowed", None)
    if callable(allowed):
        return bool(allowed())
    return bool(getattr(config, "enable_trading", False)) and not bool(
        getattr(config, "read_only", False)
    )


def _withdrawals_allowed(config: Any) -> bool:
    """Effective withdrawal permission for ``config`` (false when read_only)."""
    allowed = getattr(config, "withdrawals_allowed", None)
    if callable(allowed):
        return bool(allowed())
    return bool(getattr(config, "enable_withdrawals", False)) and not bool(
        getattr(config, "read_only", False)
    )


def _account_control_allowed(config: Any) -> bool:
    """Effective account-control permission for ``config`` (false when read_only)."""
    allowed = getattr(config, "account_control_allowed", None)
    if callable(allowed):
        return bool(allowed())
    return bool(getattr(config, "account_control", False)) and not bool(
        getattr(config, "read_only", False)
    )


def ensure_trading_enabled(config: Any) -> None:
    """Raise :class:`TradingDisabledError` unless trading is *effectively* on.

    ``config`` is the resolved :class:`~ramzinex_mcp.config.InstanceConfig`.
    Order tools call this *before* doing anything else so that, when trading is
    disabled (or ``read_only`` is set), no request is ever sent to Ramzinex.
    """
    if not _trading_allowed(config):
        raise TradingDisabledError(TRADING_DISABLED_PAYLOAD["message"])


def ensure_withdrawals_enabled(config: Any) -> None:
    """Raise :class:`WithdrawalsDisabledError` unless withdrawals are on.

    ``config`` is the resolved :class:`~ramzinex_mcp.config.InstanceConfig`.
    Withdrawal tools call this *before* doing anything else so that, when
    withdrawals are disabled (or ``read_only`` is set), no request is ever sent.
    """
    if not _withdrawals_allowed(config):
        raise WithdrawalsDisabledError(WITHDRAWALS_DISABLED_PAYLOAD["message"])


def ensure_account_control_enabled(config: Any) -> None:
    """Raise :class:`AccountControlDisabledError` unless account control is on.

    ``config`` is the resolved :class:`~ramzinex_mcp.config.InstanceConfig`.
    Access-management tools call this *before* doing anything else so that, when
    account control is disabled (or ``read_only`` is set), no request is ever
    sent.
    """
    if not _account_control_allowed(config):
        raise AccountControlDisabledError(ACCOUNT_CONTROL_DISABLED_PAYLOAD["message"])


def redact_token(text: str) -> str:
    """Redact anything that looks like an auth token from ``text``."""
    redacted = text
    for pattern in _TOKEN_PATTERNS:
        redacted = pattern.sub(lambda m: m.group(1) + _REDACTED, redacted)
    return redacted


def redact_payload(value: Any) -> Any:
    """Recursively redact secrets from a JSON-like ``value``.

    Two rules are applied while walking dicts and lists:

    * any string value is passed through :func:`redact_token` so an inline
      ``Bearer <x>`` / ``api_token: <x>`` is scrubbed; and
    * the value under a sensitive key (``api_token``, ``authorization``, ...) is
      replaced wholesale, since a bare token value carries no recognizable
      pattern of its own.
    """
    if isinstance(value, str):
        return redact_token(value)
    if isinstance(value, dict):
        return {
            key: (
                _REDACTED
                if isinstance(key, str) and key.lower() in _SENSITIVE_KEYS
                else redact_payload(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_payload(item) for item in value]
    return value


def validate_order_type(value: Any) -> str:
    """Validate that ``value`` is ``buy`` or ``sell`` and return it normalized."""
    if not isinstance(value, str):
        raise GuardrailError("type must be a string ('buy' or 'sell').")
    normalized = value.strip().lower()
    if normalized not in ORDER_TYPES:
        raise GuardrailError(
            f"type must be one of {ORDER_TYPES}, got {value!r}."
        )
    return normalized


def validate_non_empty_string(value: Any, *, field: str) -> str:
    """Validate that ``value`` is a non-empty string and return it stripped."""
    if not isinstance(value, str) or not value.strip():
        raise GuardrailError(f"{field} must be a non-empty string.")
    return value.strip()


def validate_positive_number(value: Any, *, field: str) -> float:
    """Validate that ``value`` is a number strictly greater than zero."""
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise GuardrailError(f"{field} must be a number, got {value!r}.") from exc
    if number != number or number in (float("inf"), float("-inf")):
        raise GuardrailError(f"{field} must be a finite number.")
    if number <= 0:
        raise GuardrailError(f"{field} must be greater than zero, got {value!r}.")
    return number


def validate_flag(value: Any, *, field: str) -> int:
    """Validate that ``value`` is a 0/1 flag and return it as an int.

    Accepts the ints ``0``/``1`` (and bools, mapped to 0/1), and the strings
    ``"0"``/``"1"``, since the Ramzinex access-management endpoints take integer
    0/1 toggles. Rejects floats, other ints, and anything else.
    """
    if isinstance(value, bool):
        return int(value)
    if not isinstance(value, (int, str)):
        raise GuardrailError(f"{field} must be 0 or 1, got {value!r}.")
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise GuardrailError(
            f"{field} must be 0 or 1, got {value!r}."
        ) from exc
    if number not in (0, 1):
        raise GuardrailError(f"{field} must be 0 or 1, got {value!r}.")
    return number


def validate_id(value: Any, *, field: str, positive: bool = False) -> int:
    """Validate that ``value`` is a non-negative integer id and return it.

    Set ``positive=True`` to additionally reject zero (e.g. for ``network_id``).
    """
    if isinstance(value, bool):
        raise GuardrailError(f"{field} must be a numeric id, got {value!r}.")
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise GuardrailError(
            f"{field} must be a numeric id, got {value!r}."
        ) from exc
    if number < 0:
        raise GuardrailError(f"{field} must be non-negative, got {value!r}.")
    if positive and number == 0:
        raise GuardrailError(f"{field} must be greater than zero, got {value!r}.")
    return number


def clamp_int(
    value: int | None,
    *,
    default: int,
    minimum: int = 0,
    maximum: int,
) -> int:
    """Clamp ``value`` into ``[minimum, maximum]``, using ``default`` if None."""
    if value is None:
        value = default
    try:
        value = int(value)
    except (TypeError, ValueError) as exc:
        raise GuardrailError(f"Expected an integer, got {value!r}.") from exc
    return max(minimum, min(maximum, value))


def ensure_id_list(value: Any, *, field: str) -> list[int]:
    """Validate ``value`` is a list of numeric ids; return it as a list of ints.

    Accepts ``None`` (→ empty list) so optional filter parameters can default to
    "no filter".
    """
    if value is None:
        return []
    if not isinstance(value, list):
        raise GuardrailError(f"{field} must be a list of numeric ids.")
    return [validate_id(item, field=f"{field}[]") for item in value]


def ensure_str_list(value: Any, *, field: str) -> list[str]:
    """Validate ``value`` is a non-empty list of non-empty strings."""
    if not isinstance(value, list) or not value:
        raise GuardrailError(f"{field} must be a non-empty list of strings.")
    out: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise GuardrailError(f"{field} must contain only non-empty strings.")
        out.append(item.strip())
    return out
