# Binance Futures Testnet Trading Bot

A structured, clean, and highly robust Python CLI trading application to interact with the Binance Futures Testnet (USDT-M). It supports placing `MARKET`, `LIMIT`, and `STOP_MARKET` orders with strict input validation, automatic server time synchronization, and detailed execution logging.

---

## Features
- **Direct REST Integration**: Communicates with Binance Futures Testnet via direct HTTP `requests` without heavy or version-locked wrapper libraries.
- **HMAC-SHA256 Signatures**: Secure signature generation for authorized endpoints.
- **Time Off-Set Synchronization**: Automatically fetches server time on initialization and applies an offset, preventing signature errors due to local system clock drift (`error -1021`).
- **Interactive Wizard (Bonus)**: Guides the user step-by-step to input trades, fetches real-time Mark Prices, and asks for confirmation before executing.
- **Input Validation**: Strict type, shape, and value constraint checking for all parameters before network requests are dispatched.
- **Visual Console Layout**: Premium terminal styling using the `rich` library.
- **Structured Logger**: Detailed file logging of all outgoing requests, incoming payloads, network errors, and API exception codes.

---

## Directory Structure

```text
Python Developer Task/
│
├── bot/
│   ├── __init__.py
│   ├── client.py          # Custom REST API Client with HMAC-SHA256 signing
│   ├── orders.py          # High-level trading service layer
│   ├── validators.py      # Input constraint checking & custom validation exceptions
│   └── logging_config.py  # Logger writing detailed debugs to logs/trading_bot.log
│
├── tests/
│   ├── __init__.py
│   └── test_validators.py # Validator test suite
│
├── logs/
│   └── trading_bot.log    # File output containing execution history
│
├── cli.py                 # Click & Rich CLI Entry point (interactive + argument modes)
├── .env.example           # Environment template file
├── .env                   # Local configuration keys (excluded from git)
├── requirements.txt       # Python package dependencies
└── README.md              # Documentation
```

---

## Installation & Setup

1. **Clone or Download** the project repository.
2. **Install Dependencies**:
   Ensure you have Python 3.8+ installed, then run:
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure API Keys**:
   - Create a Binance Futures Testnet Account and generate an API key and secret.
   - Copy `.env.example` to a new file named `.env`:
     ```bash
     cp .env.example .env
     ```
   - Open `.env` and fill in your keys:
     ```env
     BINANCE_API_KEY=your_actual_testnet_api_key_here
     BINANCE_API_SECRET=your_actual_testnet_api_secret_here
     ```

---

## Usage Examples

### 1. Interactive Mode (Default)
Run the application without subcommands to open a step-by-step trading wizard:
```bash
python cli.py
```
This wizard will:
1. Ask for a trading pair (e.g. `BTCUSDT`).
2. Query and display the live ticker price.
3. Guide you through selecting a side (`BUY` / `SELL`), type (`MARKET` / `LIMIT` / `STOP_MARKET`), quantity, and prices.
4. Prompt for confirmation before submitting the order.

---

### 2. Parameter-Driven Commands
For automation or quick placement, specify order arguments directly:

#### Place a MARKET BUY Order:
```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

#### Place a LIMIT SELL Order:
```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000
```

#### Place a STOP_MARKET Order (Bonus):
```bash
python cli.py place --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 85000
```

---

### 3. Check Account Balance and Open Positions
View your wallet assets and active position information in formatted tables:
```bash
python cli.py info
```

---

## Running Unit Tests
A suite of 12 unit tests has been provided to test constraints on symbols, order sizes, and price boundaries. Run them using python's built-in `unittest` module:
```bash
python -m unittest tests/test_validators.py
```

---

## Assumptions & Design Choices
1. **Direct REST calls**: Used `requests` for full control over HTTP transactions, response payloads, signature computations, and logging.
2. **Testnet URL**: Base URL is fixed to `https://testnet.binancefuture.com` to guarantee safety (no real assets are traded).
3. **Time Sync**: Local system time is verified against `/fapi/v1/time` to compute clock offset dynamically.
4. **Encoding Safety**: Configures stdout/stderr to UTF-8 on Windows and defaults to standard characters to prevent encoding failures on legacy Windows command prompts.
