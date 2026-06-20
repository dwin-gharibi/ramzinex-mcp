"""Tests for shared helpers: _exec shaping and guardrail validators/redaction."""

from __future__ import annotations

import pytest

from ramzinex_mcp.guardrails import (
    GuardrailError,
    clamp_int,
    ensure_id_list,
    ensure_str_list,
    redact_payload,
    redact_token,
    validate_flag,
    validate_id,
    validate_non_empty_string,
    validate_order_type,
    validate_positive_number,
)
from ramzinex_mcp.tools._exec import as_dict, build_body, build_params


def test_build_body_drops_none() -> None:
    assert build_body(a=1, b=None, c="x") == {"a": 1, "c": "x"}


def test_build_params_drops_none_and_bools_to_int() -> None:
    assert build_params(a=1, b=None, withdraw=True, deposit=False) == {
        "a": 1,
        "withdraw": 1,
        "deposit": 0,
    }


def test_as_dict_wraps_non_dict() -> None:
    assert as_dict({"x": 1}) == {"x": 1}
    assert as_dict(None) == {}
    assert as_dict([1, 2]) == {"data": [1, 2]}


def test_validate_order_type_ok() -> None:
    assert validate_order_type("buy") == "buy"
    assert validate_order_type("SELL") == "sell"
    assert validate_order_type(" Buy ") == "buy"


def test_validate_order_type_bad() -> None:
    with pytest.raises(GuardrailError):
        validate_order_type("hold")
    with pytest.raises(GuardrailError):
        validate_order_type(123)


def test_validate_positive_number() -> None:
    assert validate_positive_number(1.5, field="amount") == 1.5
    assert validate_positive_number("2", field="amount") == 2.0
    for bad in (0, -1, "abc", float("inf"), float("nan")):
        with pytest.raises(GuardrailError):
            validate_positive_number(bad, field="amount")


def test_validate_id() -> None:
    assert validate_id(5, field="id") == 5
    assert validate_id("7", field="id") == 7
    assert validate_id(0, field="id") == 0
    for bad in (-1, "x", True, None):
        with pytest.raises(GuardrailError):
            validate_id(bad, field="id")


def test_validate_id_positive_rejects_zero() -> None:
    assert validate_id(3, field="network_id", positive=True) == 3
    with pytest.raises(GuardrailError):
        validate_id(0, field="network_id", positive=True)


def test_validate_flag() -> None:
    assert validate_flag(0, field="alert") == 0
    assert validate_flag(1, field="alert") == 1
    assert validate_flag("1", field="alert") == 1
    assert validate_flag(True, field="alert") == 1
    assert validate_flag(False, field="alert") == 0
    for bad in (2, -1, "x", None, 1.5):
        with pytest.raises(GuardrailError):
            validate_flag(bad, field="alert")


def test_validate_non_empty_string() -> None:
    assert validate_non_empty_string(" addr ", field="address") == "addr"
    for bad in ("", "   ", 123, None):
        with pytest.raises(GuardrailError):
            validate_non_empty_string(bad, field="address")


def test_clamp_int() -> None:
    assert clamp_int(None, default=10, maximum=100) == 10
    assert clamp_int(5, default=10, maximum=100) == 5
    assert clamp_int(500, default=10, maximum=100) == 100
    assert clamp_int(-3, default=10, minimum=0, maximum=100) == 0
    with pytest.raises(GuardrailError):
        clamp_int("nope", default=10, maximum=100)


def test_ensure_id_list() -> None:
    assert ensure_id_list(None, field="pairs") == []
    assert ensure_id_list([1, "2", 3], field="pairs") == [1, 2, 3]
    with pytest.raises(GuardrailError):
        ensure_id_list("notalist", field="pairs")
    with pytest.raises(GuardrailError):
        ensure_id_list([1, "x"], field="pairs")


def test_ensure_str_list() -> None:
    assert ensure_str_list(["ETH", " btc "], field="networks") == ["ETH", "btc"]
    with pytest.raises(GuardrailError):
        ensure_str_list([], field="networks")
    with pytest.raises(GuardrailError):
        ensure_str_list(["", "x"], field="networks")
    with pytest.raises(GuardrailError):
        ensure_str_list("notalist", field="networks")


def test_redact_token_bearer() -> None:
    out = redact_token("Authorization: Bearer abc.def.ghi failed")
    assert "abc.def.ghi" not in out
    assert "REDACTED" in out


def test_redact_token_keyvalue() -> None:
    out = redact_token('{"api_token": "supersecret"}')
    assert "supersecret" not in out


def test_redact_token_authorization2_and_x_api_key() -> None:
    out = redact_token("Authorization2=Bearer abc.def x-api-key=KEY123")
    assert "abc.def" not in out
    assert "KEY123" not in out
    assert "REDACTED" in out


def test_redact_payload_authorization2_key() -> None:
    red = redact_payload({"Authorization2": "Bearer leaked", "ok": "v"})
    flat = repr(red)
    assert "leaked" not in flat
    assert "v" in flat


def test_redact_payload_recursive() -> None:
    payload = {
        "api_token": "secret1",
        "nested": {"authorization": "Bearer secret2", "ok": "value"},
        "list": [{"password": "secret3"}, "plain Bearer secret4"],
    }
    red = redact_payload(payload)
    flat = repr(red)
    assert "secret1" not in flat
    assert "secret2" not in flat
    assert "secret3" not in flat
    assert "secret4" not in flat
    assert "value" in flat
