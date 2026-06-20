"""Tests for the async RamzinexClient: base routing, Authorization2 + x-api-key
auth, the getToken login flow, and secret redaction.
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from ramzinex_mcp.client import RamzinexClient, RamzinexError, _clear_token_cache
from ramzinex_mcp.config import InstanceConfig

PUBLIC = "https://publicapi.ramzinex.test"
PRIVATE = "https://private.ramzinex.test"
GETTOKEN = f"{PRIVATE}/exchange/api/v1.0/exchange/auth/api_key/getToken"


@pytest.fixture(autouse=True)
def _reset_token_cache():
    """Clear the in-memory login-token cache around every client test."""
    _clear_token_cache()
    yield
    _clear_token_cache()


def _config(token: str | None = "tok") -> InstanceConfig:
    return InstanceConfig(
        public_base_url=PUBLIC,
        private_base_url=PRIVATE,
        api_token=token,
    )


def _key_config(**overrides) -> InstanceConfig:
    """An api_key+secret instance (no pre-issued token)."""
    base = {
        "public_base_url": PUBLIC,
        "private_base_url": PRIVATE,
        "api_token": None,
        "api_key": "KEY",
        "secret": "SECRET",
    }
    base.update(overrides)
    return InstanceConfig(**base)


@respx.mock
async def test_public_get_uses_public_base() -> None:
    route = respx.get(f"{PUBLIC}/exchange/api/v1.0/exchange/pairs").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    async with RamzinexClient(_config()) as client:
        result = await client.get_json("/exchange/api/v1.0/exchange/pairs")
    assert result == {"data": []}
    assert route.called


@respx.mock
async def test_private_get_uses_private_base() -> None:
    route = respx.get(
        f"{PRIVATE}/exchange/api/v1.0/exchange/users/me/funds/details"
    ).mock(return_value=httpx.Response(200, json={"data": {}}))
    async with RamzinexClient(_config()) as client:
        result = await client.get_json(
            "/exchange/api/v1.0/exchange/users/me/funds/details", private=True
        )
    assert result == {"data": {}}
    assert route.called


@respx.mock
async def test_private_call_sends_authorization2_header() -> None:
    route = respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RamzinexClient(_config("my-secret-token")) as client:
        await client.get_json("/x", private=True)
    assert route.calls.last.request.headers["Authorization2"] == (
        "Bearer my-secret-token"
    )
    assert "Authorization" not in route.calls.last.request.headers


@respx.mock
async def test_private_call_with_key_sends_authorization2_and_x_api_key() -> None:
    cfg = InstanceConfig(
        public_base_url=PUBLIC,
        private_base_url=PRIVATE,
        api_token="tok",
        api_key="KEY",
    )
    route = respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RamzinexClient(cfg) as client:
        await client.get_json("/x", private=True)
    headers = route.calls.last.request.headers
    assert headers["Authorization2"] == "Bearer tok"
    assert headers["x-api-key"] == "KEY"


@respx.mock
async def test_legacy_authorization_header_mode() -> None:
    cfg = InstanceConfig(
        public_base_url=PUBLIC,
        private_base_url=PRIVATE,
        api_token="legacy-tok",
        auth_header_name="Authorization",
    )
    route = respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RamzinexClient(cfg) as client:
        await client.get_json("/x", private=True)
    headers = route.calls.last.request.headers
    assert headers["Authorization"] == "Bearer legacy-tok"
    assert "Authorization2" not in headers


@respx.mock
async def test_public_call_omits_auth_headers() -> None:
    route = respx.get(f"{PUBLIC}/y").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RamzinexClient(_config("my-secret-token")) as client:
        await client.get_json("/y", private=False)
    assert "Authorization2" not in route.calls.last.request.headers
    assert "Authorization" not in route.calls.last.request.headers


@respx.mock
async def test_private_post_sends_authorization2_and_body() -> None:
    import json as _json

    route = respx.post(f"{PRIVATE}/orders").mock(
        return_value=httpx.Response(200, json={"data": {"id": 1}})
    )
    async with RamzinexClient(_config("tkn")) as client:
        await client.post_json("/orders", private=True, json={"pair_id": 2})
    assert route.calls.last.request.headers["Authorization2"] == "Bearer tkn"
    body = _json.loads(route.calls.last.request.content.decode())
    assert body == {"pair_id": 2}


async def test_private_call_without_token_raises() -> None:
    async with RamzinexClient(_config(None)) as client:
        with pytest.raises(RamzinexError) as excinfo:
            await client.get_json("/x", private=True)
    assert "api_token" in str(excinfo.value)


@respx.mock
async def test_non_2xx_raises_with_status_and_payload() -> None:
    respx.post(f"{PRIVATE}/orders/limit").mock(
        return_value=httpx.Response(400, json={"error": "bad amount"})
    )
    async with RamzinexClient(_config()) as client:
        with pytest.raises(RamzinexError) as excinfo:
            await client.post_json("/orders/limit", private=True, json={})
    assert excinfo.value.status_code == 400
    assert excinfo.value.payload == {"error": "bad amount"}


@respx.mock
async def test_error_message_redacts_bearer_token() -> None:
    respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(
            401, json={"detail": "Bearer abc123secret rejected"}
        )
    )
    async with RamzinexClient(_config()) as client:
        with pytest.raises(RamzinexError) as excinfo:
            await client.get_json("/x", private=True)
    assert "abc123secret" not in str(excinfo.value)
    assert "REDACTED" in str(excinfo.value)


@respx.mock
async def test_transport_error_wrapped_and_redacted() -> None:
    respx.get(f"{PUBLIC}/x").mock(side_effect=httpx.ConnectError("boom"))
    async with RamzinexClient(_config()) as client:
        with pytest.raises(RamzinexError) as excinfo:
            await client.get_json("/x")
    assert "Ramzinex" in str(excinfo.value)


@respx.mock
async def test_empty_body_returns_none() -> None:
    respx.post(f"{PRIVATE}/funds/refresh").mock(
        return_value=httpx.Response(204)
    )
    async with RamzinexClient(_config()) as client:
        result = await client.post_json("/funds/refresh", private=True)
    assert result is None


@respx.mock
async def test_base_url_trailing_slash_stripped() -> None:
    cfg = InstanceConfig(
        public_base_url=f"{PUBLIC}/",
        private_base_url=f"{PRIVATE}/",
        api_token="t",
    )
    route = respx.get(f"{PUBLIC}/exchange/api/exchange/prices").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RamzinexClient(cfg) as client:
        await client.get_json("/exchange/api/exchange/prices")
    assert route.called


@respx.mock
async def test_has_token_property() -> None:
    async with RamzinexClient(_config("x")) as client:
        assert client.has_token is True
    async with RamzinexClient(_config(None)) as client:
        assert client.has_token is False


@respx.mock
async def test_params_are_sent() -> None:
    route = respx.get(f"{PUBLIC}/exchange/api/v1.0/exchange/networks").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    async with RamzinexClient(_config()) as client:
        await client.get_json(
            "/exchange/api/v1.0/exchange/networks",
            params={"currency_id": 11, "withdraw": 1},
        )
    sent = route.calls.last.request.url
    assert "currency_id=11" in str(sent)
    assert "withdraw=1" in str(sent)


@respx.mock
async def test_getToken_login_then_private_call_uses_token() -> None:
    login = respx.post(GETTOKEN).mock(
        return_value=httpx.Response(200, json={"data": {"token": "issued-123"}})
    )
    private = respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(200, json={"ok": True})
    )
    async with RamzinexClient(_key_config()) as client:
        result = await client.get_json("/x", private=True)
    assert result == {"ok": True}
    assert login.called
    body = json.loads(login.calls.last.request.content.decode())
    assert body == {"api_key": "KEY", "secret": "SECRET"}
    assert (
        private.calls.last.request.headers["Authorization2"]
        == "Bearer issued-123"
    )


@respx.mock
async def test_getToken_top_level_token_shape() -> None:
    respx.post(GETTOKEN).mock(
        return_value=httpx.Response(200, json={"token": "top-level"})
    )
    private = respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RamzinexClient(_key_config()) as client:
        await client.get_json("/x", private=True)
    assert (
        private.calls.last.request.headers["Authorization2"] == "Bearer top-level"
    )


@respx.mock
async def test_getToken_login_cached_across_calls() -> None:
    login = respx.post(GETTOKEN).mock(
        return_value=httpx.Response(200, json={"data": {"token": "cached"}})
    )
    respx.get(f"{PRIVATE}/x").mock(return_value=httpx.Response(200, json={}))
    cfg = _key_config()
    async with RamzinexClient(cfg) as client:
        await client.get_json("/x", private=True)
        await client.get_json("/x", private=True)
    assert login.call_count == 1


@respx.mock
async def test_getToken_cache_keyed_by_secret() -> None:
    tokens = iter(["tok-for-s1", "tok-for-s2"])
    login = respx.post(GETTOKEN).mock(
        side_effect=lambda request: httpx.Response(
            200, json={"data": {"token": next(tokens)}}
        )
    )
    private = respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RamzinexClient(_key_config(secret="S1")) as c1:
        await c1.get_json("/x", private=True)
    async with RamzinexClient(_key_config(secret="S2")) as c2:
        await c2.get_json("/x", private=True)
    assert login.call_count == 2
    assert (
        private.calls.last.request.headers["Authorization2"] == "Bearer tok-for-s2"
    )


@respx.mock
async def test_getToken_reauth_on_401() -> None:
    tokens = iter(["first", "second"])
    login = respx.post(GETTOKEN).mock(
        side_effect=lambda request: httpx.Response(
            200, json={"data": {"token": next(tokens)}}
        )
    )
    responses = iter(
        [
            httpx.Response(401, json={"error": "expired"}),
            httpx.Response(200, json={"ok": True}),
        ]
    )
    private = respx.get(f"{PRIVATE}/x").mock(
        side_effect=lambda request: next(responses)
    )
    async with RamzinexClient(_key_config()) as client:
        result = await client.get_json("/x", private=True)
    assert result == {"ok": True}
    assert login.call_count == 2
    assert private.calls.last.request.headers["Authorization2"] == "Bearer second"


@respx.mock
async def test_getToken_missing_token_raises() -> None:
    respx.post(GETTOKEN).mock(
        return_value=httpx.Response(200, json={"data": {}})
    )
    async with RamzinexClient(_key_config()) as client:
        with pytest.raises(RamzinexError) as excinfo:
            await client.get_json("/x", private=True)
    assert "token" in str(excinfo.value).lower()


@respx.mock
async def test_authenticate_reports_success() -> None:
    respx.post(GETTOKEN).mock(
        return_value=httpx.Response(200, json={"data": {"token": "abc"}})
    )
    async with RamzinexClient(_key_config()) as client:
        assert await client.authenticate() is True


async def test_authenticate_without_credentials_raises() -> None:
    async with RamzinexClient(_config(None)) as client:
        with pytest.raises(RamzinexError):
            await client.authenticate()


@respx.mock
async def test_x_api_key_sent_by_default_with_key() -> None:
    respx.post(GETTOKEN).mock(
        return_value=httpx.Response(200, json={"data": {"token": "t"}})
    )
    private = respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RamzinexClient(_key_config()) as client:
        await client.get_json("/x", private=True)
    assert private.calls.last.request.headers["x-api-key"] == "KEY"


@respx.mock
async def test_x_api_key_not_sent_when_flag_off() -> None:
    respx.post(GETTOKEN).mock(
        return_value=httpx.Response(200, json={"data": {"token": "t"}})
    )
    private = respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RamzinexClient(_key_config(send_x_api_key=False)) as client:
        await client.get_json("/x", private=True)
    assert "x-api-key" not in private.calls.last.request.headers


@respx.mock
async def test_x_api_key_not_sent_without_api_key() -> None:
    private = respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RamzinexClient(_config("tok")) as client:
        await client.get_json("/x", private=True)
    assert "x-api-key" not in private.calls.last.request.headers


@respx.mock
async def test_login_error_redacts_secret_and_key() -> None:
    respx.post(GETTOKEN).mock(
        return_value=httpx.Response(
            403, json={"error": "secret=SUPERSECRET api_key=MYKEY rejected"}
        )
    )
    async with RamzinexClient(_key_config()) as client:
        with pytest.raises(RamzinexError) as excinfo:
            await client.get_json("/x", private=True)
    text = str(excinfo.value)
    assert "SUPERSECRET" not in text
    assert "MYKEY" not in text
    assert "REDACTED" in text


@respx.mock
async def test_error_redacts_authorization2_and_x_api_key() -> None:
    respx.get(f"{PRIVATE}/x").mock(
        return_value=httpx.Response(
            401,
            json={
                "detail": (
                    "Authorization2=Bearer SECRETTOKEN x-api-key=LEAKEDKEY bad"
                )
            },
        )
    )
    cfg = InstanceConfig(
        public_base_url=PUBLIC,
        private_base_url=PRIVATE,
        api_token="tok",
        api_key="KEY",
    )
    async with RamzinexClient(cfg) as client:
        with pytest.raises(RamzinexError) as excinfo:
            await client.get_json("/x", private=True)
    text = str(excinfo.value)
    assert "SECRETTOKEN" not in text
    assert "LEAKEDKEY" not in text
    assert "REDACTED" in text


@respx.mock
async def test_x_api_key_not_sent_on_public_calls() -> None:
    route = respx.get(f"{PUBLIC}/y").mock(
        return_value=httpx.Response(200, json={})
    )
    cfg = _key_config(send_x_api_key=True)
    async with RamzinexClient(cfg) as client:
        await client.get_json("/y", private=False)
    assert "x-api-key" not in route.calls.last.request.headers
    assert "Authorization2" not in route.calls.last.request.headers
    assert "Authorization" not in route.calls.last.request.headers
