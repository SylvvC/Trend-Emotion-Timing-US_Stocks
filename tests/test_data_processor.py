"""
Unit tests for USDataProcessor — validates data shape, types, and caching.
Network calls are skipped if yfinance cannot reach Yahoo Finance.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
import pytest
from pathlib import Path
from core.data_processor import USDataProcessor


@pytest.fixture(scope="module")
def dp(tmp_path_factory):
    cache = tmp_path_factory.mktemp("cache")
    return USDataProcessor(cache_dir=str(cache))


@pytest.mark.network
def test_fetch_ohlcv_shape(dp):
    df = dp.fetch_ohlcv("SPY", lookback_days=400)
    if df.empty:
        pytest.skip("Network unavailable")
    assert set(["Open", "High", "Low", "Close", "Volume"]).issubset(df.columns)
    assert len(df) > 200
    assert df.index.dtype == "datetime64[ns]", "Index should be timezone-naive datetime"


@pytest.mark.network
def test_fetch_ohlcv_positive_prices(dp):
    df = dp.fetch_ohlcv("AAPL", lookback_days=400)
    if df.empty:
        pytest.skip("Network unavailable")
    assert (df["Close"] > 0).all()
    assert (df["High"] >= df["Low"]).all()


@pytest.mark.network
def test_fetch_ohlcv_caching(dp):
    """Second fetch should use cache (no network call if cache fresh)."""
    df1 = dp.fetch_ohlcv("MSFT", lookback_days=400)
    if df1.empty:
        pytest.skip("Network unavailable")
    df2 = dp.fetch_ohlcv("MSFT", lookback_days=400)
    assert len(df1) == len(df2)


@pytest.mark.network
def test_get_hlc_arrays(dp):
    h, l, c = dp.get_hlc_arrays("AAPL", lookback_days=400)
    if len(c) == 0:
        pytest.skip("Network unavailable")
    assert len(h) == len(l) == len(c)
    assert np.all(h >= l)
    assert np.all(c > 0)


@pytest.mark.network
def test_historical_volatility_positive(dp):
    vol = dp.get_historical_volatility("AAPL", lookback_days=600)
    if np.isnan(vol):
        pytest.skip("Network unavailable or insufficient data")
    assert 0 < vol < 2.0, f"Volatility {vol} out of expected range"


@pytest.mark.network
def test_correlation_matrix_symmetric(dp):
    symbols = ["AAPL", "MSFT", "GOOGL"]
    corr = dp.get_return_correlation_matrix(symbols, lookback_weeks=26)
    if corr.empty:
        pytest.skip("Network unavailable")
    assert corr.shape == (3, 3)
    np.testing.assert_allclose(corr.values, corr.values.T, atol=1e-10)
    assert np.allclose(np.diag(corr.values), 1.0)


def test_cache_path_deterministic(dp):
    p1 = dp._cache_path("AAPL", 900)
    p2 = dp._cache_path("AAPL", 900)
    assert p1 == p2


def test_cache_path_different_for_different_params(dp):
    p1 = dp._cache_path("AAPL", 900)
    p2 = dp._cache_path("MSFT", 900)
    p3 = dp._cache_path("AAPL", 600)
    assert p1 != p2
    assert p1 != p3
