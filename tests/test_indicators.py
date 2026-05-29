"""
Unit tests for TechnicalIndicators — verify the 40-indicator TrendScore
and 12-oscillator EmotionIndex produce values in the correct ranges.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pytest
from core.technical_indicators import TechnicalIndicators

RNG = np.random.default_rng(42)
N = 1000  # Enough data for all indicators


def make_price_series(n=N, drift=0.0001, vol=0.015):
    """Simulate a log-normal price series."""
    log_ret = RNG.normal(drift, vol, n)
    prices = 100 * np.exp(np.cumsum(log_ret))
    return prices


@pytest.fixture(scope="module")
def ti():
    return TechnicalIndicators(enable_enhanced_indicators=False)


@pytest.fixture(scope="module")
def ohlc():
    c = make_price_series()
    h = c * (1 + np.abs(RNG.normal(0, 0.005, N)))
    l = c * (1 - np.abs(RNG.normal(0, 0.005, N)))
    return h, l, c


class TestTrendScore:
    def test_range(self, ti, ohlc):
        _, _, c = ohlc
        ts = ti.calculate_trend_score(c)
        valid = ts[~np.isnan(ts)]
        assert len(valid) > 0, "No valid TrendScore values"
        assert np.all(valid >= -1.001), f"min={valid.min()}"
        assert np.all(valid <= 1.001), f"max={valid.max()}"

    def test_length_equals_input(self, ti, ohlc):
        _, _, c = ohlc
        ts = ti.calculate_trend_score(c)
        assert len(ts) == len(c)

    def test_insufficient_data_returns_nan(self, ti):
        short = make_price_series(100)
        ts = ti.calculate_trend_score(short)
        assert np.all(np.isnan(ts)), "Short data should return all NaN"

    def test_trending_up_positive(self, ti):
        prices = np.linspace(100, 200, N)
        ts = ti.calculate_trend_score(prices)
        valid = ts[~np.isnan(ts)]
        assert np.mean(valid) > 0.3, "Clearly uptrending series should have positive TrendScore"

    def test_trending_down_negative(self, ti):
        prices = np.linspace(200, 100, N)
        ts = ti.calculate_trend_score(prices)
        valid = ts[~np.isnan(ts)]
        assert np.mean(valid) < -0.3, "Clearly downtrending series should have negative TrendScore"


class TestEmotionIndex:
    def test_range(self, ti, ohlc):
        h, l, c = ohlc
        ei = ti.calculate_emotion_index(h, l, c)
        valid = ei[~np.isnan(ei)]
        assert len(valid) > 0
        assert np.all(valid >= -1.001), f"min={valid.min()}"
        assert np.all(valid <= 1.001), f"max={valid.max()}"

    def test_overbought_signal(self, ti):
        """A stock near its recent highs should have positive emotion."""
        prices = np.linspace(100, 200, N)
        h = prices * 1.002
        l = prices * 0.998
        ei = ti.calculate_emotion_index(h, l, prices)
        valid = ei[~np.isnan(ei)]
        assert np.mean(valid[-50:]) > 0, "Near highs should be overbought (positive emotion)"

    def test_oversold_signal(self, ti):
        """A stock near its recent lows should have negative emotion."""
        prices = np.linspace(200, 100, N)
        h = prices * 1.002
        l = prices * 0.998
        ei = ti.calculate_emotion_index(h, l, prices)
        valid = ei[~np.isnan(ei)]
        assert np.mean(valid[-50:]) < 0, "Near lows should be oversold (negative emotion)"


class TestRatioTrendScore:
    def test_returns_tuple(self, ti, ohlc):
        _, _, c = ohlc
        bench = make_price_series()
        ratio, ratio_ts = ti.calculate_ratio_trend_score(c, bench)
        assert len(ratio) == len(c)
        assert len(ratio_ts) == len(c)

    def test_ratio_range(self, ti, ohlc):
        _, _, c = ohlc
        bench = make_price_series()
        _, ratio_ts = ti.calculate_ratio_trend_score(c, bench)
        valid = ratio_ts[~np.isnan(ratio_ts)]
        assert np.all(valid >= -1.001) and np.all(valid <= 1.001)


class TestJointTrendScore:
    def test_same_sign_gives_min_abs(self, ti):
        t1 = np.array([0.6, -0.4, 0.0])
        t2 = np.array([0.8, -0.9, 0.5])
        j = ti.calculate_joint_trend_score(t1, t2)
        assert j[0] == pytest.approx(0.6)
        assert j[1] == pytest.approx(-0.4)
        assert j[2] == pytest.approx(0.0)

    def test_opposite_sign_gives_zero(self, ti):
        t1 = np.array([0.7, -0.3])
        t2 = np.array([-0.5, 0.6])
        j = ti.calculate_joint_trend_score(t1, t2)
        assert j[0] == pytest.approx(0.0)
        assert j[1] == pytest.approx(0.0)
