"""Tests for configuration loading and multi-instance resolution."""

from __future__ import annotations

import pytest

from ramzinex_mcp import config
from ramzinex_mcp.config import (
    DEFAULT_PRIVATE_BASE_URL,
    DEFAULT_PUBLIC_BASE_URL,
    InstanceConfig,
    Settings,
)


def test_instance_defaults() -> None:
    cfg = InstanceConfig()
    assert cfg.public_base_url == DEFAULT_PUBLIC_BASE_URL
    assert cfg.private_base_url == DEFAULT_PRIVATE_BASE_URL
    assert cfg.api_version == "v1.0"
    assert cfg.auth_header_name == "Authorization2"
    assert cfg.api_token is None
    assert cfg.api_key is None
    assert cfg.secret is None
    assert cfg.send_x_api_key is True
    assert cfg.enable_trading is False
    assert cfg.enable_withdrawals is False
    assert cfg.account_control is False
    assert cfg.read_only is False
    assert cfg.verify_ssl is True
    assert cfg.timeout == 30.0
    assert cfg.has_credentials is False


def test_has_credentials_token_or_key_secret() -> None:
    assert InstanceConfig(api_token="t").has_credentials is True
    assert InstanceConfig(api_key="k", secret="s").has_credentials is True
    assert InstanceConfig(api_key="k").has_credentials is False
    assert InstanceConfig(secret="s").has_credentials is False


def test_effective_flag_helpers() -> None:
    cfg = InstanceConfig(
        enable_trading=True, enable_withdrawals=True, account_control=True
    )
    assert cfg.trading_allowed() is True
    assert cfg.withdrawals_allowed() is True
    assert cfg.account_control_allowed() is True

    ro = InstanceConfig(
        enable_trading=True,
        enable_withdrawals=True,
        account_control=True,
        read_only=True,
    )
    assert ro.trading_allowed() is False
    assert ro.withdrawals_allowed() is False
    assert ro.account_control_allowed() is False

    mixed = InstanceConfig(
        enable_trading=True, enable_withdrawals=False, account_control=False
    )
    assert mixed.trading_allowed() is True
    assert mixed.withdrawals_allowed() is False
    assert mixed.account_control_allowed() is False

    ac_only = InstanceConfig(account_control=True)
    assert ac_only.account_control_allowed() is True
    assert ac_only.trading_allowed() is False
    assert ac_only.withdrawals_allowed() is False


def test_shorthand_synthesizes_default_instance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RAMZINEX_API_TOKEN", "shorthand-token")
    monkeypatch.setenv("RAMZINEX_ENABLE_TRADING", "true")
    config.get_settings.cache_clear()
    settings = config.get_settings()
    assert "default" in settings.instances
    cfg = settings.resolve()
    assert cfg.api_token == "shorthand-token"
    assert cfg.enable_trading is True
    assert cfg.public_base_url == DEFAULT_PUBLIC_BASE_URL


def test_shorthand_enable_trading_parsing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for raw, expected in [
        ("true", True),
        ("1", True),
        ("yes", True),
        ("on", True),
        ("false", False),
        ("0", False),
        ("nope", False),
    ]:
        monkeypatch.setenv("RAMZINEX_API_TOKEN", "t")
        monkeypatch.setenv("RAMZINEX_ENABLE_TRADING", raw)
        config.get_settings.cache_clear()
        settings = config.get_settings()
        assert settings.resolve().enable_trading is expected, raw


def test_shorthand_all_new_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAMZINEX_API_VERSION", "v2.0")
    monkeypatch.setenv("RAMZINEX_API_KEY", "shorthand-key")
    monkeypatch.setenv("RAMZINEX_SECRET", "shorthand-secret")
    monkeypatch.setenv("RAMZINEX_SEND_X_API_KEY", "true")
    monkeypatch.setenv("RAMZINEX_ENABLE_WITHDRAWALS", "true")
    monkeypatch.setenv("RAMZINEX_VERIFY_SSL", "false")
    monkeypatch.setenv("RAMZINEX_TIMEOUT", "12.5")
    config.get_settings.cache_clear()
    cfg = config.get_settings().resolve()
    assert cfg.api_version == "v2.0"
    assert cfg.api_key == "shorthand-key"
    assert cfg.secret == "shorthand-secret"
    assert cfg.send_x_api_key is True
    assert cfg.enable_withdrawals is True
    assert cfg.verify_ssl is False
    assert cfg.timeout == 12.5
    assert cfg.has_credentials is True


def test_shorthand_read_only_forces_gates_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RAMZINEX_API_TOKEN", "t")
    monkeypatch.setenv("RAMZINEX_ENABLE_TRADING", "true")
    monkeypatch.setenv("RAMZINEX_ENABLE_WITHDRAWALS", "true")
    monkeypatch.setenv("RAMZINEX_ACCOUNT_CONTROL", "true")
    monkeypatch.setenv("RAMZINEX_READ_ONLY", "true")
    config.get_settings.cache_clear()
    cfg = config.get_settings().resolve()
    assert cfg.enable_trading is True
    assert cfg.enable_withdrawals is True
    assert cfg.account_control is True
    assert cfg.read_only is True
    assert cfg.trading_allowed() is False
    assert cfg.withdrawals_allowed() is False
    assert cfg.account_control_allowed() is False


def test_shorthand_account_control_and_auth_header_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RAMZINEX_API_TOKEN", "t")
    monkeypatch.setenv("RAMZINEX_ACCOUNT_CONTROL", "true")
    monkeypatch.setenv("RAMZINEX_AUTH_HEADER_NAME", "Authorization")
    config.get_settings.cache_clear()
    cfg = config.get_settings().resolve()
    assert cfg.account_control is True
    assert cfg.account_control_allowed() is True
    assert cfg.auth_header_name == "Authorization"


def test_shorthand_send_x_api_key_defaults_true(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RAMZINEX_API_TOKEN", "t")
    config.get_settings.cache_clear()
    cfg = config.get_settings().resolve()
    assert cfg.send_x_api_key is True
    assert cfg.auth_header_name == "Authorization2"


def test_shorthand_send_x_api_key_can_be_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RAMZINEX_API_TOKEN", "t")
    monkeypatch.setenv("RAMZINEX_SEND_X_API_KEY", "false")
    config.get_settings.cache_clear()
    cfg = config.get_settings().resolve()
    assert cfg.send_x_api_key is False


def test_nested_api_key_secret_and_withdrawals(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RAMZINEX__INSTANCES__BOT__API_KEY", "bot-key")
    monkeypatch.setenv("RAMZINEX__INSTANCES__BOT__SECRET", "bot-secret")
    monkeypatch.setenv("RAMZINEX__INSTANCES__BOT__ENABLE_TRADING", "true")
    monkeypatch.setenv("RAMZINEX__INSTANCES__BOT__ENABLE_WITHDRAWALS", "true")
    monkeypatch.setenv("RAMZINEX__INSTANCES__BOT__SEND_X_API_KEY", "true")
    monkeypatch.setenv("RAMZINEX__DEFAULT_INSTANCE", "bot")
    config.get_settings.cache_clear()
    cfg = config.get_settings().resolve()
    assert cfg.api_key == "bot-key"
    assert cfg.secret == "bot-secret"
    assert cfg.send_x_api_key is True
    assert cfg.has_credentials is True
    assert cfg.trading_allowed() is True
    assert cfg.withdrawals_allowed() is True


def test_nested_read_only_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAMZINEX__INSTANCES__RO__API_TOKEN", "t")
    monkeypatch.setenv("RAMZINEX__INSTANCES__RO__READ_ONLY", "true")
    config.get_settings.cache_clear()
    cfg = config.get_settings().resolve("ro")
    assert cfg.read_only is True
    assert cfg.trading_allowed() is False
    assert cfg.withdrawals_allowed() is False
    assert cfg.account_control_allowed() is False


def test_nested_account_control_and_auth_header_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RAMZINEX__INSTANCES__ADMIN__API_KEY", "k")
    monkeypatch.setenv("RAMZINEX__INSTANCES__ADMIN__SECRET", "s")
    monkeypatch.setenv("RAMZINEX__INSTANCES__ADMIN__ACCOUNT_CONTROL", "true")
    monkeypatch.setenv(
        "RAMZINEX__INSTANCES__ADMIN__AUTH_HEADER_NAME", "Authorization"
    )
    config.get_settings.cache_clear()
    cfg = config.get_settings().resolve("admin")
    assert cfg.account_control is True
    assert cfg.account_control_allowed() is True
    assert cfg.auth_header_name == "Authorization"
    assert cfg.trading_allowed() is False
    assert cfg.withdrawals_allowed() is False


def test_nested_instances_and_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "RAMZINEX__INSTANCES__BOT__API_TOKEN", "bot-token"
    )
    monkeypatch.setenv(
        "RAMZINEX__INSTANCES__BOT__ENABLE_TRADING", "true"
    )
    monkeypatch.setenv(
        "RAMZINEX__INSTANCES__PERSONAL__API_TOKEN", "personal-token"
    )
    monkeypatch.setenv("RAMZINEX__DEFAULT_INSTANCE", "bot")
    config.get_settings.cache_clear()
    settings = config.get_settings()

    assert settings.default_instance == "bot"
    assert set(settings.instances) == {"bot", "personal"}

    bot = settings.resolve()
    assert bot.api_token == "bot-token"
    assert bot.enable_trading is True

    personal = settings.resolve("personal")
    assert personal.api_token == "personal-token"
    assert personal.enable_trading is False


def test_nested_wins_over_shorthand(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAMZINEX_API_TOKEN", "shorthand")
    monkeypatch.setenv(
        "RAMZINEX__INSTANCES__DEFAULT__API_TOKEN", "nested"
    )
    config.get_settings.cache_clear()
    settings = config.get_settings()
    assert settings.resolve().api_token == "nested"


def test_resolve_unknown_instance_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RAMZINEX__INSTANCES__BOT__API_TOKEN", "t")
    config.get_settings.cache_clear()
    settings = config.get_settings()
    with pytest.raises(ValueError) as excinfo:
        settings.resolve("does-not-exist")
    assert "does-not-exist" in str(excinfo.value)
    assert "bot" in str(excinfo.value)


def test_resolve_with_no_config_returns_public_default() -> None:
    settings = Settings()
    cfg = settings.resolve()
    assert cfg.public_base_url == DEFAULT_PUBLIC_BASE_URL
    assert cfg.api_token is None


def test_resolve_named_with_no_config_raises() -> None:
    settings = Settings()
    with pytest.raises(ValueError):
        settings.resolve("bot")
