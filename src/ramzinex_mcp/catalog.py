from __future__ import annotations
from typing import TypedDict

DOCS_BASE_URL = "https://ramzinex.com/exchange/apidocs"
PUBLIC_BASE_URL = "https://publicapi.ramzinex.com"
PRIVATE_BASE_URL = "https://ramzinex.com"


class ToolDoc(TypedDict):
    """Documentation metadata for a single tool."""

    name: str
    method: str
    base: str
    endpoint: str
    summary: str
    persian: str
    auth: bool
    trading: bool
    withdrawal: bool
    account_control: bool
    source: str


SERVICE: dict[str, str] = {
    "name": "Ramzinex",
    "persian_name": "رمزینکس",
    "kind": "cryptocurrency exchange",
    "country": "Iran",
    "website": "https://ramzinex.com",
    "description": (
        "Ramzinex (رمزینکس) is an Iranian cryptocurrency exchange. This MCP "
        "server wraps its public market-data API (pairs, orderbooks, prices, "
        "currencies, networks) and its private account API (orders, funds, "
        "deposits, withdrawals, addresses, rewards/commissions, API-key access "
        "management). Public endpoints need no auth; private endpoints use "
        "either a pre-issued bearer token (api_token) or an api_key+secret pair "
        "exchanged for a token via the getToken login flow, sent as TWO "
        "non-standard headers — 'Authorization2: Bearer <token>' and "
        "'x-api-key: <api_key>' (NOT the standard 'Authorization'). Order "
        "placement/cancellation is gated by a per-instance enable_trading flag, "
        "withdrawals (and deposit-address allocation) by enable_withdrawals, "
        "API-key access management by account_control, and a read_only master "
        "flag forces all three off (all default off). This is an unofficial, "
        "community-built integration."
    ),
    "public_base_url": PUBLIC_BASE_URL,
    "private_base_url": PRIVATE_BASE_URL,
    "docs_url": DOCS_BASE_URL,
    "auth": (
        "Private endpoints require TWO non-standard headers: "
        "Authorization2: Bearer <token> AND x-api-key: <api_key> "
        "(token from a pre-issued api_token, or api_key+secret via getToken)"
    ),
}


def _doc(
    name: str,
    method: str,
    base: str,
    endpoint: str,
    summary: str,
    persian: str,
    *,
    auth: bool = False,
    trading: bool = False,
    withdrawal: bool = False,
    account_control: bool = False,
    source: str = "postman",
) -> ToolDoc:
    return {
        "name": name,
        "method": method,
        "base": base,
        "endpoint": endpoint,
        "summary": summary,
        "persian": persian,
        "auth": auth,
        "trading": trading,
        "withdrawal": withdrawal,
        "account_control": account_control,
        "source": source,
    }


_PUB = "public"
_PRV = "private"

TOOLS: list[ToolDoc] = [
    _doc(
        "ramzinex_get_pairs",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/pairs",
        "List all market pairs with 24h financials.",
        "فهرست بازارها و آمار ۲۴ ساعته",
    ),
    _doc(
        "ramzinex_get_pair",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/pairs/{pair_id}",
        "Get a single market pair by id.",
        "مشخصات یک بازار",
    ),
    _doc(
        "ramzinex_get_orderbook",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/orderbooks/{pair_id}/buys_sells",
        "Get the buy/sell orderbook for a pair.",
        "دفتر سفارش‌های یک بازار",
    ),
    _doc(
        "ramzinex_get_all_orderbooks",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/orderbooks/buys_sells",
        "Get orderbooks for all pairs.",
        "دفتر سفارش‌های همه بازارها",
    ),
    _doc(
        "ramzinex_get_orderbook_buys",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/orderbooks/{pair_id}/buys",
        "Get only the BUY side of a pair's orderbook.",
        "سمت خرید دفتر سفارش‌ها",
    ),
    _doc(
        "ramzinex_get_orderbook_sells",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/orderbooks/{pair_id}/sells",
        "Get only the SELL side of a pair's orderbook.",
        "سمت فروش دفتر سفارش‌ها",
    ),
    _doc(
        "ramzinex_get_market_buy_price",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/orderbooks/{pair_id}/market_buy_price",
        "Estimate buy price for a given quote amount (amount2).",
        "برآورد قیمت خرید برای مبلغ مشخص",
    ),
    _doc(
        "ramzinex_get_market_sell_price",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/orderbooks/{pair_id}/market_sell_price",
        "Estimate sell price for a given base amount.",
        "برآورد قیمت فروش برای مقدار مشخص",
    ),
    _doc(
        "ramzinex_get_prices",
        "GET",
        _PUB,
        "/exchange/api/exchange/prices",
        "Get the simple prices feed.",
        "خوراک قیمت‌ها",
    ),
    _doc(
        "ramzinex_get_currencies",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/currencies",
        "List supported currencies.",
        "فهرست ارزها",
    ),
    _doc(
        "ramzinex_get_networks",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/networks",
        "List deposit/withdraw networks (optionally filtered).",
        "شبکه‌های واریز و برداشت",
    ),
    _doc(
        "ramzinex_authenticate",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/auth/api_key/getToken",
        "Run the api_key+secret login flow and cache a bearer token (never "
        "returns the token).",
        "احراز هویت و دریافت توکن",
        auth=True,
    ),
    _doc(
        "ramzinex_edit_general_access",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/auth/api_key/editGeneralAccess",
        "Update account-wide API-key general access (gated by account_control).",
        "ویرایش دسترسی عمومی کلید API",
        auth=True,
        account_control=True,
    ),
    _doc(
        "ramzinex_edit_private_access",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/auth/api_key/editPrivateAccess",
        "Update per-key API access permissions (gated by account_control).",
        "ویرایش دسترسی اختصاصی کلید API",
        auth=True,
        account_control=True,
    ),
    _doc(
        "ramzinex_get_orders",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/orders2",
        "List my orders (filterable, paginated).",
        "فهرست سفارش‌های من",
        auth=True,
    ),
    _doc(
        "ramzinex_get_order",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/orders2/{order_id}",
        "Get one of my orders by id.",
        "مشخصات یک سفارش",
        auth=True,
    ),
    _doc(
        "ramzinex_place_limit_order",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/orders/limit",
        "Place a LIMIT order (REAL trade; gated by enable_trading).",
        "ثبت سفارش محدود",
        auth=True,
        trading=True,
    ),
    _doc(
        "ramzinex_place_market_order",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/orders/market",
        "Place a MARKET order (REAL trade; gated by enable_trading).",
        "ثبت سفارش بازار",
        auth=True,
        trading=True,
    ),
    _doc(
        "ramzinex_cancel_order",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/orders/{order_id}/cancel",
        "Cancel one of my orders (gated by enable_trading).",
        "لغو سفارش",
        auth=True,
        trading=True,
    ),
    _doc(
        "ramzinex_get_turnover",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/orders/turnover",
        "Get my trading turnover over a number of days.",
        "گردش معاملاتی",
        auth=True,
    ),
    _doc(
        "ramzinex_get_funds",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/details",
        "Get full balance details for all currencies.",
        "جزئیات دارایی‌ها",
        auth=True,
    ),
    _doc(
        "ramzinex_get_currency_fund",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/details/currency/{currency_id}",
        "Get balance details for one currency.",
        "جزئیات دارایی یک ارز",
        auth=True,
    ),
    _doc(
        "ramzinex_get_balance_summary",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/summaryDesktop",
        "Get the balance summary.",
        "خلاصه دارایی",
        auth=True,
    ),
    _doc(
        "ramzinex_get_total_balance",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/total/currency/{currency_id}",
        "Get total balance for one currency.",
        "موجودی کل یک ارز",
        auth=True,
    ),
    _doc(
        "ramzinex_get_available_balance",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/available/currency/{currency_id}",
        "Get available (free) balance for one currency.",
        "موجودی در دسترس یک ارز",
        auth=True,
    ),
    _doc(
        "ramzinex_get_in_orders_balance",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/in_orders/currency/{currency_id}",
        "Get in-orders (locked) balance for one currency.",
        "موجودی درگیر در سفارش‌ها",
        auth=True,
    ),
    _doc(
        "ramzinex_get_rial_equivalent",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/rial_equivalent",
        "Get total account value in Iranian Rial.",
        "ارزش کل دارایی به ریال",
        auth=True,
    ),
    _doc(
        "ramzinex_get_usdt_equivalent",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/usdt_equivalent",
        "Get total account value in USDT.",
        "ارزش کل دارایی به تتر",
        auth=True,
    ),
    _doc(
        "ramzinex_refresh_funds",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/refresh",
        "Refresh / recompute balances.",
        "به‌روزرسانی دارایی‌ها",
        auth=True,
    ),
    _doc(
        "ramzinex_get_addresses",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/addresses",
        "Get my wallet addresses for the given networks.",
        "آدرس‌های کیف پول",
        auth=True,
    ),
    _doc(
        "ramzinex_allocate_address",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/addresses/generate",
        "Allocate/generate a deposit address for the wallet "
        "(best-effort path — confirm against the Ramzinex panel/Postman; "
        "gated by enable_withdrawals).",
        "تخصیص آدرس به کیف پول کاربر",
        auth=True,
        withdrawal=True,
        source="best-effort",
    ),
    _doc(
        "ramzinex_get_deposits",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/deposits",
        "List my deposits (paginated).",
        "فهرست واریزها",
        auth=True,
    ),
    _doc(
        "ramzinex_get_currency_deposits",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/deposits/currency/{currency_id}",
        "List my deposits for one currency (paginated).",
        "واریزهای یک ارز",
        auth=True,
    ),
    _doc(
        "ramzinex_get_deposit",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/deposits/{deposit_id}",
        "Get one deposit by id.",
        "مشخصات یک واریز",
        auth=True,
    ),
    _doc(
        "ramzinex_refresh_deposits",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/deposits/refresh/currency/{currency_id}",
        "Refresh/re-scan deposits for one currency (no funds moved).",
        "به‌روزرسانی واریزهای یک ارز",
        auth=True,
    ),
    _doc(
        "ramzinex_get_withdraws",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/withdraws",
        "List my withdrawals (paginated).",
        "فهرست برداشت‌ها",
        auth=True,
    ),
    _doc(
        "ramzinex_get_currency_withdraws",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/withdraws/currency/{currency_id}",
        "List my withdrawals for one currency.",
        "برداشت‌های یک ارز",
        auth=True,
    ),
    _doc(
        "ramzinex_get_withdraw",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/withdraws/{withdraw_id}",
        "Get one withdrawal by id.",
        "مشخصات یک برداشت",
        auth=True,
    ),
    _doc(
        "ramzinex_submit_withdraw",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/withdraws/currency/{currency_id}",
        "Submit a withdrawal (REAL funds; gated by enable_withdrawals).",
        "ثبت درخواست برداشت",
        auth=True,
        withdrawal=True,
    ),
    _doc(
        "ramzinex_confirm_withdraw",
        "POST",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/funds/withdraws/{withdraw_id}/verify",
        "Confirm a withdrawal with 2FA codes (REAL funds; gated by "
        "enable_withdrawals).",
        "تأیید برداشت با کد",
        auth=True,
        withdrawal=True,
    ),
    _doc(
        "ramzinex_get_rewards",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/rewards",
        "List reward / cashback entries (best-effort path — confirm against "
        "the Ramzinex panel/Postman).",
        "فهرست پاداش‌ها",
        auth=True,
        source="best-effort",
    ),
    _doc(
        "ramzinex_get_commissions",
        "GET",
        _PRV,
        "/exchange/api/v1.0/exchange/users/me/commissions",
        "List commission / fee history (best-effort path — confirm against "
        "the Ramzinex panel/Postman).",
        "تاریخچه کمیسیون‌ها",
        auth=True,
        source="best-effort",
    ),
    _doc(
        "healthcheck",
        "GET",
        _PUB,
        "/exchange/api/v1.0/exchange/pairs",
        "Check Ramzinex reachability via a lightweight public endpoint.",
        "بررسی در دسترس بودن",
    ),
    _doc(
        "list_instances",
        "-",
        "local",
        "(local)",
        "List configured instances (names, base URLs, api_version, "
        "auth_header_name, credentials-configured flag, enable_trading, "
        "enable_withdrawals, account_control, read_only) — never credential "
        "values.",
        "فهرست نمونه‌های پیکربندی‌شده",
    ),
    _doc(
        "ramzinex_docs",
        "-",
        "local",
        "(local)",
        "Return offline docs about Ramzinex and these tools.",
        "راهنمای ابزارها",
    ),
]


def tool_by_name(name: str) -> ToolDoc | None:
    """Return the :class:`ToolDoc` for ``name`` or ``None`` if unknown."""
    for tool in TOOLS:
        if tool["name"] == name:
            return tool
    return None
