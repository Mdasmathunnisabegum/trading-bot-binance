"""
Order placement and formatting logic.

This module sits between the CLI and the raw client — it validates inputs,
calls the client, and returns a structured OrderResult for display/logging.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, Optional

from .client import BinanceFuturesClient, BinanceAPIError
from .validators import (
    ValidationError,
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

logger = logging.getLogger("trading_bot.orders")


@dataclass
class OrderResult:
    """Structured representation of a placed order."""

    success: bool
    order_id: Optional[int] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    status: Optional[str] = None
    quantity: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    price: Optional[str] = None
    error_message: Optional[str] = None
    raw_response: Dict[str, Any] = field(default_factory=dict)

    def summary_lines(self) -> list[str]:
        """Return human-readable lines describing the result."""
        if not self.success:
            return [
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
                "  ✗  ORDER FAILED",
                f"  Error: {self.error_message}",
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            ]

        lines = [
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "  ✓  ORDER PLACED SUCCESSFULLY",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            f"  Order ID    : {self.order_id}",
            f"  Symbol      : {self.symbol}",
            f"  Side        : {self.side}",
            f"  Type        : {self.order_type}",
            f"  Status      : {self.status}",
            f"  Quantity    : {self.quantity}",
            f"  Executed    : {self.executed_qty}",
        ]
        if self.avg_price and float(self.avg_price) > 0:
            lines.append(f"  Avg Price   : {self.avg_price}")
        if self.price and float(self.price) > 0:
            lines.append(f"  Limit Price : {self.price}")
        lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        return lines


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
) -> OrderResult:
    """
    Validate inputs, place an order via the client, and return an OrderResult.

    Args:
        client:      Initialised BinanceFuturesClient.
        symbol:      Trading pair string.
        side:        BUY or SELL.
        order_type:  MARKET, LIMIT, or STOP_MARKET.
        quantity:    Order quantity.
        price:       Limit price (required for LIMIT).
        stop_price:  Stop trigger price (required for STOP_MARKET).

    Returns:
        OrderResult describing success or failure.
    """

    # --- Validation ---
    try:
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        order_type = validate_order_type(order_type)
        qty_dec = validate_quantity(quantity)
        price_dec = validate_price(price, order_type)
        stop_dec = validate_stop_price(stop_price, order_type)
    except ValidationError as exc:
        logger.warning("Validation failed: %s", exc)
        return OrderResult(success=False, error_message=str(exc))

    # --- Log request summary ---
    logger.info(
        "Order request | symbol=%s side=%s type=%s qty=%s price=%s stop=%s",
        symbol, side, order_type, qty_dec,
        price_dec if price_dec else "—",
        stop_dec if stop_dec else "—",
    )

    # --- Place order ---
    try:
        response = client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=qty_dec,
            price=price_dec,
            stop_price=stop_dec,
        )
    except BinanceAPIError as exc:
        logger.error("Order placement failed: %s", exc)
        return OrderResult(success=False, error_message=str(exc))

    logger.info("Order response: %s", response)

    result = OrderResult(
        success=True,
        order_id=response.get("orderId"),
        symbol=response.get("symbol"),
        side=response.get("side"),
        order_type=response.get("type"),
        status=response.get("status"),
        quantity=response.get("origQty"),
        executed_qty=response.get("executedQty"),
        avg_price=response.get("avgPrice"),
        price=response.get("price"),
        raw_response=response,
    )

    logger.info(
        "Order result | id=%s status=%s executedQty=%s avgPrice=%s",
        result.order_id, result.status, result.executed_qty, result.avg_price,
    )

    return result
