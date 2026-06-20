from __future__ import annotations

import hashlib
from types import TracebackType
from typing import Any

import httpx

from .config import InstanceConfig
from .guardrails import redact_token

_TOKEN_CACHE: dict[tuple[str, str, str, str], str] = {}


def _clear_token_cache() -> None:
    """Clear the in-memory login-token cache (used by tests)."""
    _TOKEN_CACHE.clear()


class RamzinexError(Exception):
    """Raised when a Ramzinex API request fails.

    Carries the HTTP status code and the parsed/raw error payload (with any
    secret-like values redacted) so tools can surface actionable messages without
    leaking credentials.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        payload: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class RamzinexClient:
    """Thin async wrapper over :class:`httpx.AsyncClient` for one Ramzinex account.

    Routes calls to the public or private base depending on the ``private`` flag,
    obtains/injects the bearer token only on private calls, raises
    :class:`RamzinexError` on any non-2xx response, and never logs or echoes the
    token, secret, or api_key.
    """

    def __init__(self, config: InstanceConfig) -> None:
        self._config = config
        self._public_base = config.public_base_url.rstrip("/")
        self._private_base = config.private_base_url.rstrip("/")
        self._api_version = config.api_version
        self._client = httpx.AsyncClient(
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            timeout=config.timeout,
            verify=config.verify_ssl,
        )

    async def __aenter__(self) -> RamzinexClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the underlying HTTP connection pool."""
        await self._client.aclose()

    @property
    def has_token(self) -> bool:
        """Whether private calls can be authenticated (token or api_key+secret)."""
        return self._config.has_credentials

    @property
    def auth_method(self) -> str:
        """The auth style in use: ``api_token``, ``api_key``, or ``none``."""
        if self._config.api_token:
            return "api_token"
        if self._config.api_key and self._config.secret:
            return "api_key"
        return "none"

    def exchange_path(self, suffix: str) -> str:
        """Build a versioned path: ``/exchange/api/{ver}/exchange/{suffix}``."""
        return f"/exchange/api/{self._api_version}/exchange/{suffix.lstrip('/')}"

    @property
    def prices_path(self) -> str:
        """The simple prices feed path (omits the api_version segment)."""
        return "/exchange/api/exchange/prices"

    def _url(self, path: str, *, private: bool) -> str:
        """Join ``path`` onto the public or private base URL."""
        base = self._private_base if private else self._public_base
        return f"{base}/{path.lstrip('/')}"

    @property
    def _token_cache_key(self) -> tuple[str, str, str, str]:
        secret = self._config.secret or ""
        secret_fingerprint = hashlib.sha256(secret.encode()).hexdigest()
        return (
            self._private_base,
            self._api_version,
            self._config.api_key or "",
            secret_fingerprint,
        )

    async def _bearer_token(self, *, force_refresh: bool = False) -> str | None:
        """Return the bearer token for private calls, logging in if needed.

        Uses ``api_token`` directly when set; otherwise exchanges
        ``api_key``+``secret`` via the getToken endpoint and caches the result
        per instance. ``force_refresh`` re-runs the login (used on a 401).
        """
        if self._config.api_token:
            return self._config.api_token
        if not (self._config.api_key and self._config.secret):
            return None

        key = self._token_cache_key
        if not force_refresh and key in _TOKEN_CACHE:
            return _TOKEN_CACHE[key]

        token = await self._login()
        _TOKEN_CACHE[key] = token
        return token

    async def _login(self) -> str:
        """Exchange api_key + secret for a bearer token via getToken."""
        path = self.exchange_path("auth/api_key/getToken")
        url = self._url(path, private=True)
        body = {"api_key": self._config.api_key, "secret": self._config.secret}
        try:
            response = await self._client.post(url, json=body)
        except httpx.HTTPError as exc:
            raise RamzinexError(
                "Ramzinex login (getToken) request failed: "
                f"{redact_token(str(exc))}"
            ) from exc

        data = self._handle_response(response, "POST", path)
        token = None
        if isinstance(data, dict):
            inner = data.get("data")
            if isinstance(inner, dict):
                token = inner.get("token")
            if token is None:
                token = data.get("token")
        if not isinstance(token, str) or not token:
            raise RamzinexError(
                "Ramzinex login (getToken) did not return a token. "
                "Check api_key/secret.",
                status_code=response.status_code,
            )
        return token

    def _private_headers(self, token: str | None) -> dict[str, str]:
        """Per-request private headers: bearer token (under the configured
        ``auth_header_name``, default ``Authorization2``) plus ``x-api-key``."""
        headers: dict[str, str] = {}
        if token:
            header_name = self._config.auth_header_name or "Authorization2"
            headers[header_name] = f"Bearer {token}"
        if self._config.send_x_api_key and self._config.api_key:
            headers["x-api-key"] = self._config.api_key
        return headers


    async def _request_json(
        self,
        method: str,
        path: str,
        *,
        private: bool,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """Send one request and return parsed JSON / raise :class:`RamzinexError`."""
        if not private:
            return await self._send(
                method, path, private=False, headers={}, json=json, params=params
            )

        if not self._config.has_credentials:
            raise RamzinexError(
                "This endpoint requires authentication, but no credentials are "
                "configured for this Ramzinex instance. Provide an api_token, "
                "or an api_key plus secret, via the RAMZINEX_* / "
                "RAMZINEX__INSTANCES__<NAME>__* environment variables.",
                status_code=None,
            )

        token = await self._bearer_token()
        try:
            return await self._send(
                method,
                path,
                private=True,
                headers=self._private_headers(token),
                json=json,
                params=params,
            )
        except RamzinexError as exc:
            relogin_possible = (
                exc.status_code == 401
                and not self._config.api_token
                and self._config.api_key
                and self._config.secret
            )
            if not relogin_possible:
                raise
            token = await self._bearer_token(force_refresh=True)
            return await self._send(
                method,
                path,
                private=True,
                headers=self._private_headers(token),
                json=json,
                params=params,
            )

    async def _send(
        self,
        method: str,
        path: str,
        *,
        private: bool,
        headers: dict[str, str],
        json: Any,
        params: dict[str, Any] | None,
    ) -> Any:
        """Issue the HTTP request and hand off to :meth:`_handle_response`."""
        url = self._url(path, private=private)
        try:
            response = await self._client.request(
                method, url, json=json, params=params, headers=headers
            )
        except httpx.HTTPError as exc:
            raise RamzinexError(
                f"HTTP request to Ramzinex failed: {redact_token(str(exc))}"
            ) from exc
        return self._handle_response(response, method, path)

    def _handle_response(
        self, response: httpx.Response, method: str, path: str
    ) -> Any:
        """Return parsed JSON for a success, or raise a redacted RamzinexError."""
        if response.is_success:
            if not response.content:
                return None
            try:
                return response.json()
            except ValueError:
                return {"raw": response.text}

        _no_json = object()
        payload: Any = _no_json
        try:
            payload = response.json()
        except ValueError:
            payload = response.text or None

        detail = ""
        if payload is not _no_json and payload is not None:
            detail = f": {redact_token(str(payload))}"
        raise RamzinexError(
            f"Ramzinex API returned HTTP {response.status_code} "
            f"for {method} {path}{detail}",
            status_code=response.status_code,
            payload=None if payload is _no_json else payload,
        )

    async def get_json(
        self,
        path: str,
        *,
        private: bool = False,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """GET ``path`` from the public (default) or private base and parse JSON.

        Set ``private=True`` to route to the authenticated base and attach the
        Bearer token.
        """
        return await self._request_json("GET", path, private=private, params=params)

    async def post_json(
        self,
        path: str,
        *,
        private: bool = False,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """POST to ``path`` on the public/private base and parse the JSON response.

        Set ``private=True`` to route to the authenticated base and attach the
        Bearer token.
        """
        return await self._request_json(
            "POST", path, private=private, json=json, params=params
        )

    async def authenticate(self) -> bool:
        """Force the api_key/secret login flow and cache the token.

        Returns ``True`` when a token is obtained (or one is already
        pre-issued). Raises :class:`RamzinexError` if no credentials are set or
        the login fails. The token value itself is never returned.
        """
        if self._config.api_token:
            return True
        if not (self._config.api_key and self._config.secret):
            raise RamzinexError(
                "Cannot authenticate: configure api_key + secret (or a "
                "pre-issued api_token) for this instance.",
                status_code=None,
            )
        token = await self._bearer_token(force_refresh=True)
        return bool(token)
