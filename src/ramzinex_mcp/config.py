from __future__ import annotations

import os
from functools import lru_cache

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_PUBLIC_BASE_URL = "https://publicapi.ramzinex.com"
DEFAULT_PRIVATE_BASE_URL = "https://ramzinex.com"
DEFAULT_API_VERSION = "v1.0"
DEFAULT_AUTH_HEADER_NAME = "Authorization2"
DEFAULT_INSTANCE_NAME = "default"
_TRUE_VALUES = frozenset({"1", "true", "yes", "on", "y", "t"})


def _as_bool(value: str | None, *, default: bool = False) -> bool:
    """Parse a string env value into a bool, defaulting when unset."""
    if value is None:
        return default
    return value.strip().lower() in _TRUE_VALUES


class InstanceConfig(BaseModel):
    public_base_url: str = Field(
        default=DEFAULT_PUBLIC_BASE_URL,
        description=(
            "Base URL for Ramzinex public (no-auth) endpoints, e.g. "
            "https://publicapi.ramzinex.com"
        ),
    )
    private_base_url: str = Field(
        default=DEFAULT_PRIVATE_BASE_URL,
        description=(
            "Base URL for Ramzinex private (Bearer) endpoints, e.g. "
            "https://ramzinex.com"
        ),
    )
    api_version: str = Field(
        default=DEFAULT_API_VERSION,
        description=(
            "API version segment used to build "
            "/exchange/api/{api_version}/exchange/... paths (default 'v1.0'). "
            "The simple prices feed always omits this segment."
        ),
    )
    auth_header_name: str = Field(
        default=DEFAULT_AUTH_HEADER_NAME,
        description=(
            "Name of the header carrying the bearer token on private calls. "
            "Defaults to 'Authorization2' (what the live Ramzinex API requires); "
            "set to 'Authorization' for legacy compatibility."
        ),
    )
    api_token: str | None = Field(
        default=None,
        description=(
            "Pre-issued Ramzinex bearer token sent as '<auth_header_name>: "
            "Bearer <api_token>' on private endpoints. Takes precedence over the "
            "api_key/secret login flow. Not required for public tools."
        ),
    )
    api_key: str | None = Field(
        default=None,
        description=(
            "Ramzinex API key used (with 'secret') to obtain a bearer token via "
            "the auth/api_key/getToken login flow when no api_token is set."
        ),
    )
    secret: str | None = Field(
        default=None,
        description=(
            "Ramzinex API secret paired with 'api_key' for the getToken login "
            "flow. Never logged or returned."
        ),
    )
    send_x_api_key: bool = Field(
        default=True,
        description=(
            "When true (the default) and an api_key is configured, send the "
            "header 'x-api-key: <api_key>' on private calls. The live Ramzinex "
            "API requires this alongside the bearer token."
        ),
    )
    enable_trading: bool = Field(
        default=False,
        description=(
            "Switch for order-placing tools (place/cancel orders). When false "
            "(the default) those tools refuse to run. Forced off by read_only."
        ),
    )
    enable_withdrawals: bool = Field(
        default=False,
        description=(
            "Switch for money-moving withdrawal tools (submit/confirm withdraw) "
            "and deposit-address allocation. Separate from enable_trading; "
            "defaults to false and is forced off by read_only."
        ),
    )
    account_control: bool = Field(
        default=False,
        description=(
            "Switch for API-key access-management tools (editGeneralAccess / "
            "editPrivateAccess). Separate from trading/withdrawals; defaults to "
            "false and is forced off by read_only."
        ),
    )
    read_only: bool = Field(
        default=False,
        description=(
            "Master safety switch. When true, forces enable_trading, "
            "enable_withdrawals, AND account_control off regardless of their "
            "values."
        ),
    )
    verify_ssl: bool = Field(
        default=True,
        description="Whether to verify the TLS certificate of the API hosts.",
    )
    timeout: float = Field(
        default=30.0,
        description="Per-request timeout in seconds.",
    )

    def trading_allowed(self) -> bool:
        """Return the *effective* trading permission (false when read_only)."""
        return self.enable_trading and not self.read_only

    def withdrawals_allowed(self) -> bool:
        """Return the *effective* withdrawal permission (false when read_only)."""
        return self.enable_withdrawals and not self.read_only

    def account_control_allowed(self) -> bool:
        """Return the *effective* account-control permission (false when read_only)."""
        return self.account_control and not self.read_only

    @property
    def has_credentials(self) -> bool:
        """Whether any private-auth credentials are configured.

        True when a pre-issued token OR a full api_key+secret pair is present.
        """
        return bool(self.api_token) or bool(self.api_key and self.secret)


class Settings(BaseSettings):
    """Top-level settings, including the map of named Ramzinex instances."""

    model_config = SettingsConfigDict(
        env_prefix="RAMZINEX__",
        env_nested_delimiter="__",
        extra="ignore",
    )

    instances: dict[str, InstanceConfig] = Field(default_factory=dict)
    default_instance: str = Field(default=DEFAULT_INSTANCE_NAME)
    log_level: str = Field(default="INFO")

    def _ensure_shorthand_instance(self) -> None:
        """Synthesize a ``default`` instance from shorthand env vars if needed.

        The single-underscore ``RAMZINEX_*`` variables (e.g. ``RAMZINEX_API_TOKEN``,
        ``RAMZINEX_API_KEY``/``RAMZINEX_SECRET``, ``RAMZINEX_AUTH_HEADER_NAME``,
        ``RAMZINEX_ENABLE_TRADING``, ``RAMZINEX_ACCOUNT_CONTROL``,
        ``RAMZINEX_READ_ONLY``, ...) provide a convenient single-instance setup.
        They only take effect when no instance of that name was configured via
        the nested form.
        """
        raw = {
            "public_base_url": os.environ.get("RAMZINEX_PUBLIC_BASE_URL"),
            "private_base_url": os.environ.get("RAMZINEX_PRIVATE_BASE_URL"),
            "api_version": os.environ.get("RAMZINEX_API_VERSION"),
            "auth_header_name": os.environ.get("RAMZINEX_AUTH_HEADER_NAME"),
            "api_token": os.environ.get("RAMZINEX_API_TOKEN"),
            "api_key": os.environ.get("RAMZINEX_API_KEY"),
            "secret": os.environ.get("RAMZINEX_SECRET"),
            "send_x_api_key": os.environ.get("RAMZINEX_SEND_X_API_KEY"),
            "enable_trading": os.environ.get("RAMZINEX_ENABLE_TRADING"),
            "enable_withdrawals": os.environ.get("RAMZINEX_ENABLE_WITHDRAWALS"),
            "account_control": os.environ.get("RAMZINEX_ACCOUNT_CONTROL"),
            "read_only": os.environ.get("RAMZINEX_READ_ONLY"),
            "verify_ssl": os.environ.get("RAMZINEX_VERIFY_SSL"),
            "timeout": os.environ.get("RAMZINEX_TIMEOUT"),
        }

        if not any(value is not None for value in raw.values()):
            return

        name = self.default_instance or DEFAULT_INSTANCE_NAME
        if name in self.instances:
            return

        kwargs: dict[str, object] = {
            "public_base_url": raw["public_base_url"] or DEFAULT_PUBLIC_BASE_URL,
            "private_base_url": raw["private_base_url"] or DEFAULT_PRIVATE_BASE_URL,
            "api_version": raw["api_version"] or DEFAULT_API_VERSION,
            "auth_header_name": raw["auth_header_name"] or DEFAULT_AUTH_HEADER_NAME,
            "api_token": raw["api_token"],
            "api_key": raw["api_key"],
            "secret": raw["secret"],
            "send_x_api_key": _as_bool(raw["send_x_api_key"], default=True),
            "enable_trading": _as_bool(raw["enable_trading"]),
            "enable_withdrawals": _as_bool(raw["enable_withdrawals"]),
            "account_control": _as_bool(raw["account_control"]),
            "read_only": _as_bool(raw["read_only"]),
            "verify_ssl": _as_bool(raw["verify_ssl"], default=True),
        }
        if raw["timeout"] is not None:
            try:
                kwargs["timeout"] = float(raw["timeout"])
            except ValueError:
                pass

        self.instances[name] = InstanceConfig(**kwargs)

    def resolve(self, instance: str | None = None) -> InstanceConfig:
        """Return the :class:`InstanceConfig` for ``instance``.

        When ``instance`` is ``None`` the configured ``default_instance`` is
        used. Falls back to a public-only default instance when nothing at all
        is configured, so the public market-data tools work out of the box.
        Raises :class:`ValueError` (listing the known instances) when a
        *named* instance is requested but not configured.
        """
        name = instance or self.default_instance
        if name in self.instances:
            return self.instances[name]

        if not self.instances and name == self.default_instance:
            return InstanceConfig()

        known = ", ".join(sorted(self.instances)) or "(none configured)"
        raise ValueError(
            f"Unknown Ramzinex instance '{name}'. "
            f"Known instances: {known}. "
            "Configure instances via "
            "RAMZINEX__INSTANCES__<NAME>__API_TOKEN (or API_KEY+SECRET) or the "
            "shorthand RAMZINEX_API_TOKEN."
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached :class:`Settings` loaded from the environment."""
    settings = Settings()
    settings._ensure_shorthand_instance()
    return settings
