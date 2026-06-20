from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from ..client import RamzinexClient, RamzinexError
from ..config import get_settings
from ..guardrails import (
    ACCOUNT_CONTROL_DISABLED_PAYLOAD,
    TRADING_DISABLED_PAYLOAD,
    WITHDRAWALS_DISABLED_PAYLOAD,
    AccountControlDisabledError,
    GuardrailError,
    TradingDisabledError,
    WithdrawalsDisabledError,
    redact_payload,
    redact_token,
)


async def run_with_client(
    instance: str | None,
    func: Callable[[RamzinexClient], Awaitable[Any]],
    *,
    require_trading: bool = False,
    require_withdrawals: bool = False,
    require_account_control: bool = False,
) -> Any:
    """Resolve ``instance``, run ``func`` with a client, and shape errors.

    Returns either the value produced by ``func`` or an
    ``{"error": ..., "error_type": ...}`` dict. The instance is resolved from
    configuration; configuration/validation problems are reported without ever
    contacting the network.

    When ``require_trading`` (resp. ``require_withdrawals`` /
    ``require_account_control``) is true the resolved instance's *effective*
    permission is checked *before* a client is created or any request is made;
    if it is off, the structured refusal is returned and ``func`` is never
    invoked. ``read_only`` forces all three permissions off.
    """
    try:
        config = get_settings().resolve(instance)
    except ValueError as exc:
        return _error(exc, error_type="configuration_error")

    if require_trading and not config.trading_allowed():
        return dict(TRADING_DISABLED_PAYLOAD)
    if require_withdrawals and not config.withdrawals_allowed():
        return dict(WITHDRAWALS_DISABLED_PAYLOAD)
    if require_account_control and not config.account_control_allowed():
        return dict(ACCOUNT_CONTROL_DISABLED_PAYLOAD)

    client = RamzinexClient(config)
    try:
        return await func(client)
    except TradingDisabledError:
        return dict(TRADING_DISABLED_PAYLOAD)
    except WithdrawalsDisabledError:
        return dict(WITHDRAWALS_DISABLED_PAYLOAD)
    except AccountControlDisabledError:
        return dict(ACCOUNT_CONTROL_DISABLED_PAYLOAD)
    except GuardrailError as exc:
        return _error(exc, error_type="validation_error")
    except RamzinexError as exc:
        payload = _error(exc, error_type="api_error")
        if exc.status_code is not None:
            payload["status_code"] = exc.status_code
        if exc.payload is not None:
            payload["details"] = redact_payload(exc.payload)
        return payload
    except Exception as exc:
        return _error(exc, error_type="unexpected_error")
    finally:
        await client.aclose()


def _error(exc: Exception, *, error_type: str) -> dict[str, Any]:
    """Build a redacted error dict from ``exc``."""
    return {"error": redact_token(str(exc)), "error_type": error_type}
