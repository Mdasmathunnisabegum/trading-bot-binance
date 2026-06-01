"""
Binance Futures Testnet REST client.

Wraps raw HTTP calls so the rest of the codebase never touches requests directly.
All methods raise BinanceAPIError on non-2xx responses or network failures.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from decimal import Decimal
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW = 5000  # ms


class BinanceAPIError(Exception):
    """Raised when Binance returns an error or the network fails."""

    def __init__(self, message: str, code: Optional[int] = None, response: Optional[Dict] = None):
        super().__init__(message)
        self.code = code
        self.response = response


class BinanceFuturesClient:
    """Minimal Binance USDT-M Futures client for the testnet."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.info("BinanceFuturesClient initialised. Base URL: %s", self.base_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Append HMAC-SHA256 signature to params dict."""
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request and return the parsed JSON body.

        Raises:
            BinanceAPIError: on any non-2xx status or network error.
        """
        url = f"{self.base_url}{path}"
        params = params or {}

        if signed:
            params["timestamp"] = self._timestamp()
            params["recvWindow"] = RECV_WINDOW
            params = self._sign(params)

        logger.debug("REQUEST  %s %s  params=%s", method.upper(), path, {k: v for k, v in params.items() if k != "signature"})

        try:
            if method.upper() == "GET":
                resp = self._session.get(url, params=params, timeout=10)
            else:
                resp = self._session.post(url, data=params, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise BinanceAPIError(f"Network connection error: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise BinanceAPIError(f"Request timed out: {exc}") from exc

        logger.debug("RESPONSE %s %s  status=%s  body=%s", method.upper(), path, resp.status_code, resp.text[:500])

        try:
            data = resp.json()
        except ValueError:
            raise BinanceAPIError(f"Non-JSON response (HTTP {resp.status_code}): {resp.text[:200]}")

        if not resp.ok:
            code = data.get("code")
            msg = data.get("msg", resp.text)
            logger.error("Binance API error  code=%s  msg=%s", code, msg)
            raise BinanceAPIError(f"Binance API error [{code}]: {msg}", code=code, response=data)

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_exchange_info(self) -> Dict[str, Any]:
        """Return exchange info (symbols, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """
        Place a futures order.

        Args:
            symbol:        Trading pair (e.g. BTCUSDT).
            side:          BUY or SELL.
            order_type:    MARKET, LIMIT, or STOP_MARKET.
            quantity:      Order size.
            price:         Required for LIMIT orders.
            stop_price:    Required for STOP_MARKET orders.
            time_in_force: GTC / IOC / FOK (ignored for MARKET).

        Returns:
            Parsed JSON response from Binance.
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }

        if order_type == "LIMIT":
            params["price"] = str(price)
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            params["stopPrice"] = str(stop_price)

        logger.info(
            "Placing %s %s order | symbol=%s qty=%s price=%s",
            side, order_type, symbol, quantity, price or stop_price or "N/A",
        )
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Fetch details of an existing order."""
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order."""
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def get_account(self) -> Dict[str, Any]:
        """Return account information including balances and positions."""
        return self._request("GET", "/fapi/v2/account", signed=True)
