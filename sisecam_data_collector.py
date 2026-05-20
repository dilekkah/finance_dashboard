"""
Sisecam Dashboard - Data Collection & Cleaning Script
====================================================
Setup:
    pip install yfinance pandas numpy requests python-dotenv

Usage:
    1. Create a .env file in the project directory:
       EVDS_API_KEY=your_tcmb_key_here

    2. Run the script:
       python3 sisecam_data_collector.py

    3. Clean CSV files will be created under data/.
"""

import json
import os
import time
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests

warnings.filterwarnings("ignore")

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

def clean_env_value(name: str) -> str:
    value = os.getenv(name, "")
    if not value or value.startswith("your_"):
        return ""
    return value


EVDS_API_KEY = clean_env_value("EVDS_API_KEY")

TICKER_SISE = os.getenv("TICKER", "SISE.IS")
TICKER_BIST100 = "XU100.IS"
TICKER_USDTRY = "USDTRY=X"
TICKER_EURTRY = "EURTRY=X"
TICKER_GOLD = "GC=F"

START_DATE = "2020-01-01"
END_DATE = datetime.today().strftime("%Y-%m-%d")

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "data"
OUTPUT_DIR.mkdir(exist_ok=True)


def log(msg: str):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def safe_save(df: pd.DataFrame, filename: str):
    path = OUTPUT_DIR / filename
    df.to_csv(path)
    log(f"  Kaydedildi: {path} ({len(df)} satir)")


def _normalize_history(hist: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    if hist is None or hist.empty:
        return pd.DataFrame(columns=columns)
    hist.index = pd.to_datetime(hist.index).tz_localize(None)
    hist.index.name = "date"
    return hist


def fetch_stock_data():
    """Fetch Sisecam and BIST100 price data from yfinance."""
    import yfinance as yf

    log(f"Hisse verisi cekiliyor: {TICKER_SISE} ...")
    sise = yf.Ticker(TICKER_SISE)
    sise_hist = sise.history(start=START_DATE, end=END_DATE, auto_adjust=True)
    sise_hist = _normalize_history(sise_hist, ["open", "high", "low", "close", "volume"])
    if sise_hist.empty:
        raise ValueError(f"No price data returned for {TICKER_SISE}")
    sise_hist = sise_hist[["Open", "High", "Low", "Close", "Volume"]].copy()
    sise_hist.columns = ["open", "high", "low", "close", "volume"]
    sise_hist = sise_hist.dropna(subset=["open", "high", "low", "close"])

    log(f"Hisse verisi cekiliyor: {TICKER_BIST100} ...")
    bist = yf.Ticker(TICKER_BIST100)
    bist_hist = bist.history(start=START_DATE, end=END_DATE, auto_adjust=True)
    bist_hist = _normalize_history(bist_hist, ["bist100_close"])
    if bist_hist.empty:
        raise ValueError(f"No price data returned for {TICKER_BIST100}")
    bist_hist = bist_hist[["Close"]].rename(columns={"Close": "bist100_close"})
    bist_hist = bist_hist.dropna(subset=["bist100_close"])

    info = sise.info
    info_keys = [
        "longName",
        "sector",
        "industry",
        "marketCap",
        "trailingPE",
        "priceToBook",
        "trailingEps",
        "dividendYield",
        "beta",
        "fiftyTwoWeekHigh",
        "fiftyTwoWeekLow",
        "regularMarketPrice",
        "totalRevenue",
        "grossMargins",
        "operatingMargins",
        "returnOnEquity",
        "returnOnAssets",
        "debtToEquity",
        "currentPrice",
        "numberOfAnalystOpinions",
        "targetMeanPrice",
    ]
    info_clean = {k: info.get(k) for k in info_keys}

    safe_save(sise_hist, "sise_price.csv")
    safe_save(bist_hist, "bist100_price.csv")

    with open(OUTPUT_DIR / "sise_info.json", "w", encoding="utf-8") as f:
        json.dump(info_clean, f, ensure_ascii=False, indent=2, default=str)
    log("  Kaydedildi: data/sise_info.json")

    return sise_hist, bist_hist, info_clean


def compute_technical_indicators(sise_df: pd.DataFrame, bist_df: pd.DataFrame):
    """Calculate beta, moving averages, RSI, Bollinger bands and volatility."""
    log("Teknik gostergeler hesaplaniyor ...")

    df = sise_df.copy()
    df["sma_20"] = df["close"].rolling(20).mean()
    df["sma_50"] = df["close"].rolling(50).mean()
    df["sma_200"] = df["close"].rolling(200).mean()
    df["ema_20"] = df["close"].ewm(span=20, adjust=False).mean()
    df["daily_return"] = df["close"].pct_change()

    delta = df["close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi_14"] = 100 - (100 / (1 + rs))

    df["bb_mid"] = df["close"].rolling(20).mean()
    bb_std = df["close"].rolling(20).std()
    df["bb_upper"] = df["bb_mid"] + 2 * bb_std
    df["bb_lower"] = df["bb_mid"] - 2 * bb_std

    merged = df[["close", "daily_return"]].join(bist_df, how="inner")
    merged["bist_return"] = merged["bist100_close"].pct_change()

    window = 252
    cov = merged["daily_return"].rolling(window).cov(merged["bist_return"])
    var = merged["bist_return"].rolling(window).var()
    df["beta_1y"] = (cov / var).reindex(df.index)

    cov_all = merged["daily_return"].cov(merged["bist_return"])
    var_all = merged["bist_return"].var()
    beta_static = cov_all / var_all if var_all != 0 else np.nan

    df["volatility_30d"] = df["daily_return"].rolling(30).std() * np.sqrt(252)

    log(f"  Beta (statik): {beta_static:.4f}")
    log(f"  Son kapanis: {df['close'].iloc[-1]:.2f} TL")
    log(f"  Son RSI-14: {df['rsi_14'].iloc[-1]:.1f}")

    safe_save(df, "sise_technical.csv")
    return df, beta_static


def fetch_financials():
    """Fetch quarterly income statement and balance sheet from yfinance."""
    import yfinance as yf

    log("Finansal tablolar cekiliyor ...")
    sise = yf.Ticker(TICKER_SISE)
    q_income = pd.DataFrame()
    q_balance = pd.DataFrame()

    raw_income = sise.quarterly_income_stmt
    if raw_income is not None and not raw_income.empty:
        q_income = raw_income.T
        q_income.index = pd.to_datetime(q_income.index).tz_localize(None)
        q_income.index.name = "period"
        keep_rows = [
            "Total Revenue",
            "Gross Profit",
            "Operating Income",
            "Net Income",
            "EBITDA",
            "Basic EPS",
        ]
        q_income = q_income[[r for r in keep_rows if r in q_income.columns]]
        safe_save(q_income, "sise_quarterly_income.csv")
    else:
        log("  Ceyreklik gelir tablosu bulunamadi")

    raw_balance = sise.quarterly_balance_sheet
    if raw_balance is not None and not raw_balance.empty:
        q_balance = raw_balance.T
        q_balance.index = pd.to_datetime(q_balance.index).tz_localize(None)
        q_balance.index.name = "period"
        keep_balance = [
            "Total Assets",
            "Total Liabilities Net Minority Interest",
            "Stockholders Equity",
            "Total Debt",
            "Cash And Cash Equivalents",
        ]
        q_balance = q_balance[[r for r in keep_balance if r in q_balance.columns]]
        safe_save(q_balance, "sise_quarterly_balance.csv")
    else:
        log("  Ceyreklik bilanco bulunamadi")

    return q_income, q_balance


def fetch_market_data():
    """Fetch USD/TRY, EUR/TRY and gold from yfinance."""
    import yfinance as yf

    log("Doviz ve altin verisi cekiliyor ...")
    tickers = {
        "usdtry": TICKER_USDTRY,
        "eurtry": TICKER_EURTRY,
        "gold_usd": TICKER_GOLD,
    }

    market_df = pd.DataFrame()
    for name, ticker in tickers.items():
        hist = yf.Ticker(ticker).history(start=START_DATE, end=END_DATE, auto_adjust=True)
        hist = _normalize_history(hist, [name])
        if hist.empty or "Close" not in hist.columns:
            log(f"  Veri yok: {ticker}")
            continue
        s = hist["Close"].rename(name)
        market_df = s.to_frame() if market_df.empty else market_df.join(s, how="outer")

    if "gold_usd" in market_df.columns and "usdtry" in market_df.columns:
        market_df["gold_try"] = market_df["gold_usd"] * market_df["usdtry"]

    market_df = market_df.ffill().dropna(how="all")
    safe_save(market_df, "market_data.csv")
    return market_df


def fetch_tcmb_data(api_key: str):
    """Fetch policy rate, CPI and bond yield series from TCMB EVDS."""
    if not api_key:
        log("  EVDS API key yok, ornek veri kullaniliyor")
        return _create_dummy_tcmb_data()

    base = "https://evds2.tcmb.gov.tr/service/evds"
    headers = {"key": api_key, "content-type": "application/json"}
    series_map = {
        "policy_rate": "TP.TFK.KF1",
        "cpi_monthly": "TP.FG.J0",
        "cpi_annual": "TP.FG.J01",
        "bond_2y": "TP.PIYASA.G2",
        "bond_10y": "TP.PIYASA.G10",
        "bond_benchmark": "TP.PIYASA.GOSTERGE",
    }

    start_evds = datetime.strptime(START_DATE, "%Y-%m-%d").strftime("%d-%m-%Y")
    end_evds = datetime.today().strftime("%d-%m-%Y")
    results = {}

    for name, series in series_map.items():
        url = (
            f"{base}/series={series}"
            f"&startDate={start_evds}&endDate={end_evds}"
            f"&type=json&aggregationMethod=avg&formulas=0&frequency=8"
        )
        try:
            r = requests.get(url, headers=headers, timeout=15)
            if r.status_code != 200:
                log(f"  EVDS {name}: HTTP {r.status_code}")
                continue
            items = r.json().get("items", [])
            df_temp = pd.DataFrame(items)
            if df_temp.empty:
                continue
            df_temp["date"] = pd.to_datetime(df_temp["Tarih"], format="%d-%m-%Y", errors="coerce")
            df_temp = df_temp.dropna(subset=["date"]).set_index("date")
            value_cols = [c for c in df_temp.columns if c != "Tarih"]
            if not value_cols:
                continue
            df_temp[name] = pd.to_numeric(
                df_temp[value_cols[0]].astype(str).str.replace(",", ".", regex=False),
                errors="coerce",
            )
            results[name] = df_temp[[name]]
            log(f"  EVDS: {name} ({len(df_temp)} kayit)")
        except Exception as exc:
            log(f"  EVDS {name}: {exc}")
        time.sleep(0.5)

    if not results:
        return _create_dummy_tcmb_data()

    tcmb_df = pd.concat(results.values(), axis=1).sort_index()
    safe_save(tcmb_df, "tcmb_data.csv")
    return tcmb_df


def _create_dummy_tcmb_data() -> pd.DataFrame:
    """Create placeholder TCMB-shaped data when EVDS key is unavailable."""
    log("  Ornek TCMB verisi olusturuluyor ...")
    dates = pd.date_range(start=START_DATE, end=END_DATE, freq="MS")

    np.random.seed(42)
    policy_rates = [
        9.0,
        9.0,
        10.25,
        10.25,
        14.0,
        14.0,
        17.0,
        19.0,
        14.0,
        10.5,
        9.0,
        9.0,
        8.5,
        8.5,
        15.0,
        25.0,
        30.0,
        35.0,
        42.5,
        45.0,
        50.0,
        50.0,
        47.5,
        45.0,
    ]
    policy_rates = _pad_series(policy_rates, len(dates))

    cpi_annual = [
        12.1,
        11.9,
        15.6,
        17.1,
        19.9,
        36.1,
        48.7,
        61.1,
        73.5,
        79.6,
        85.5,
        84.4,
        64.3,
        51.2,
        67.1,
        75.0,
        70.0,
        65.0,
        60.0,
        55.0,
        50.0,
        45.0,
        40.0,
        38.0,
    ]
    cpi_annual = _pad_series(cpi_annual, len(dates), multiplier=0.98)
    cpi_monthly = [float(pd.Series(cpi_annual).pct_change().fillna(0.01)[i]) * 10 for i in range(len(cpi_annual))]

    df = pd.DataFrame(
        {
            "policy_rate": policy_rates,
            "cpi_monthly": cpi_monthly,
            "cpi_annual": cpi_annual,
            "bond_2y": [pr + np.random.uniform(0.5, 2) for pr in policy_rates],
            "bond_10y": [pr + np.random.uniform(1, 3) for pr in policy_rates],
            "bond_benchmark": [pr + np.random.uniform(0.8, 2.5) for pr in policy_rates],
        },
        index=dates,
    )
    df.index.name = "date"
    safe_save(df, "tcmb_data.csv")
    log("  Bu ornek veridir. EVDS key eklenince scripti tekrar calistirin.")
    return df


def _pad_series(values: list[float], length: int, multiplier: float | None = None) -> list[float]:
    values = values[:length]
    while len(values) < length:
        next_value = values[-1] * multiplier if multiplier else values[-1]
        values.append(next_value)
    return values


def fetch_gdp_data():
    """Fetch Turkey GDP growth from the World Bank API."""
    log("GSYH buyume verisi cekiliyor (World Bank) ...")
    url = "https://api.worldbank.org/v2/country/TR/indicator/NY.GDP.MKTP.KD.ZG?format=json&mrv=15&per_page=15"

    try:
        r = requests.get(url, timeout=15)
        if r.status_code == 200:
            data = r.json()
            records = data[1] if len(data) > 1 else []
            df = pd.DataFrame(
                [
                    {"year": int(item["date"]), "gdp_growth": item["value"]}
                    for item in records
                    if item["value"] is not None
                ]
            ).sort_values("year")
            df.set_index("year", inplace=True)
            safe_save(df, "gdp_growth.csv")
            log(f"  {len(df)} yillik GSYH verisi alindi")
            return df
    except Exception as exc:
        log(f"  World Bank API hatasi: {exc}")

    log("  Fallback: manuel GSYH verisi kullaniliyor ...")
    df = pd.DataFrame(
        {
            "year": [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024],
            "gdp_growth": [6.1, 3.3, 7.5, 3.0, 0.9, 1.8, 11.4, 5.6, 5.1, 3.2],
        }
    ).set_index("year")
    safe_save(df, "gdp_growth.csv")
    return df


def compute_yield_curve(tcmb_df: pd.DataFrame):
    """Create a simple yield curve dataset from bond yields."""
    log("Getiri egrisi hesaplaniyor ...")
    required = {"bond_2y", "bond_10y", "bond_benchmark"}
    if not required.issubset(tcmb_df.columns):
        log("  Tahvil verisi eksik, getiri egrisi atlandi")
        return None

    yc_df = tcmb_df[["bond_2y", "bond_10y", "bond_benchmark"]].copy()
    yc_df.columns = ["y_2y", "y_10y", "y_benchmark"]
    yc_df["y_5y"] = yc_df["y_2y"] * 0.625 + yc_df["y_10y"] * 0.375
    yc_df["spread_10_2"] = yc_df["y_10y"] - yc_df["y_2y"]
    yc_df["inverted"] = yc_df["spread_10_2"] < 0

    safe_save(yc_df, "yield_curve.csv")
    log(f"  Son spread (10Y-2Y): {yc_df['spread_10_2'].iloc[-1]:.2f}%")
    return yc_df


def fetch_sector_indicator():
    """Create a proxy glass sector production index."""
    log("Sektor gostergesi olusturuluyor ...")
    dates = pd.date_range(start=START_DATE, end=END_DATE, freq="MS")
    np.random.seed(10)

    trend = np.linspace(0, 35, len(dates))
    seasonal = 8 * np.sin(np.linspace(0, 4 * np.pi, len(dates)))
    noise = np.random.normal(0, 3, len(dates))
    index_values = 100 + trend + seasonal + noise

    df = pd.DataFrame(
        {
            "cam_uretim_endeksi": index_values,
            "kaynak": "TUIK proxy (2020=100)",
        },
        index=dates,
    )
    df.index.name = "date"

    safe_save(df, "sector_indicator.csv")
    log("  Sektor verisi ornek/proxy. EVDS key ile gercek seri eklenebilir.")
    return df


def create_master_dataset(sise_tech, market_df, tcmb_df, gdp_df, yc_df):
    """Merge daily datasets into data/master_data.csv for the Streamlit app."""
    log("Master dataset olusturuluyor ...")
    master = sise_tech.copy()
    master = master.join(market_df, how="left")

    if tcmb_df is not None and not tcmb_df.empty:
        master = master.join(tcmb_df.resample("D").ffill(), how="left")

    if yc_df is not None and not yc_df.empty:
        master = master.join(yc_df.resample("D").ffill(), how="left")

    master = master.ffill()
    master.index.name = "date"
    master = master.dropna(subset=["close"])

    safe_save(master, "master_data.csv")
    log(f"  Master: {master.shape[0]} gun x {master.shape[1]} sutun")
    return master


def print_summary(info_clean, beta_static, master):
    """Print a terminal summary report."""
    print("\n" + "=" * 55)
    print("  SISECAM (SISE.IS) - VERI TOPLAMA OZET RAPORU")
    print("=" * 55)
    print(f"\n{'Sirket Adi':<28}: {info_clean.get('longName', 'N/A')}")
    print(f"{'Sektor':<28}: {info_clean.get('sector', 'N/A')}")
    print(f"{'Endustri':<28}: {info_clean.get('industry', 'N/A')}")

    price = info_clean.get("currentPrice") or info_clean.get("regularMarketPrice")
    print(f"\n{'Guncel Fiyat (TL)':<28}: {price}")
    print(f"{'Beta (hesaplanan)':<28}: {beta_static:.4f}")
    print(f"{'P/D (Price/Book)':<28}: {info_clean.get('priceToBook', 'N/A')}")
    print(f"{'F/K (Trailing P/E)':<28}: {info_clean.get('trailingPE', 'N/A')}")
    print(f"{'EPS':<28}: {info_clean.get('trailingEps', 'N/A')}")

    market_cap = info_clean.get("marketCap")
    if market_cap:
        print(f"{'Piyasa Degeri':<28}: {market_cap / 1e9:.1f} Milyar TL")

    print(f"\n{'Veri Araligi':<28}: {START_DATE} -> {END_DATE}")
    print(f"{'Toplam Is Gunu':<28}: {len(master)}")
    print(f"{'Toplam Sutun':<28}: {master.shape[1]}")
    print(f"\n{'Olusturulan Dosyalar':<28}:")
    for file_path in sorted(OUTPUT_DIR.glob("*.csv")):
        size = file_path.stat().st_size / 1024
        print(f"  data/{file_path.name:<35} {size:>6.1f} KB")
    print("=" * 55)
    print("\nVeriler hazir. Streamlit uygulamasi data/master_data.csv dosyasini okuyabilir.\n")


def main():
    print("\n" + "=" * 55)
    print("  Sisecam Dashboard - Veri Toplama Basliyor")
    print("=" * 55 + "\n")

    try:
        import yfinance  # noqa: F401
    except ImportError:
        print("HATA: yfinance kurulu degil.")
        print("Calistir: python3 -m pip install -r requirements.txt")
        return

    sise_hist, bist_hist, info_clean = fetch_stock_data()
    sise_tech, beta_static = compute_technical_indicators(sise_hist, bist_hist)
    fetch_financials()
    market_df = fetch_market_data()
    tcmb_df = fetch_tcmb_data(EVDS_API_KEY)
    gdp_df = fetch_gdp_data()
    yc_df = compute_yield_curve(tcmb_df)
    fetch_sector_indicator()
    master = create_master_dataset(sise_tech, market_df, tcmb_df, gdp_df, yc_df)
    print_summary(info_clean, beta_static, master)


if __name__ == "__main__":
    main()
