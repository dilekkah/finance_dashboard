import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import requests

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

if load_dotenv is not None:
    load_dotenv()


def _clean_env_value(name: str) -> str | None:
    value = os.getenv(name)
    if not value or value.startswith('your_'):
        return None
    return value


def get_yfinance_api_key() -> str | None:
    """Return the optional Yahoo/yfinance API key from the environment.

    The yfinance package itself does not require or accept an API key for
    yf.Ticker calls. This value is loaded for projects that also use a paid
    Yahoo Finance provider alongside yfinance.
    """
    return _clean_env_value('YFINANCE_API_KEY') or _clean_env_value('YAHOO_FINANCE_API_KEY')


def get_yfinance_ticker(ticker: str):
    return yf.Ticker(ticker)


def fetch_price_history(ticker: str, period: str = '1y', interval: str = '1d') -> pd.DataFrame:
    """Fetch historical price data for a ticker using yfinance.

    Returns a DataFrame with Date as index and OHLCV columns.
    """
    tk = get_yfinance_ticker(ticker)
    df = tk.history(period=period, interval=interval)
    if df.empty:
        raise ValueError(f"No data returned for {ticker}")
    df.index = pd.to_datetime(df.index)
    return df

def latest_price(ticker: str) -> float:
    tk = get_yfinance_ticker(ticker)
    info = tk.history(period='2d')
    if info.empty:
        raise ValueError(f"No recent price for {ticker}")
    return float(info['Close'].iloc[-1])

def moving_averages(df: pd.DataFrame, windows=(20,50,200)) -> pd.DataFrame:
    out = df.copy()
    for w in windows:
        out[f'ma_{w}'] = out['Close'].rolling(window=w).mean()
    return out

def compute_beta(ticker: str, benchmark: str = '^XU100', period: str = '2y') -> float:
    # Fetch daily returns, with fallbacks for benchmark symbol if needed
    tdf = fetch_price_history(ticker, period=period, interval='1d')
    # Try given benchmark, otherwise try common alternatives, otherwise fallback to S&P500
    bench_candidates = [benchmark]
    if benchmark not in bench_candidates:
        bench_candidates.append(benchmark)
    bench_candidates.extend(['XU100.IS', 'XU100', '^XU100', '^GSPC'])
    bdf = pd.DataFrame()
    for bc in bench_candidates:
        try:
            bdf = fetch_price_history(bc, period=period, interval='1d')
            if not bdf.empty:
                break
        except Exception:
            bdf = pd.DataFrame()
            continue
    # Align
    df = pd.DataFrame()
    if not tdf.empty and not bdf.empty:
        df = pd.DataFrame({'stock': tdf['Close'], 'bench': bdf['Close']}).dropna()
    if df.empty:
        # Return NaN rather than raising to keep downstream apps stable
        return float('nan')
    ret = df.pct_change().dropna()
    cov = ret['stock'].cov(ret['bench'])
    var = ret['bench'].var()
    if var == 0 or pd.isna(var):
        return float('nan')
    beta = cov / var
    return float(beta)

def compute_rolling_stats(df: pd.DataFrame, window: int = 30) -> pd.DataFrame:
    out = df.copy()
    out['return_1d'] = out['Close'].pct_change()
    out['vol_30d'] = out['return_1d'].rolling(window=window).std() * np.sqrt(252)
    return out

def fetch_pe_ratio(ticker: str) -> float:
    tk = get_yfinance_ticker(ticker)
    info = tk.info
    pe = info.get('trailingPE') or info.get('forwardPE')
    if pe is None:
        return float('nan')
    return float(pe)

def fetch_fx(pair: str = 'USDTRY=X', period: str = '1y', interval: str = '1d') -> pd.DataFrame:
    """Fetch FX series (e.g., USDTRY=X)"""
    return fetch_price_history(pair, period=period, interval=interval)

def fetch_gold_try(period: str = '1y', interval: str = '1d') -> pd.DataFrame:
    """Compute gold price in TRY by fetching XAUUSD and USDTRY and multiplying.

    Uses XAUUSD and USDTRY=X symbols from yfinance.
    """
    # Try several common gold symbols on Yahoo Finance
    xau_candidates = ['XAUUSD', 'XAUUSD=X', 'GC=F']
    xau = pd.DataFrame()
    for sym in xau_candidates:
        try:
            tmp = fetch_price_history(sym, period=period, interval=interval)[['Close']].rename(columns={'Close':'XAUUSD'})
            if not tmp.empty:
                xau = tmp
                break
        except Exception:
            continue
    usdtry = fetch_price_history('USDTRY=X', period=period, interval=interval)[['Close']].rename(columns={'Close':'USDTRY'})
    df = xau.join(usdtry, how='inner')
    if xau.empty or usdtry.empty:
        raise ValueError('Could not fetch gold or USD/TRY series')
    df['GOLD_TRY'] = df['XAUUSD'] * df['USDTRY']
    return df

def fetch_quarterly_financials(ticker: str):
    """Fetch quarterly financials (income statement) using yfinance.

    Returns a DataFrame or None if not available.
    """
    tk = get_yfinance_ticker(ticker)
    try:
        q = tk.quarterly_financials
        if q is None or q.empty:
            return None
        # transpose for easier reading (rows = periods)
        return q.T
    except Exception:
        return None

def load_sector_indicator(path: str = None) -> pd.DataFrame:
    """Load a sector indicator CSV if provided. Placeholder for sector-level data.

    If no path given, returns empty DataFrame.
    """
    if not path:
        return pd.DataFrame()
    return pd.read_csv(path, parse_dates=True)


def compute_quarterly_profit_changes(ticker: str):
    """Compute quarterly net income (or net profit) and percent change between quarters.

    Uses yfinance quarterly_financials if available. Returns DataFrame with columns
    ['netIncome', 'pct_change_q'] or None.
    """
    q = fetch_quarterly_financials(ticker)
    if q is None:
        return None
    # common net income fields vary; try common names
    candidates = [c for c in q.columns if 'net' in c.lower() and 'income' in c.lower()]
    if not candidates:
        # try Profit (Loss) for period
        candidates = [c for c in q.columns if 'profit' in c.lower() and 'period' in c.lower()]
    if not candidates:
        return None
    col = candidates[0]
    out = q[[col]].rename(columns={col: 'netIncome'})
    out['pct_change_q'] = out['netIncome'].pct_change()
    return out

def compute_price_to_book(ticker: str) -> float:
    """Attempt to compute P/B using yfinance info (price/book).

    Returns NaN if not available.
    """
    tk = get_yfinance_ticker(ticker)
    info = tk.info
    pb = info.get('priceToBook') or info.get('bookValue')
    if pb is None:
        return float('nan')
    # If 'priceToBook' present return it; if only bookValue present, compute using latest price
    if 'priceToBook' in info and info.get('priceToBook'):
        return float(info.get('priceToBook'))
    # fallback to compute: price / bookValue
    try:
        price = latest_price(ticker)
        bv = float(info.get('bookValue'))
        if bv == 0:
            return float('nan')
        return price / bv
    except Exception:
        return float('nan')

# ---------------------- Project-specific metric helpers ----------------------
def get_market_yield(series_code: str = 'TP.TJBF', start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """Piyasa faiz oranı (ikincil piyasa gösterge faizi) via EVDS if available.

    series_code: EVDS series code for the benchmark yield. Falls back to empty DataFrame if EVDS key missing.
    """
    return fetch_evds_series(series_code, start_date=start_date, end_date=end_date)

def get_long_term_bond_yield(series_code: str = 'TP.TJUN', start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """Uzun vadeli tahvil faiz oranı (EVDS). Placeholder series_code."""
    return fetch_evds_series(series_code, start_date=start_date, end_date=end_date)

def get_yield_curve(maturities: list = None, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """Getiri eğrisi: try to fetch a set of EVDS series for several maturities.

    maturities: list of EVDS codes for different maturities. If not provided, returns empty DataFrame.
    """
    if maturities is None:
        # Example placeholder codes; actual codes must be validated on EVDS
        maturities = ['TP.TJBF', 'TP.TJ3Y', 'TP.TJ5Y', 'TP.TJ10Y']
    parts = []
    for code in maturities:
        df = fetch_evds_series(code, start_date=start_date, end_date=end_date)
        if not df.empty:
            df = df.rename(columns={'value': code})
            parts.append(df)
    if not parts:
        return pd.DataFrame()
    out = pd.concat(parts, axis=1)
    return out

def get_inflation_tuik(monthly_csv_path: str = None) -> pd.DataFrame:
    """Türkiye aylık ve yıllık enflasyon; prefer TÜİK CSV input or EVDS if available.

    If monthly_csv_path provided, tries to load it; otherwise returns empty DataFrame.
    """
    if monthly_csv_path:
        return load_tuik_series_from_csv(monthly_csv_path)
    # If EVDS has CPI series, try EVDS (series code must be set by user)
    return pd.DataFrame()

def get_fx(pair: str = 'USDTRY=X', period: str = '1y', interval: str = '1d') -> pd.DataFrame:
    """Döviz kuru (örn. USDTRY) via yfinance or EVDS fallback."""
    try:
        return fetch_fx(pair, period=period, interval=interval)
    except Exception:
        # try EVDS series if available
        return pd.DataFrame()

def get_gold_prices(period: str = '1y', interval: str = '1d') -> pd.DataFrame:
    """Altın fiyatları (TRY) computed from XAUUSD * USDTRY or EVDS gold series."""
    try:
        return fetch_gold_try(period=period, interval=interval)
    except Exception:
        return pd.DataFrame()

def get_policy_rate(start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """Merkez Bankası politika faizi — EVDS series preferred (e.g., 'TP.TMBPOLICY')."""
    # Placeholder: user should provide EVDS series code for policy rate
    return fetch_evds_series('TP.TMBBPOLICY' , start_date=start_date, end_date=end_date)

def get_gdp_growth(tuik_csv_path: str = None) -> pd.DataFrame:
    """Türkiye GSYH büyüme oranları; prefer TÜİK CSV input."""
    if tuik_csv_path:
        return load_tuik_series_from_csv(tuik_csv_path)
    return pd.DataFrame()

def get_realtime_price(ticker: str = 'SISE.IS') -> float:
    """Seçtiğimiz hissenin anlık fiyatı (yfinance best-effort)."""
    try:
        return latest_price(ticker)
    except Exception:
        return float('nan')

def get_price_series(ticker: str = 'SISE.IS', period: str = '1y', interval: str = '1d') -> pd.DataFrame:
    """Seçtiğimiz hissenin fiyat grafiği/birim zaman serisi."""
    return fetch_price_history(ticker, period=period, interval=interval)

def get_beta(ticker: str = 'SISE.IS', benchmark: str = '^XU100', period: str = '2y') -> float:
    """Seçtiğimiz hissenin betası (hesaplama wrapper)."""
    return compute_beta(ticker, benchmark=benchmark, period=period)

def get_moving_averages(ticker: str = 'SISE.IS', period: str = '1y', intervals=(20,50,200)) -> pd.DataFrame:
    df = fetch_price_history(ticker, period=period, interval='1d')
    return moving_averages(df, windows=intervals)

def get_quarterly_profit_and_change(ticker: str = 'SISE.IS') -> pd.DataFrame:
    """Çeyreklik kar seviyesi ve karlılık değişimi (yfinance quarterly_financials fallback to KAP)."""
    return compute_quarterly_profit_changes(ticker)

def get_price_to_dividend(ticker: str = 'SISE.IS') -> float:
    """P/D (Price-to-Dividend) approximation: price / dividendPerShare if available in yfinance info."""
    tk = get_yfinance_ticker(ticker)
    info = tk.info
    div = info.get('dividendRate') or info.get('dividendYield')
    price = None
    try:
        price = latest_price(ticker)
    except Exception:
        price = None
    if not price or not div:
        return float('nan')
    # If dividendRate is annual dividend per share, P/D = price / dividendRate
    try:
        return float(price) / float(div)
    except Exception:
        return float('nan')

def get_sector_indicator(ticker: str = 'SISE.IS', indicator_csv: str = None) -> pd.DataFrame:
    """Seçilen hissenin sektörü için temel gösterge — kullanıcı tarafından sağlanan CSV tercih edilir."""
    if indicator_csv:
        return load_sector_indicator(indicator_csv)
    # Placeholder: return empty; we can add an example CSV for glass production if available
    return pd.DataFrame()




# --- TCMB EVDS connector stub ---
def fetch_evds_series(series_code: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """Fetch a series from TCMB EVDS if EVDS_API_KEY is provided.

    This is a light wrapper: set EVDS_API_KEY in environment variables.
    Example series codes: 'TP.TJBF' (policy rate) — actual codes should be verified on EVDS.
    Returns DataFrame with date index and 'value' column, or empty DataFrame if key missing.
    """
    api_key = os.getenv('EVDS_API_KEY')
    if not api_key:
        # No key: return empty DataFrame as placeholder
        return pd.DataFrame()
    url = 'https://evds2.tcmb.gov.tr/service/evds/series=' + series_code
    params = {'startDate': start_date, 'endDate': end_date, 'type': 'json', 'key': api_key}
    resp = requests.get(url, params=params, timeout=10)
    if resp.status_code != 200:
        return pd.DataFrame()
    data = resp.json()
    # Basic parsing - EVDS returns a dict with series
    try:
        ser = data.get('items', [])
        df = pd.DataFrame(ser)
        if df.empty:
            return pd.DataFrame()
        # Expect date and value fields - normalize
        df['date'] = pd.to_datetime(df['Tarih'])
        df = df.set_index('date')
        df = df.rename(columns={list(df.columns)[0]: 'value'})
        return df[['value']]
    except Exception:
        return pd.DataFrame()


# --- TÜİK connector stub ---
def load_tuik_series_from_csv(path: str) -> pd.DataFrame:
    """Load TÜİK time series from a downloaded CSV file. Placeholder: TÜİK API requires registration.

    Returns DataFrame indexed by date.
    """
    if not os.path.exists(path):
        return pd.DataFrame()
    df = pd.read_csv(path, parse_dates=True)
    # User should ensure the CSV has a date column; we try common names
    date_cols = [c for c in df.columns if 'date' in c.lower() or 'tarih' in c.lower()]
    if date_cols:
        df = df.rename(columns={date_cols[0]: 'date'})
        df['date'] = pd.to_datetime(df['date'])
        return df.set_index('date')
    return df


# --- KAP connector stub ---
def fetch_kap_reports(ticker: str) -> dict:
    """Placeholder function to fetch KAP reports for a given ticker.

    Implementing a full KAP scraper/API is out of scope; this returns an empty dict and
    a note about how to proceed (download manually or use third-party wrappers).
    """
    return {'note': 'KAP integration requires either KAP API or scraping; please provide downloaded filings or implement a scraper.'}
