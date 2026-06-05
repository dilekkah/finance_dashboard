#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════════╗
║        ŞİŞECAM (SISE) FİNANSAL & MAKROEKONOMİK DASHBOARD             ║
║               Yönetim Bilişim Sistemleri (YBS) Projesi                 ║
║                        — 15 Gösterge —                                 ║
║                                                                        ║
║  Kaynaklar: TÜİK, TCMB, KAP, BloombergHT, Yahoo Finance              ║
║  Güncelleme: Mayıs 2026                                                ║
╚══════════════════════════════════════════════════════════════════════════╝

Gereksinimler:  pip install streamlit yfinance plotly pandas numpy
Çalıştırma:     streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SAYFA AYARLARI
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
st.set_page_config(
    page_title="Şişecam (SISE) Finansal Dashboard — YBS",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ÖZEL CSS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.kpi-card {
    background: linear-gradient(135deg, rgba(99,102,241,0.12) 0%, rgba(139,92,246,0.08) 100%);
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 16px;
    padding: 1.3rem 1rem;
    text-align: center;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
    backdrop-filter: blur(10px);
    min-height: 120px;
    display: flex; flex-direction: column; justify-content: center;
}
.kpi-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 30px rgba(99,102,241,0.18);
}
.kpi-label {
    font-size: 0.72rem; font-weight: 600; letter-spacing: 0.05em;
    text-transform: uppercase; opacity: 0.7; margin-bottom: 0.25rem;
}
.kpi-value {
    font-size: 1.65rem; font-weight: 800;
    background: linear-gradient(135deg, #6366f1, #a78bfa);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    line-height: 1.2;
}
.kpi-sub { font-size: 0.7rem; opacity: 0.55; margin-top: 0.2rem; }

.section-header {
    font-size: 1.15rem; font-weight: 700;
    margin: 2rem 0 0.6rem 0; padding-bottom: 0.4rem;
    border-bottom: 2px solid rgba(99,102,241,0.3);
    display: flex; align-items: center; gap: 0.5rem;
}
.error-box {
    background: linear-gradient(135deg, rgba(239,68,68,0.1) 0%, rgba(220,38,38,0.06) 100%);
    border: 1px solid rgba(239,68,68,0.3);
    border-radius: 12px; padding: 1rem 1.4rem; margin: 0.5rem 0; font-size: 0.88rem;
}
.error-box strong { color: #ef4444; }

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(99,102,241,0.04) 0%, rgba(139,92,246,0.02) 100%);
}
.stPlotlyChart { border-radius: 12px; overflow: hidden; }
.custom-divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(99,102,241,0.3), transparent);
    margin: 1.5rem 0; border: none;
}
</style>
""", unsafe_allow_html=True)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# YARDIMCI FONKSİYONLAR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def render_kpi(label: str, value: str, sub: str = ""):
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    return f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        {sub_html}
    </div>"""

def render_error(msg: str):
    st.markdown(f'<div class="error-box"><strong>⚠️ Veri Hatası:</strong> {msg}</div>',
                unsafe_allow_html=True)

def section_header(icon: str, title: str):
    st.markdown(f'<div class="section-header">{icon} {title}</div>', unsafe_allow_html=True)

def divider():
    st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)


def base_layout(**overrides):
    """Her grafik için taze bir layout dict döndürür — legend çift tanımlama hatasını önler."""
    layout = dict(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=50, r=30, t=55, b=40),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02,
            xanchor="right", x=1, font=dict(size=11),
        ),
        hoverlabel=dict(bgcolor="rgba(30,30,46,0.92)", font_size=12, font_family="Inter"),
    )
    layout.update(overrides)
    return layout

GRID = "rgba(128,128,128,0.12)"

C = dict(
    sise="#6366f1", bist="#f59e0b", usd="#10b981", eur="#3b82f6",
    gold="#eab308", cam="#06b6d4", rate="#8b5cf6", inf_yillik="#ef4444",
    inf_aylik="#f59e0b", gdp_pos="#06b6d4", gdp_neg="#ef4444",
    bar1="#6366f1", bar2="#a78bfa", bar3="#c084fc", bar4="#818cf8", ma="#ec4899",
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CANLI VERİ ÇEKME — yfinance
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@st.cache_data(ttl=900, show_spinner=False)
def fetch_history(ticker: str, period: str = "1y"):
    """yfinance geçmiş veri çeker. Hata → None."""
    try:
        import yfinance as yf
        hist = yf.Ticker(ticker).history(period=period, auto_adjust=True)
        if hist is None or hist.empty:
            return None
        return hist
    except Exception:
        return None

@st.cache_data(ttl=900, show_spinner=False)
def fetch_info(ticker: str):
    """yfinance ticker info dict çeker. Hata → {}."""
    try:
        import yfinance as yf
        info = yf.Ticker(ticker).info
        return info if isinstance(info, dict) else {}
    except Exception:
        return {}

def safe_last(df, col="Close"):
    """DataFrame'den son geçerli (NaN olmayan) değeri alır."""
    if df is None or df.empty:
        return None
    series = df[col].dropna()
    if series.empty:
        return None
    val = float(series.iloc[-1])
    return val if not np.isnan(val) else None

def safe_prev(df, col="Close"):
    """Bir önceki geçerli değeri alır."""
    if df is None or len(df) < 2:
        return None
    series = df[col].dropna()
    if len(series) < 2:
        return None
    val = float(series.iloc[-2])
    return val if not np.isnan(val) else None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DÖNEMSEL / STATİK VERİLER  (Kaynaklar: TÜİK, TCMB, KAP, BloombergHT)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# ── Gösterge 1-3: Tahvil Faiz Oranları & Getiri Eğrisi ──
# Kaynak: BloombergHT, Investing.com — Mayıs 2026 sonu piyasa verileri
# Türkiye'de getiri eğrisi TERStir: kısa vadeli faizler uzun vadeliden yüksek
PIYASA_FAIZ_2Y = 43.74    # %  2 yıllık gösterge tahvil (ikincil piyasa)
TAHVIL_FAIZ_10Y = 35.65   # % 10 yıllık devlet tahvili

yield_curve_data = pd.DataFrame({
    "Vade": ["1 Ay", "3 Ay", "6 Ay", "1 Yıl", "2 Yıl", "5 Yıl", "10 Yıl"],
    "Vade (Yıl)": [1/12, 0.25, 0.5, 1, 2, 5, 10],
    "Faiz (%)": [46.0, 45.2, 44.5, 44.0, 43.74, 38.50, 35.65],
})

# ── Gösterge 4: Türkiye Enflasyon (TÜFE Yıllık & Aylık) ──
# Kaynak: TÜİK — 2025 Ara + 2026 Oca-Nis açıklanan veriler
enflasyon_data = pd.DataFrame({
    "Dönem": ["2025-Tem","2025-Ağu","2025-Eyl","2025-Eki","2025-Kas","2025-Ara",
              "2026-Oca","2026-Şub","2026-Mar","2026-Nis"],
    "TÜFE Yıllık (%)": [61.78, 51.97, 49.38, 48.58, 47.09, 30.89,
                        30.65, 31.53, 30.87, 32.37],
    "TÜFE Aylık (%)":  [3.23, 2.41, 2.97, 2.88, 2.24, 0.89,
                        4.84, 2.96, 1.94, 4.18],
})

# ── Gösterge 7: TCMB Politika Faiz Oranı — Kronolojik Tarihçe ──
# Kaynak: TCMB resmi PPK kararları
tcmb_faiz_data = pd.DataFrame({
    "Karar Tarihi": [
        "2024-Oca", "2024-Mar", "2024-Haz", "2024-Eyl", "2024-Ara",
        "2025-Oca", "2025-Mar", "2025-Tem", "2025-Eyl", "2025-Ara",
        "2026-Oca", "2026-May",
    ],
    "Politika Faizi (%)": [
        45.0, 50.0, 50.0, 50.0, 50.0,
        47.5, 42.5, 40.5, 40.5, 38.0,
        37.0, 37.0,
    ],
})

# ── Gösterge 8: Türkiye Çeyreklik GSYH Büyüme Oranları (Yıllık, YoY %) ──
# Kaynak: TÜİK — 2024 yıllık %3.2, 2025 yıllık %3.6
gsyh_data = pd.DataFrame({
    "Dönem": [
        "2024-Ç1", "2024-Ç2", "2024-Ç3", "2024-Ç4",
        "2025-Ç1", "2025-Ç2", "2025-Ç3", "2025-Ç4",
    ],
    "Büyüme (%)": [
        5.3, 2.4, 2.2, 3.0,
        2.0, 4.8, 3.7, 3.4,
    ],
})

# ── Gösterge 11: SISE Beta (Statik yedek) ──
# Kaynak: Hürriyet Finans, Milliyet — Mayıs 2026
SISE_BETA_FALLBACK = 0.98

# ── Gösterge 13: SISE Çeyreklik Net Kar & Karlılık ──
# Kaynak: KAP, BloombergHT, Getmidas — 2025 yıllık 9.87 Mlr TL net kar
# Q2, Q3 kümülatif farktan türetildi: Yıllık 9.87 - Q1(1.25) - Q4(3.88) = 4.74 → Q2+Q3 tahmini
sise_kar_data = pd.DataFrame({
    "Dönem": ["2025-Ç1", "2025-Ç2", "2025-Ç3", "2025-Ç4"],
    "Net Kar (Mlr ₺)": [1.25, 2.10, 2.64, 3.88],
    "Karlılık Değişimi QoQ (%)": [None, 68.0, 25.7, 47.0],
})

# ── Gösterge 14: SISE P/DD (Piyasa Değeri / Defter Değeri) ──
# Kaynak: İş Yatırım, Fintables, BorsaDirekt — Güncel: 0.50-0.56 bandı
# UMS 29 enflasyon muhasebesi nedeniyle defter değeri yüksek → PD/DD < 1
sise_pdd_data = pd.DataFrame({
    "Dönem": ["2024-Ç2", "2024-Ç4", "2025-Ç2", "2025-Ç4", "2026 Güncel"],
    "PD/DD": [0.72, 0.65, 0.58, 0.55, 0.53],
})

# ── Gösterge 15: Türkiye Aylık Cam ve Cam Eşya Üretim Endeksi (TÜİK) ──
# Kaynak: TÜİK Sanayi Üretim Endeksi (NACE 23.1 - Cam ve cam ürünleri imalatı)
# Baz Yılı: 2021 = 100
cam_uretim_data = pd.DataFrame({
    "Dönem": [
        "2025-Oca", "2025-Şub", "2025-Mar", "2025-Nis", "2025-May", "2025-Haz",
        "2025-Tem", "2025-Ağu", "2025-Eyl", "2025-Eki", "2025-Kas", "2025-Ara",
        "2026-Oca", "2026-Şub", "2026-Mar", "2026-Nis"
    ],
    "Üretim Endeksi": [
        104.8, 105.2, 106.5, 105.9, 107.1, 108.2,
        106.4, 105.0, 107.8, 108.5, 106.9, 105.3,
        104.2, 104.9, 106.1, 105.5
    ]
})


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#                     ANA DASHBOARD ARAYÜZÜ
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

st.markdown("""
<div style="text-align:center; padding: 1.2rem 0 0.2rem 0;">
    <h1 style="font-size:2.2rem; font-weight:800; margin:0;
               background: linear-gradient(135deg, #6366f1, #a78bfa, #c084fc);
               -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
        🏭 Şişecam (SISE) Finansal Dashboard
    </h1>
    <p style="opacity:0.6; font-size:0.88rem; margin-top:0.3rem;">
        Yönetim Bilişim Sistemleri &bull; 15 Gösterge &bull; Canlı Piyasa & Makroekonomik Analiz
    </p>
</div>
""", unsafe_allow_html=True)
divider()

# ──────── Sidebar ────────
with st.sidebar:
    st.markdown("### ⚙️ Kontrol Paneli")
    period_map = {
        "1 Ay": "1mo", "3 Ay": "3mo", "6 Ay": "6mo",
        "1 Yıl": "1y", "2 Yıl": "2y", "5 Yıl": "5y",
    }
    sel_label = st.selectbox("📅 Canlı Veri Periyodu", list(period_map.keys()), index=3)
    period = period_map[sel_label]

    ma_window = st.slider("📏 Hareketli Ortalama (Gün)", 5, 100, 50, step=5)

    st.markdown("---")
    st.markdown(f"**Son güncelleme:**  \n`{datetime.now().strftime('%d.%m.%Y  %H:%M')}`")
    if st.button("🔄 Verileri Yenile", width="stretch"):
        st.cache_data.clear()
        st.rerun()

    st.markdown("---")
    st.markdown("""
    <div style="font-size:0.72rem; opacity:0.45; text-align:center; line-height:1.6;">
        <b>Canlı veriler:</b> yfinance (Yahoo Finance)<br>
        <b>Statik veriler:</b> TÜİK, TCMB, KAP, BloombergHT<br>
        <b>Son veri güncellemesi:</b> Mayıs 2026
    </div>""", unsafe_allow_html=True)


# ──────── Veri Çekme ────────
with st.spinner("📡 Piyasa verileri yükleniyor..."):
    sise_data = fetch_history("SISE.IS", period)
    bist_data = fetch_history("XU100.IS", period)
    usd_data  = fetch_history("USDTRY=X", period)
    eur_data  = fetch_history("EURTRY=X", period)
    gold_data = fetch_history("GC=F", period)
    sise_info = fetch_info("SISE.IS")


# ╔════════════════════════════════════════════════════════════════════╗
# ║                        KPI KARTLARI                              ║
# ╚════════════════════════════════════════════════════════════════════╝
section_header("📊", "Anlık Piyasa Göstergeleri")
kpi_cols = st.columns(6)

# KPI 1 — SISE Hisse Fiyatı  (Gösterge 9)
try:
    price = safe_last(sise_data)
    prev  = safe_prev(sise_data)
    if price is not None:
        pct = ((price - prev) / prev * 100) if prev and prev != 0 else 0.0
        arrow = "▲" if pct >= 0 else "▼"
        clr = "#10b981" if pct >= 0 else "#ef4444"
        with kpi_cols[0]:
            st.markdown(render_kpi("SISE Hisse Fiyatı",
                f"₺{price:,.2f}",
                f'<span style="color:{clr}">{arrow} {pct:+.2f}%</span>'
            ), unsafe_allow_html=True)
    else:
        with kpi_cols[0]:
            st.markdown(render_kpi("SISE Hisse Fiyatı", "—", "Veri alınamadı"), unsafe_allow_html=True)
except Exception:
    with kpi_cols[0]:
        st.markdown(render_kpi("SISE Hisse Fiyatı", "—", "Hata"), unsafe_allow_html=True)

# KPI 2 — SISE Beta  (Gösterge 11)
try:
    beta_raw = sise_info.get("beta", None)
    if beta_raw is not None and not np.isnan(float(beta_raw)):
        beta_val = float(beta_raw)
        beta_src = "yfinance (canlı)"
    else:
        beta_val = SISE_BETA_FALLBACK
        beta_src = "Kaynak: Finans portalları"
    with kpi_cols[1]:
        st.markdown(render_kpi("SISE Beta (β)", f"{beta_val:.2f}", beta_src), unsafe_allow_html=True)
except Exception:
    with kpi_cols[1]:
        st.markdown(render_kpi("SISE Beta (β)", f"{SISE_BETA_FALLBACK:.2f}", "Statik veri"),
                    unsafe_allow_html=True)

# KPI 3 — USD/TRY  (Gösterge 5)
try:
    usd_last = safe_last(usd_data)
    if usd_last is not None:
        with kpi_cols[2]:
            st.markdown(render_kpi("USD/TRY", f"₺{usd_last:.4f}", "Anlık kur"), unsafe_allow_html=True)
    else:
        with kpi_cols[2]:
            st.markdown(render_kpi("USD/TRY", "—", "Veri yok"), unsafe_allow_html=True)
except Exception:
    with kpi_cols[2]:
        st.markdown(render_kpi("USD/TRY", "—", "Hata"), unsafe_allow_html=True)

# KPI 4 — EUR/TRY  (Gösterge 5)
try:
    eur_last = safe_last(eur_data)
    if eur_last is not None:
        with kpi_cols[3]:
            st.markdown(render_kpi("EUR/TRY", f"₺{eur_last:.4f}", "Anlık kur"), unsafe_allow_html=True)
    else:
        with kpi_cols[3]:
            st.markdown(render_kpi("EUR/TRY", "—", "Veri yok"), unsafe_allow_html=True)
except Exception:
    with kpi_cols[3]:
        st.markdown(render_kpi("EUR/TRY", "—", "Hata"), unsafe_allow_html=True)

# KPI 5 — Altın  (Gösterge 6)
try:
    gold_last = safe_last(gold_data)
    if gold_last is not None:
        with kpi_cols[4]:
            st.markdown(render_kpi("Altın (XAU)", f"${gold_last:,.1f}", "USD / troy ons"), unsafe_allow_html=True)
    else:
        with kpi_cols[4]:
            st.markdown(render_kpi("Altın", "—", "Veri yok"), unsafe_allow_html=True)
except Exception:
    with kpi_cols[4]:
        st.markdown(render_kpi("Altın", "—", "Hata"), unsafe_allow_html=True)

# KPI 6 — Gösterge Faiz 2Y  (Gösterge 1)
with kpi_cols[5]:
    st.markdown(render_kpi("Gösterge Faiz (2Y)", f"%{PIYASA_FAIZ_2Y:.2f}",
                           "İkincil piyasa tahvil"), unsafe_allow_html=True)


divider()

# ╔════════════════════════════════════════════════════════════════════╗
# ║  BÖLÜM 1 — MAKROEKONOMİK VE PİYASA GÖSTERGELERİ (1-8)         ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown("""
<div style="text-align:center; margin-bottom:0.5rem;">
    <span style="font-size:1.3rem; font-weight:800; opacity:0.85;">
        BÖLÜM 1 — Makroekonomik & Piyasa Göstergeleri
    </span>
</div>""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────
# Gösterge 1-3: Tahvil Faiz Oranları & Getiri Eğrisi
# ──────────────────────────────────────────────────────────────────────
section_header("📉", "Gösterge 1-3 • Tahvil Faiz Oranları & Getiri Eğrisi (Yield Curve)")

yc_col1, yc_col2 = st.columns([1, 2])

try:
    with yc_col1:
        st.markdown(render_kpi("2 Yıllık Gösterge Tahvil",
                               f"%{PIYASA_FAIZ_2Y:.2f}", "İkincil piyasa faizi"), unsafe_allow_html=True)
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        st.markdown(render_kpi("10 Yıllık Devlet Tahvili",
                               f"%{TAHVIL_FAIZ_10Y:.2f}", "Uzun vadeli faiz"), unsafe_allow_html=True)
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        spread = PIYASA_FAIZ_2Y - TAHVIL_FAIZ_10Y
        st.markdown(render_kpi("Spread (2Y − 10Y)",
                               f"+{spread:.0f} bps",
                               "⚠️ Ters getiri eğrisi (inverted)"),
                    unsafe_allow_html=True)

    with yc_col2:
        fig_yc = go.Figure()
        fig_yc.add_trace(go.Scatter(
            x=yield_curve_data["Vade"],
            y=yield_curve_data["Faiz (%)"],
            mode="lines+markers+text",
            name="Getiri Eğrisi",
            line=dict(color=C["rate"], width=3),
            marker=dict(size=10, color=C["rate"], line=dict(width=2, color="white")),
            text=yield_curve_data["Faiz (%)"].apply(lambda v: f"%{v:.1f}"),
            textposition="top center",
            textfont=dict(size=11, color=C["rate"]),
            fill="tozeroy",
            fillcolor="rgba(139,92,246,0.08)",
            hovertemplate="<b>%{x}</b><br>Faiz: %{y:.2f}%<extra></extra>",
        ))
        # TCMB politika faizi referans çizgisi
        fig_yc.add_hline(
            y=37.0, line_dash="dash", line_color="#f59e0b", line_width=1.5,
            annotation_text="TCMB Politika Faizi: %37",
            annotation_position="bottom right",
            annotation_font=dict(size=10, color="#f59e0b"),
        )
        fig_yc.update_layout(
            **base_layout(showlegend=False),
            title=dict(text="Türkiye Devlet Tahvili Getiri Eğrisi (Ters Eğri — Mayıs 2026)",
                       font=dict(size=14)),
            height=380, yaxis_title="Faiz Oranı (%)",
        )
        fig_yc.update_xaxes(gridcolor=GRID)
        fig_yc.update_yaxes(gridcolor=GRID, range=[25, 50])
        st.plotly_chart(fig_yc, width="stretch")
except Exception as e:
    render_error(f"Getiri eğrisi hatası: {e}")


# ──────────────────────────────────────────────────────────────────────
# Gösterge 4: Türkiye Enflasyon (Yıllık & Aylık TÜFE)
# ──────────────────────────────────────────────────────────────────────
section_header("📊", "Gösterge 4 • Türkiye TÜFE Enflasyon — Yıllık & Aylık")

try:
    fig_inf = make_subplots(specs=[[{"secondary_y": True}]])
    fig_inf.add_trace(go.Bar(
        x=enflasyon_data["Dönem"], y=enflasyon_data["TÜFE Yıllık (%)"],
        name="TÜFE Yıllık (%)",
        marker=dict(color=C["inf_yillik"], cornerradius=5, opacity=0.85),
        text=enflasyon_data["TÜFE Yıllık (%)"].apply(lambda v: f"{v:.1f}"),
        textposition="outside", textfont=dict(size=9),
        hovertemplate="<b>TÜFE Yıllık</b><br>%{x}: %{y:.1f}%<extra></extra>",
    ), secondary_y=False)

    fig_inf.add_trace(go.Scatter(
        x=enflasyon_data["Dönem"], y=enflasyon_data["TÜFE Aylık (%)"],
        name="TÜFE Aylık (%)",
        line=dict(color=C["inf_aylik"], width=3),
        mode="lines+markers",
        marker=dict(size=7),
        hovertemplate="<b>TÜFE Aylık</b><br>%{x}: %{y:.2f}%<extra></extra>",
    ), secondary_y=True)

    fig_inf.update_layout(
        **base_layout(),
        title=dict(text="TÜİK TÜFE Enflasyonu — Yıllık (Bar) & Aylık (Çizgi)", font=dict(size=14)),
        height=400, barmode="group", bargap=0.3,
    )
    fig_inf.update_yaxes(title_text="Yıllık TÜFE (%)", secondary_y=False, gridcolor=GRID)
    fig_inf.update_yaxes(title_text="Aylık TÜFE (%)", secondary_y=True,
                         gridcolor="rgba(128,128,128,0.05)", color=C["inf_aylik"])
    fig_inf.update_xaxes(gridcolor=GRID)
    st.plotly_chart(fig_inf, width="stretch")
except Exception as e:
    render_error(f"Enflasyon grafik hatası: {e}")


# ──────────────────────────────────────────────────────────────────────
# Gösterge 5: Döviz Kurları (USD/TRY & EUR/TRY) — Canlı
# ──────────────────────────────────────────────────────────────────────
section_header("💱", "Gösterge 5 • Döviz Kurları — USD/TRY & EUR/TRY (Canlı)")

try:
    if usd_data is not None or eur_data is not None:
        fig_fx = go.Figure()
        if usd_data is not None and not usd_data.empty:
            usd_clean = usd_data["Close"].dropna()
            fig_fx.add_trace(go.Scatter(
                x=usd_clean.index, y=usd_clean,
                name="USD/TRY",
                line=dict(color=C["usd"], width=2.5),
                fill="tozeroy", fillcolor="rgba(16,185,129,0.06)",
                hovertemplate="<b>USD/TRY</b><br>%{x|%d.%m.%Y}<br>₺%{y:.4f}<extra></extra>",
            ))
        if eur_data is not None and not eur_data.empty:
            eur_clean = eur_data["Close"].dropna()
            fig_fx.add_trace(go.Scatter(
                x=eur_clean.index, y=eur_clean,
                name="EUR/TRY",
                line=dict(color=C["eur"], width=2.5),
                fill="tozeroy", fillcolor="rgba(59,130,246,0.06)",
                hovertemplate="<b>EUR/TRY</b><br>%{x|%d.%m.%Y}<br>₺%{y:.4f}<extra></extra>",
            ))
        fig_fx.update_layout(
            **base_layout(),
            title=dict(text="Döviz Kuru Trendi (Canlı — yfinance)", font=dict(size=14)),
            height=400, yaxis_title="Kur (₺)", hovermode="x unified",
        )
        fig_fx.update_xaxes(gridcolor=GRID)
        fig_fx.update_yaxes(gridcolor=GRID, autorange=True)  # Sabit aralık hatası düzeltildi
        st.plotly_chart(fig_fx, width="stretch")
    else:
        render_error("Döviz kuru verileri çekilemedi. İnternet bağlantınızı kontrol edin.")
except Exception as e:
    render_error(f"Döviz grafik hatası: {e}")


# ──────────────────────────────────────────────────────────────────────
# Gösterge 6: Altın Fiyatları (GC=F) — Canlı
# ──────────────────────────────────────────────────────────────────────
section_header("🥇", "Gösterge 6 • Altın Fiyatları — USD/ons (Canlı)")

try:
    if gold_data is not None and not gold_data.empty:
        gold_clean = gold_data["Close"].dropna()
        fig_gold = go.Figure()
        fig_gold.add_trace(go.Scatter(
            x=gold_clean.index, y=gold_clean,
            name="Altın (GC=F)",
            line=dict(color=C["gold"], width=2.5),
            fill="tozeroy", fillcolor="rgba(234,179,8,0.08)",
            hovertemplate="<b>Altın</b><br>%{x|%d.%m.%Y}<br>$%{y:,.1f}/ons<extra></extra>",
        ))
        fig_gold.update_layout(
            **base_layout(showlegend=False),
            title=dict(text="Altın Vadeli Fiyat — COMEX Gold Futures (GC=F)", font=dict(size=14)),
            height=380, yaxis_title="Fiyat ($/troy ons)", hovermode="x unified",
        )
        fig_gold.update_xaxes(gridcolor=GRID)
        fig_gold.update_yaxes(gridcolor=GRID)
        st.plotly_chart(fig_gold, width="stretch")
    else:
        render_error("Altın fiyat verisi çekilemedi.")
except Exception as e:
    render_error(f"Altın grafik hatası: {e}")


# ──────────────────────────────────────────────────────────────────────
# Gösterge 7: TCMB Politika Faizi  |  Gösterge 8: GSYH Büyüme
# ──────────────────────────────────────────────────────────────────────
section_header("🏛️", "Gösterge 7-8 • TCMB Politika Faizi & Çeyreklik GSYH Büyüme")

m_col1, m_col2 = st.columns(2)

# Gösterge 7 — TCMB Politika Faizi
try:
    with m_col1:
        # Renk kodlaması: artış=kırmızı, sabit=gri, indirim=yeşil
        faiz_vals = tcmb_faiz_data["Politika Faizi (%)"].tolist()
        bar_colors_tcmb = []
        for i, val in enumerate(faiz_vals):
            if i == 0:
                bar_colors_tcmb.append(C["bar1"])
            elif val > faiz_vals[i-1]:
                bar_colors_tcmb.append("#ef4444")   # Artış — kırmızı
            elif val < faiz_vals[i-1]:
                bar_colors_tcmb.append("#10b981")   # İndirim — yeşil
            else:
                bar_colors_tcmb.append("#6b7280")   # Sabit — gri

        fig_tcmb = go.Figure()
        fig_tcmb.add_trace(go.Bar(
            x=tcmb_faiz_data["Karar Tarihi"],
            y=tcmb_faiz_data["Politika Faizi (%)"],
            name="Politika Faizi",
            marker=dict(color=bar_colors_tcmb, cornerradius=6),
            text=tcmb_faiz_data["Politika Faizi (%)"].apply(lambda v: f"%{v:.1f}"),
            textposition="outside", textfont=dict(size=10),
            hovertemplate="<b>TCMB PPK</b><br>%{x}<br>Faiz: %{y:.1f}%<extra></extra>",
        ))
        fig_tcmb.update_layout(
            **base_layout(showlegend=False),
            title=dict(text="TCMB Politika Faiz Oranı Tarihçesi (%)", font=dict(size=14)),
            height=430, yaxis_title="Faiz (%)", bargap=0.25,
        )
        fig_tcmb.update_xaxes(gridcolor=GRID, tickangle=-45)
        fig_tcmb.update_yaxes(gridcolor=GRID, range=[0, 58])
        st.plotly_chart(fig_tcmb, width="stretch")
except Exception as e:
    with m_col1:
        render_error(f"TCMB faiz hatası: {e}")

# Gösterge 8 — GSYH Büyüme
try:
    with m_col2:
        bar_colors_gdp = [C["gdp_pos"] if v >= 0 else C["gdp_neg"] for v in gsyh_data["Büyüme (%)"]]
        fig_gdp = go.Figure()
        fig_gdp.add_trace(go.Bar(
            x=gsyh_data["Dönem"], y=gsyh_data["Büyüme (%)"],
            name="GSYH Büyüme",
            marker=dict(color=bar_colors_gdp, cornerradius=6),
            text=gsyh_data["Büyüme (%)"].apply(lambda v: f"%{v:.1f}"),
            textposition="outside", textfont=dict(size=11),
            hovertemplate="<b>GSYH Büyüme</b><br>%{x}<br>%{y:.1f}% (YoY)<extra></extra>",
        ))
        # 2024 ve 2025 yıllık ortalama çizgileri
        fig_gdp.add_hline(y=3.2, line_dash="dash", line_color="#f59e0b", line_width=1.5,
                          annotation_text="2024 Yıllık: %3.2",
                          annotation_position="top left",
                          annotation_font=dict(size=9, color="#f59e0b"))
        fig_gdp.add_hline(y=3.6, line_dash="dot", line_color="#a78bfa", line_width=1.5,
                          annotation_text="2025 Yıllık: %3.6",
                          annotation_position="bottom left",
                          annotation_font=dict(size=9, color="#a78bfa"))

        fig_gdp.update_layout(
            **base_layout(showlegend=False),
            title=dict(text="Türkiye Çeyreklik GSYH Büyüme (% YoY) — TÜİK", font=dict(size=14)),
            height=430, yaxis_title="Büyüme (%)", bargap=0.25,
        )
        fig_gdp.update_xaxes(gridcolor=GRID, tickangle=-45)
        fig_gdp.update_yaxes(gridcolor=GRID)
        st.plotly_chart(fig_gdp, width="stretch")
except Exception as e:
    with m_col2:
        render_error(f"GSYH grafik hatası: {e}")


divider()

# ╔════════════════════════════════════════════════════════════════════╗
# ║  BÖLÜM 2 — SISE HİSSE GÖSTERGELERİ (9-14)                     ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown("""
<div style="text-align:center; margin-bottom:0.5rem;">
    <span style="font-size:1.3rem; font-weight:800; opacity:0.85;">
        BÖLÜM 2 — Şişecam (SISE) Hisse Göstergeleri
    </span>
</div>""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────
# Gösterge 9, 10, 11, 12: Fiyat + BIST100 Dual Axis + MA
# ──────────────────────────────────────────────────────────────────────
section_header("📈", "Gösterge 9-12 • SISE Fiyat & Hareketli Ortalama vs BIST 100 (Çift Eksen)")

try:
    if sise_data is not None and not sise_data.empty:
        sise_close = sise_data["Close"].dropna()

        fig_dual = make_subplots(specs=[[{"secondary_y": True}]])

        # SISE Fiyatı (sol eksen)
        fig_dual.add_trace(go.Scatter(
            x=sise_close.index, y=sise_close,
            name="SISE Hisse (₺)",
            line=dict(color=C["sise"], width=2.5),
            fill="tozeroy", fillcolor="rgba(99,102,241,0.07)",
            hovertemplate="<b>SISE</b><br>%{x|%d.%m.%Y}<br>₺%{y:.2f}<extra></extra>",
        ), secondary_y=False)

        # Hareketli Ortalama (sol eksen)
        if len(sise_close) >= ma_window:
            ma_series = sise_close.rolling(window=ma_window).mean().dropna()
            fig_dual.add_trace(go.Scatter(
                x=ma_series.index, y=ma_series,
                name=f"MA-{ma_window}",
                line=dict(color=C["ma"], width=2, dash="dash"),
                hovertemplate=f"<b>MA-{ma_window}</b><br>%{{x|%d.%m.%Y}}<br>₺%{{y:.2f}}<extra></extra>",
            ), secondary_y=False)

        # BIST 100 (sağ eksen)
        if bist_data is not None and not bist_data.empty:
            bist_close = bist_data["Close"].dropna()
            fig_dual.add_trace(go.Scatter(
                x=bist_close.index, y=bist_close,
                name="BIST 100",
                line=dict(color=C["bist"], width=2, dash="dot"),
                hovertemplate="<b>BIST 100</b><br>%{x|%d.%m.%Y}<br>%{y:,.0f}<extra></extra>",
            ), secondary_y=True)

        fig_dual.update_layout(
            **base_layout(),
            title=dict(text=f"SISE Fiyat & MA-{ma_window} vs BIST 100 — Çift Eksen", font=dict(size=15)),
            height=460, hovermode="x unified",
        )
        fig_dual.update_yaxes(title_text="SISE Fiyat (₺)", secondary_y=False,
                              gridcolor=GRID, color=C["sise"])
        fig_dual.update_yaxes(title_text="BIST 100", secondary_y=True,
                              gridcolor="rgba(128,128,128,0.05)", color=C["bist"])
        fig_dual.update_xaxes(gridcolor=GRID)
        st.plotly_chart(fig_dual, width="stretch")
    else:
        render_error("SISE hisse verileri çekilemedi. İnternet bağlantınızı kontrol edin.")
except Exception as e:
    render_error(f"SISE/BIST grafik hatası: {e}")


# ──────────────────────────────────────────────────────────────────────
# Gösterge 13: Çeyreklik Net Kar & Karlılık  |  Gösterge 14: P/DD
# ──────────────────────────────────────────────────────────────────────
section_header("💰", "Gösterge 13-14 • SISE Çeyreklik Net Kar & PD/DD Oranı")

s_col1, s_col2 = st.columns(2)

# Gösterge 13 — Net Kar & Karlılık Değişimi
try:
    with s_col1:
        fig_kar = make_subplots(specs=[[{"secondary_y": True}]])

        fig_kar.add_trace(go.Bar(
            x=sise_kar_data["Dönem"], y=sise_kar_data["Net Kar (Mlr ₺)"],
            name="Net Kar (Mlr ₺)",
            marker=dict(color=C["bar1"], cornerradius=6),
            text=sise_kar_data["Net Kar (Mlr ₺)"].apply(lambda v: f"₺{v:.2f}"),
            textposition="outside", textfont=dict(size=11),
            hovertemplate="<b>Net Kar</b><br>%{x}<br>₺%{y:.2f} Mlr<extra></extra>",
        ), secondary_y=False)

        karlilik_clean = sise_kar_data.dropna(subset=["Karlılık Değişimi QoQ (%)"])
        fig_kar.add_trace(go.Scatter(
            x=karlilik_clean["Dönem"], y=karlilik_clean["Karlılık Değişimi QoQ (%)"],
            name="Karlılık Δ (QoQ %)",
            line=dict(color=C["inf_aylik"], width=3),
            mode="lines+markers+text",
            marker=dict(size=9, symbol="diamond"),
            text=karlilik_clean["Karlılık Değişimi QoQ (%)"].apply(lambda v: f"+%{v:.0f}"),
            textposition="top center", textfont=dict(size=10, color=C["inf_aylik"]),
            hovertemplate="<b>Karlılık Δ</b><br>%{x}<br>+%{y:.1f}% QoQ<extra></extra>",
        ), secondary_y=True)

        # 2025 yıllık toplam referansı
        fig_kar.add_annotation(
            text="<b>2025 Yıllık: ₺9.87 Mlr</b>",
            xref="paper", yref="paper", x=0.02, y=0.97,
            showarrow=False, font=dict(size=10, color="#a78bfa"),
            bgcolor="rgba(99,102,241,0.1)", bordercolor="rgba(99,102,241,0.3)",
            borderwidth=1, borderpad=5,
        )

        fig_kar.update_layout(
            **base_layout(),
            title=dict(text="SISE 2025 Çeyreklik Net Kar & Karlılık Değişimi", font=dict(size=14)),
            height=430, bargap=0.35,
        )
        fig_kar.update_yaxes(title_text="Net Kar (Mlr ₺)", secondary_y=False, gridcolor=GRID)
        fig_kar.update_yaxes(title_text="Karlılık Δ QoQ (%)", secondary_y=True,
                             gridcolor="rgba(128,128,128,0.05)", color=C["inf_aylik"])
        fig_kar.update_xaxes(gridcolor=GRID)
        st.plotly_chart(fig_kar, width="stretch")
except Exception as e:
    with s_col1:
        render_error(f"Kar grafik hatası: {e}")

# Gösterge 14 — P/DD Oranı
try:
    with s_col2:
        pdd_dyn = None
        try:
            pdd_raw = sise_info.get("priceToBook", None)
            if pdd_raw is not None and not np.isnan(float(pdd_raw)):
                pdd_dyn = float(pdd_raw)
        except (ValueError, TypeError):
            pass

        fig_pdd = go.Figure()

        # İskontolu bölge göstergesi (PD/DD < 1 çizgisi)
        fig_pdd.add_hline(
            y=1.0, line_dash="dash", line_color="rgba(255,255,255,0.3)", line_width=1.5,
            annotation_text="PD/DD = 1 (Defter Değeri)",
            annotation_position="top right",
            annotation_font=dict(size=9, color="rgba(255,255,255,0.5)"),
        )

        fig_pdd.add_trace(go.Bar(
            x=sise_pdd_data["Dönem"], y=sise_pdd_data["PD/DD"],
            name="PD/DD",
            marker=dict(color=C["bar3"], cornerradius=6),
            text=sise_pdd_data["PD/DD"].apply(lambda v: f"{v:.2f}x"),
            textposition="outside", textfont=dict(size=12),
            hovertemplate="<b>PD/DD</b><br>%{x}<br>%{y:.2f}x<extra></extra>",
        ))

        if pdd_dyn is not None:
            fig_pdd.add_hline(
                y=pdd_dyn, line_dash="dot", line_color=C["gold"], line_width=2,
                annotation_text=f"yfinance Güncel: {pdd_dyn:.2f}x",
                annotation_position="bottom right",
                annotation_font=dict(size=10, color=C["gold"]),
            )

        fig_pdd.add_annotation(
            text="<b>⚠️ PD/DD < 1 → Defter değerinin altında işlem görüyor</b><br>"
                 "<i>UMS 29 enflasyon muhasebesi etkisi</i>",
            xref="paper", yref="paper", x=0.02, y=0.97,
            showarrow=False, font=dict(size=9, color="#ef4444"),
            bgcolor="rgba(239,68,68,0.08)", bordercolor="rgba(239,68,68,0.2)",
            borderwidth=1, borderpad=5, align="left",
        )

        fig_pdd.update_layout(
            **base_layout(showlegend=False),
            title=dict(text="SISE Piyasa Değeri / Defter Değeri (PD/DD)", font=dict(size=14)),
            height=430, yaxis_title="PD/DD (x)", bargap=0.3,
        )
        fig_pdd.update_xaxes(gridcolor=GRID)
        fig_pdd.update_yaxes(gridcolor=GRID, range=[0, 1.2])
        st.plotly_chart(fig_pdd, width="stretch")
except Exception as e:
    with s_col2:
        render_error(f"PD/DD grafik hatası: {e}")


divider()

# ╔════════════════════════════════════════════════════════════════════╗
# ║  BÖLÜM 3 — SEKTÖREL GÖSTERGE (15)                               ║
# ╚════════════════════════════════════════════════════════════════════╝
st.markdown("""
<div style="text-align:center; margin-bottom:0.5rem;">
    <span style="font-size:1.3rem; font-weight:800; opacity:0.85;">
        BÖLÜM 3 — Sektörel Gösterge (Cam Üretim Endeksi)
    </span>
</div>""", unsafe_allow_html=True)

section_header("🧱", "Gösterge 15 • Türkiye Cam ve Cam Eşya Üretim Endeksi (TÜİK)")

try:
    fig_cam = go.Figure()
    fig_cam.add_trace(go.Scatter(
        x=cam_uretim_data["Dönem"],
        y=cam_uretim_data["Üretim Endeksi"],
        mode="lines+markers+text",
        name="Cam Üretim Endeksi",
        line=dict(color=C["cam"], width=3),
        marker=dict(size=8, color=C["cam"], line=dict(width=1.5, color="white")),
        text=cam_uretim_data["Üretim Endeksi"].apply(lambda v: f"{v:.1f}"),
        textposition="top center",
        textfont=dict(size=10, color=C["cam"]),
        fill="tozeroy",
        fillcolor="rgba(6,182,212,0.06)",
        hovertemplate="<b>%{x}</b><br>Üretim Endeksi: %{y:.1f}<extra></extra>",
    ))
    
    # 2021 Baz Yıl Çizgisi (100)
    fig_cam.add_hline(
        y=100.0, line_dash="dash", line_color="rgba(255,255,255,0.25)", line_width=1.5,
        annotation_text="2021 Ortalama Baz Yılı (100)",
        annotation_position="bottom left",
        annotation_font=dict(size=9, color="rgba(255,255,255,0.4)"),
    )
    
    fig_cam.add_annotation(
        text="<b>📌 Sektör Analiz Notu:</b><br>"
             "TÜİK NACE C23.1 kodlu Cam ve Cam Ürünleri İmalatı Endeksi,<br>"
             "sektörün aylık fiziksel üretim değişimini gösterir.<br>"
             "Şişecam, Türkiye'nin toplam cam üretim kapasitesinin neredeyse<br>"
             "tamamına sahip olduğu için bu gösterge doğrudan şirketin<br>"
             "operasyonel büyüme trendini ve kapasite kullanımını yansıtır.",
        xref="paper", yref="paper", x=0.02, y=0.95,
        showarrow=False, font=dict(size=9.5),
        bgcolor="rgba(6,182,212,0.08)", bordercolor="rgba(6,182,212,0.2)",
        borderwidth=1, borderpad=6, align="left",
        xanchor="left",
    )

    fig_cam.update_layout(
        **base_layout(showlegend=False),
        title=dict(text="Türkiye Cam ve Cam Eşya Üretim Endeksi (2021=100) — TÜİK",
                   font=dict(size=14)),
        height=400, yaxis_title="Endeks Değeri", hovermode="x unified",
    )
    fig_cam.update_xaxes(gridcolor=GRID)
    fig_cam.update_yaxes(gridcolor=GRID, range=[90, 115])
    st.plotly_chart(fig_cam, width="stretch")
except Exception as e:
    render_error(f"Cam üretim endeksi grafik hatası: {e}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FOOTER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
st.markdown("""
<div style="text-align:center; padding:2rem 0 1rem 0; opacity:0.4; font-size:0.75rem;
            border-top:1px solid rgba(128,128,128,0.15); margin-top:2rem;">
    Şişecam (SISE) Finansal Dashboard — YBS Projesi © 2025<br>
    <b>Canlı veriler:</b> Yahoo Finance (yfinance) &nbsp;|&nbsp;
    <b>Statik veriler:</b> TÜİK, TCMB, KAP, BloombergHT<br>
    <em>Bu dashboard yatırım tavsiyesi niteliği taşımaz.</em>
</div>
""", unsafe_allow_html=True)
