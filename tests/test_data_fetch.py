import sys
import pathlib
import pytest

# Ensure project root is on sys.path so tests can import local modules
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from data_fetch import fetch_price_history, compute_beta

def test_fetch_price_history():
    df = fetch_price_history('SISE.IS', period='1mo', interval='1d')
    assert not df.empty

def test_compute_beta_smoke():
    b = compute_beta('SISE.IS', benchmark='^XU100', period='1y')
    assert b == b  # check not NaN

def test_fetch_fx():
    from data_fetch import fetch_fx
    df = fetch_fx('USDTRY=X', period='1mo')
    assert not df.empty

def test_fetch_gold_try():
    from data_fetch import fetch_gold_try
    df = fetch_gold_try(period='1mo')
    assert 'GOLD_TRY' in df.columns
