#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples
--------------
# Market BUY
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

# Stop-Market BUY
python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 65000

# Account info
python cli.py account

Environment variables (required):
  BINANCE_API_KEY     – your testnet API key
  BINANCE_API_SECRET  – your testnet API secret
"""

from __future__ import annotations

import os
import sys

import click

from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.logging_config import setup_logging
from bot.orders import place_order


# ---------------------------------------------------------------------------
# Shared setup
# ---------------------------------------------------------------------------

def _make_client() -> BinanceFuturesClient:
    """Read credentials from env and build a client, or exit with a clear error."""
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        click.secho(
            "ERROR: BINANCE_API_KEY and BINANCE_API_SECRET must be set as environment variables.",
            fg="red",
            err=True,
        )
        sys.exit(1)

    return BinanceFuturesClient(api_key=api_key, api_secret=api_secret)


# ---------------------------------------------------------------------------
# CLI group
# ---------------------------------------------------------------------------

@click.group()
@click.option("--log-dir", default="logs", show_default=True, help="Directory for log files.")
@click.pass_context
def cli(ctx: click.Context, log_dir: str) -> None:
    """Binance Futures Testnet Trading Bot — place orders from the command line."""
    ctx.ensure_object(dict)
    logger = setup_logging(log_dir)
    ctx.obj["logger"] = logger


# ---------------------------------------------------------------------------
# place-order command
# ---------------------------------------------------------------------------

@cli.command("place-order")
@click.option("--symbol",     required=True,               help="Trading pair, e.g. BTCUSDT")
@click.option("--side",       required=True,               type=click.Choice(["BUY", "SELL"], case_sensitive=False), help="Order side")
@click.option("--type",       "order_type", required=True, type=click.Choice(["MARKET", "LIMIT", "STOP_MARKET"], case_sensitive=False), help="Order type")
@click.option("--quantity",   required=True,  type=float,  help="Order quantity in base asset")
@click.option("--price",      default=None,   type=float,  help="Limit price (required for LIMIT orders)")
@click.option("--stop-price", default=None,   type=float,  help="Stop trigger price (required for STOP_MARKET orders)")
@click.pass_context
def place_order_cmd(
    ctx: click.Context,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
    stop_price: float | None,
) -> None:
    """Place a MARKET, LIMIT, or STOP_MARKET order on Binance Futures Testnet."""

    client = _make_client()

    # Print request summary
    click.echo()
    click.secho("─── ORDER REQUEST ───────────────────────────", bold=True)
    click.echo(f"  Symbol     : {symbol.upper()}")
    click.echo(f"  Side       : {side.upper()}")
    click.echo(f"  Type       : {order_type.upper()}")
    click.echo(f"  Quantity   : {quantity}")
    if price is not None:
        click.echo(f"  Price      : {price}")
    if stop_price is not None:
        click.echo(f"  Stop Price : {stop_price}")
    click.echo()

    result = place_order(
        client=client,
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )

    for line in result.summary_lines():
        if "✓" in line:
            click.secho(line, fg="green", bold=True)
        elif "✗" in line or "Error" in line:
            click.secho(line, fg="red")
        else:
            click.echo(line)

    click.echo()
    sys.exit(0 if result.success else 1)


# ---------------------------------------------------------------------------
# account command
# ---------------------------------------------------------------------------

@cli.command("account")
@click.pass_context
def account_cmd(ctx: click.Context) -> None:
    """Display futures account balances and open positions."""
    client = _make_client()

    try:
        data = client.get_account()
    except BinanceAPIError as exc:
        click.secho(f"ERROR: {exc}", fg="red", err=True)
        sys.exit(1)

    click.secho("\n─── ACCOUNT SUMMARY ─────────────────────────", bold=True)

    assets = [a for a in data.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    if assets:
        click.secho("  Balances:", bold=True)
        for asset in assets:
            click.echo(
                f"    {asset['asset']:<8}  wallet={asset['walletBalance']:>16}  "
                f"available={asset['availableBalance']:>16}"
            )
    else:
        click.echo("  No non-zero balances found.")

    positions = [p for p in data.get("positions", []) if float(p.get("positionAmt", 0)) != 0]
    if positions:
        click.secho("\n  Open Positions:", bold=True)
        for pos in positions:
            click.echo(
                f"    {pos['symbol']:<12}  amt={pos['positionAmt']:>12}  "
                f"entry={pos['entryPrice']:>12}  pnl={pos['unrealizedProfit']:>14}"
            )
    else:
        click.echo("\n  No open positions.")

    click.echo()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    cli()
