import os
import requests
import time
import csv
from datetime import datetime, timedelta

VALID_INTERVALS = {'1', '3', '5', '15', '30', '60', '120', '240', '360', '720', 'D', 'W', 'M'}
VALID_CATEGORIES = {'spot', 'linear', 'inverse'}


def get_with_retry(session, url, params, max_retries=5):
    for attempt in range(max_retries):
        try:
            response = session.get(url, params=params, timeout=10)
            if response.status_code == 429:
                wait = 2 ** attempt
                print(f"\nRate limited. Retrying in {wait}s...")
                time.sleep(wait)
                continue
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                raise
            time.sleep(2 ** attempt)
    raise requests.exceptions.RetryError(f"Max retries ({max_retries}) exceeded")


def get_bybit_ohlc(category, symbol, interval, years=5, output_dir="."):
    if category not in VALID_CATEGORIES:
        raise ValueError(f"Invalid category '{category}'. Must be one of {VALID_CATEGORIES}")
    if interval not in VALID_INTERVALS:
        raise ValueError(f"Invalid interval '{interval}'. Must be one of {VALID_INTERVALS}")

    url = "https://api.bybit.com/v5/market/kline"
    params = {
        'category': category,
        'symbol': symbol,
        'interval': interval,
    }

    start_ts = int((datetime.now() - timedelta(days=years * 365)).timestamp() * 1000)

    all_kline_data = []
    current_end_ts = None

    print(f"Fetching {years} years of data for {symbol} with interval {interval}. This may take a while...")

    session = requests.Session()
    while True:
        try:
            request_params = params.copy()
            request_params['limit'] = 1000
            if current_end_ts:
                request_params['end'] = current_end_ts

            data = get_with_retry(session, url, request_params)

            if data.get('retCode') == 0 and data.get('result'):
                kline_list = data['result'].get('list', [])
                if not kline_list:
                    break

                all_kline_data.extend(kline_list)

                oldest_ts_in_batch = int(kline_list[-1][0])
                oldest_date = time.strftime('%Y-%m-%d', time.gmtime(oldest_ts_in_batch / 1000))
                print(f"Fetched back to: {oldest_date} ({len(all_kline_data)} candles so far)", end="\r")

                if oldest_ts_in_batch < start_ts:
                    break  # We have fetched past our target window

                current_end_ts = oldest_ts_in_batch - 1

                time.sleep(0.3)
            else:
                print(f"\nAPI Error: {data.get('retMsg', 'Unknown error')}")
                break

        except requests.exceptions.RequestException as e:
            print(f"\nAn error occurred: {e}")
            break

    print()  # newline past progress indicator

    if not all_kline_data:
        print("No data was fetched.")
        return

    # Deduplicate and filter to requested window
    final_kline_list = {
        item[0]: item for item in all_kline_data if int(item[0]) >= start_ts
    }

    csv_filename = os.path.join(output_dir, f'{symbol}_{interval}_ohlc_{years}y_{category}.csv')

    with open(csv_filename, 'w', newline='') as csvfile:
        csv_writer = csv.writer(csvfile)
        csv_writer.writerow(['Date', 'Open', 'High', 'Low', 'Close', 'Volume'])

        for timestamp in sorted(final_kline_list.keys(), key=int):
            item = final_kline_list[timestamp]
            timestamp_ms = int(item[0])
            date_str = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(timestamp_ms / 1000))
            csv_writer.writerow([
                date_str,
                float(item[1]),
                float(item[2]),
                float(item[3]),
                float(item[4]),
                float(item[5]),
            ])

    print(f"Successfully fetched {len(final_kline_list)} OHLC data points and saved to {csv_filename}")


if __name__ == "__main__":
    category = input("Enter category (spot, linear, inverse): ").lower()
    symbol_base = input("Enter symbol (e.g., BTC): ").upper()
    symbol = f"{symbol_base}USDT"
    interval = input("Enter interval (e.g., 60 for 1h, D for daily): ")
    years = int(input("Enter number of years to fetch [5]: ") or "5")
    output_dir = input("Enter output directory [current]: ").strip() or "."
    get_bybit_ohlc(category, symbol, interval, years=years, output_dir=output_dir)
