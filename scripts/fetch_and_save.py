"""Fetch and save real data for the Şişecam dashboard.

This script uses the helpers in data_fetch.py to download data and
write CSV files to the `data/` directory. It uses yfinance for equity,
FX and gold. If an EVDS API key is present in EVDS_API_KEY it will
attempt to pull TCMB series for policy rate and yields.
"""
import os
from pathlib import Path
import logging
import pandas as pd

from data_fetch import (
    get_price_series, get_realtime_price, get_moving_averages, get_beta,
    get_fx, get_gold_prices, fetch_evds_series, get_quarterly_profit_and_change,
    get_price_to_dividend, compute_price_to_book
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / 'data'
DATA_DIR.mkdir(exist_ok=True)

def save_df(df: pd.DataFrame, name: str):
    path = DATA_DIR / f"{name}.csv"
    if df is None or df.empty:
        logging.warning(f"No data to save for {name}")
        return
    df.to_csv(path)
    """Fetch and save real data for the Şişecam dashboard.

    This script uses the helpers in data_fetch.py to download data and
    write CSV files to the `data/` directory. It uses yfinance for equity,
    FX and gold. If an EVDS API key is present in EVDS_API_KEY it will
    attempt to pull TCMB series for policy rate and yields.
    """
    logging.info(f"Saved {name} -> {path}")

def main():
    ticker = os.getenv('TICKER', 'SISE.IS')
    logging.info('START fetch_and_save.py')
    logging.info('Using ticker=%s', ticker)
    logging.info('Fetching price series for %s', ticker)
    try:
        prices = get_price_series(ticker, period='2y', interval='1d')
        save_df(prices, 'sise_prices')
    except Exception as e:
        logging.error('Failed to fetch prices: %s', e)

    logging.info('Computing moving averages')
    try:
        ma = get_moving_averages(ticker, period='2y', intervals=(20,50,200))
        save_df(ma, 'sise_mas')
    except Exception as e:
        logging.error('MA error: %s', e)

    logging.info('Fetching realtime price & fundamentals')
    try:
        price_now = get_realtime_price(ticker)
        with open(DATA_DIR / 'sise_latest_price.txt', 'w') as f:
            f.write(str(price_now))
    except Exception as e:
        """Fetch and save real data for the Şişecam dashboard.

        This script uses the helpers in data_fetch.py to download data and
        write CSV files to the `data/` directory. It uses yfinance for equity,
        FX and gold. If an EVDS API key is present in EVDS_API_KEY it will
        attempt to pull TCMB series for policy rate and yields.
        """
        import os
        from pathlib import Path
        import logging
        import pandas as pd

        from data_fetch import (
            get_price_series, get_realtime_price, get_moving_averages, get_beta,
            get_fx, get_gold_prices, fetch_evds_series, get_quarterly_profit_and_change,
            get_price_to_dividend, compute_price_to_book
        )

        logging.basicConfig(level=logging.INFO)
        ROOT = Path(__file__).resolve().parents[1]
        DATA_DIR = ROOT / 'data'
        DATA_DIR.mkdir(exist_ok=True)


        def save_df(df: pd.DataFrame, name: str):
            path = DATA_DIR / f"{name}.csv"
            if df is None or df.empty:
                logging.warning(f"No data to save for {name}")
                return
            df.to_csv(path)
            logging.info(f"Saved {name} -> {path}")


        def main():
            ticker = os.getenv('TICKER', 'SISE.IS')
            logging.info('Fetching price series for %s', ticker)
            try:
                prices = get_price_series(ticker, period='2y', interval='1d')
                save_df(prices, 'sise_prices')
            except Exception as e:
                logging.error('Failed to fetch prices: %s', e)

            logging.info('Computing moving averages')
            try:
                ma = get_moving_averages(ticker, period='2y', intervals=(20,50,200))
                save_df(ma, 'sise_mas')
            except Exception as e:
                logging.error('MA error: %s', e)

            logging.info('Fetching realtime price & fundamentals')
            try:
                price_now = get_realtime_price(ticker)
                with open(DATA_DIR / 'sise_latest_price.txt', 'w') as f:
                    f.write(str(price_now))
            except Exception as e:
                logging.error('Latest price error: %s', e)

            logging.info('Computing beta')
            try:
                beta = get_beta(ticker, benchmark='^GSPC', period='2y')
                with open(DATA_DIR / 'sise_beta.txt', 'w') as f:
                    f.write(str(beta))
            except Exception as e:
                logging.error('Beta error: %s', e)

            logging.info('Fetching FX and gold')
            try:
                fx = get_fx('USDTRY=X', period='2y')
                save_df(fx, 'usdtry')
            except Exception as e:
                logging.error('FX error: %s', e)
            try:
                gold = get_gold_prices(period='2y')
                save_df(gold, 'gold_try')
            except Exception as e:
                logging.error('Gold error: %s', e)

            logging.info('Fetching quarterly financials')
            try:
                q = get_quarterly_profit_and_change(ticker)
                save_df(q, 'sise_quarterly')
            except Exception as e:
                logging.error('Quarterly error: %s', e)

            logging.info('Computing valuation ratios')
            try:
                pb = compute_price_to_book(ticker)
                pd_ratio = get_price_to_dividend(ticker)
                with open(DATA_DIR / 'sise_pb.txt', 'w') as f:
                    f.write(str(pb))
                with open(DATA_DIR / 'sise_pd.txt', 'w') as f:
                    f.write(str(pd_ratio))
            except Exception as e:
                logging.error('Valuation error: %s', e)

            # EVDS (TCMB) series - only if key present
            if os.getenv('EVDS_API_KEY'):
                logging.info('EVDS API key found; fetching policy rate and yields')
                try:
                    policy = fetch_evds_series('TP.TMBBPOLICY')
                    save_df(policy, 'policy_rate')
                except Exception as e:
                    logging.error('EVDS policy error: %s', e)
                try:
                    yc = fetch_evds_series('TP.TJBF')
                    save_df(yc, 'yield_benchmark')
                except Exception as e:
                    logging.error('EVDS yield error: %s', e)
            else:
                logging.info('No EVDS_API_KEY found; skipping TCMB data')

            logging.info('Done fetching data')


        if __name__ == '__main__':
            main()
