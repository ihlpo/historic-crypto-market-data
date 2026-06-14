# Historic Crypto Market Data

A Python script to pull historical OHLC candlestick data from the [Bybit API](https://bybit-exchange.github.io/docs/v5/intro) and save it as a CSV file.

## Requirements

- Python 3.7+
- [requests](https://pypi.org/project/requests/)

```bash
pip install -r requirements.txt
```

## Usage

```bash
python bybit_ohlc.py
```

Prompts:
- **Category** — `spot`, `linear`, or `inverse`
- **Symbol** — base asset, e.g. `BTC` (USDT pair is appended automatically)
- **Interval** — `1`, `3`, `5`, `15`, `30`, `60`, `120`, `240`, `360`, `720`, `D`, `W`, or `M`
- **Years** — lookback period (default: `5`)
- **Output directory** — where to save the CSV (default: current directory)

Output: `BTCUSDT_60_ohlc_5y_linear.csv`

## Notes

- No API key is required — the endpoint is public.
- Requests are rate-limited to 0.3s between calls with automatic exponential backoff on failures.
- Output CSVs are not tracked by git (see `.gitignore`).
