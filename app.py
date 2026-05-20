import streamlit as st
import pandas as pd
from pathlib import Path
from data_fetch import fetch_price_history, latest_price, moving_averages, compute_beta, compute_rolling_stats, fetch_pe_ratio
import plotly.express as px
from data_fetch import compute_quarterly_profit_changes, compute_price_to_book, load_sector_indicator

st.set_page_config(layout='wide', page_title='Şişecam Dashboard')

st.title('Şişecam (SISE) Dashboard')

DATA_DIR = Path(__file__).resolve().parent / 'data'
MASTER_DATA_PATH = DATA_DIR / 'master_data.csv'

with st.sidebar:
    ticker = st.text_input('Ticker', value='SISE.IS')
    period = st.selectbox('Period', options=['6mo','1y','2y','5y'], index=1)
    interval = st.selectbox('Interval', options=['1d','1wk','1mo'], index=0)
    sector_file = st.file_uploader('Upload sector indicator CSV (optional)', type=['csv'])

@st.cache_data
def load_data(tk, period, interval):
    if tk.upper() == 'SISE.IS' and interval == '1d' and MASTER_DATA_PATH.exists():
        df = pd.read_csv(MASTER_DATA_PATH, parse_dates=['date']).set_index('date')
        days_by_period = {'6mo': 183, '1y': 365, '2y': 730, '5y': 1825}
        if period in days_by_period and not df.empty:
            start_date = df.index.max() - pd.Timedelta(days=days_by_period[period])
            df = df.loc[df.index >= start_date]
        df = df.rename(
            columns={
                'open': 'Open',
                'high': 'High',
                'low': 'Low',
                'close': 'Close',
                'volume': 'Volume',
                'sma_20': 'ma_20',
                'sma_50': 'ma_50',
                'sma_200': 'ma_200',
                'daily_return': 'return_1d',
                'volatility_30d': 'vol_30d',
            }
        )
        return df

    df = fetch_price_history(tk, period=period, interval=interval)
    df = moving_averages(df)
    df = compute_rolling_stats(df)
    return df

df = load_data(ticker, period, interval)

col1, col2 = st.columns([3,1])

with col1:
    chart_df = df.reset_index()
    date_col = 'Date' if 'Date' in chart_df.columns else 'date'
    fig = px.line(chart_df, x=date_col, y=['Close','ma_20','ma_50','ma_200'] if 'ma_200' in df.columns else ['Close'])
    st.plotly_chart(fig, use_container_width=True)

with col2:
    try:
        price = latest_price(ticker)
    except Exception:
        price = float(df['Close'].dropna().iloc[-1])
    st.metric('Latest Price', f"{price:,.2f} TRY")
    try:
        beta = compute_beta(ticker)
    except Exception:
        beta = float(df['beta_1y'].dropna().iloc[-1]) if 'beta_1y' in df.columns and not df['beta_1y'].dropna().empty else float('nan')
    st.metric('Beta (vs XU100)', f"{beta:.3f}")
    try:
        pe = fetch_pe_ratio(ticker)
    except Exception:
        pe = float('nan')
    st.metric('P/E', f"{pe:.2f}")
    try:
        pb = compute_price_to_book(ticker)
    except Exception:
        pb = float('nan')
    st.metric('P/B', f"{pb:.2f}")

try:
    profit_df = compute_quarterly_profit_changes(ticker)
except Exception:
    profit_df = None
if profit_df is not None:
    st.subheader('Quarterly Net Income & QoQ Change')
    st.dataframe(profit_df.tail(8))

if sector_file:
    import io
    s_df = load_sector_indicator(path=None)
    # If file uploaded, read into pandas and display
    uploaded = pd.read_csv(io.StringIO(sector_file.getvalue().decode('utf-8')))
    st.subheader('Sector Indicator (uploaded)')
    st.dataframe(uploaded.head())

st.header('Price Returns & Volatility')
st.line_chart(df['return_1d'].cumsum().dropna())
st.line_chart(df['vol_30d'].dropna())
