# Binance Futures Testnet Trading Bot

A clean, structured Python CLI application for placing orders on the **Binance USDT-M Futures Testnet**.

---

## Features

- **Order types**: MARKET, LIMIT, STOP_MARKET (bonus)
- **Sides**: BUY and SELL
- CLI-driven via `argparse`-style commands (powered by [Click](https://click.palletsprojects.com/))
- Structured project layout with separated client, order, and validation layers
- Structured logging to a dated file under `logs/` (DEBUG detail) + concise console output (INFO)
- Full exception handling: validation errors, API errors, network failures

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py         # Binance REST client (signing, requests, error handling)
│   ├── orders.py         # Order placement logic + OrderResult dataclass
│   ├── validators.py     # Input validation with clear error messages
│   └── logging_config.py # File + console logging setup
├── cli.py                # CLI entry point (Click commands)
├── logs/                 # Auto-created; dated log files written here
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Get Testnet Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Navigate to **API Key** → generate a key pair
4. Copy the API Key and Secret

### 2. Clone / Download the Project

```bash
git clone <repo-url>
cd trading_bot
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

Requirements: Python 3.8+

### 4. Set Environment Variables

**Linux / macOS:**
```bash
export BINANCE_API_KEY="your_testnet_api_key_here"
export BINANCE_API_SECRET="your_testnet_api_secret_here"
```

**Windows (PowerShell):**
```powershell
$env:BINANCE_API_KEY = "your_testnet_api_key_here"
$env:BINANCE_API_SECRET = "your_testnet_api_secret_here"
```

Alternatively, create a `.env` file and load it:
```
BINANCE_API_KEY=your_key
BINANCE_API_SECRET=your_secret
```
```bash
export $(cat .env | xargs)
```

---

## How to Run

### Place a MARKET order

```bash
# BUY 0.001 BTC at market price
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.001 BTC at market price
python cli.py place-order --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### Place a LIMIT order

```bash
# BUY 0.001 BTC at limit price 60000
python cli.py place-order --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 60000

# SELL 0.001 BTC at limit price 70000
python cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000
```

### Place a STOP_MARKET order (bonus order type)

```bash
# Trigger a SELL when BTC drops below 62000
python cli.py place-order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 62000
```

### View account balances and positions

```bash
python cli.py account
```

### Help

```bash
python cli.py --help
python cli.py place-order --help
```

---

## Example Output

```
─── ORDER REQUEST ───────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✓  ORDER PLACED SUCCESSFULLY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Order ID    : 4571823456
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Status      : FILLED
  Quantity    : 0.001
  Executed    : 0.001
  Avg Price   : 67842.30
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log`.

- **DEBUG** (file only): full request params (excluding signature), raw response bodies
- **INFO** (file + console): order summaries, placed/failed results
- **WARNING**: validation issues
- **ERROR**: API errors, network failures

---

## Assumptions

1. The bot targets the **USDT-M Futures Testnet** only (`https://testnet.binancefuture.com`). To switch to mainnet, change `BASE_URL` in `bot/client.py`.
2. Credentials are provided as environment variables (not hardcoded or in files) for security.
3. LIMIT orders default to `timeInForce=GTC` (Good Till Cancelled).
4. Quantity precision must satisfy the symbol's LOT_SIZE filter on Binance — use standard values like `0.001` for BTCUSDT.
5. Python 3.8 or higher is required.
