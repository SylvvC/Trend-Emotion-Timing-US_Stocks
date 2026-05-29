"""
Unit tests for AnchoringMechanism.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pytest
from core.anchoring_mechanism import AnchoringMechanism


@pytest.fixture
def anchoring():
    return AnchoringMechanism(max_anchor_hold_bars=50)


def test_anchored_trend_updates_on_sign_change(anchoring):
    """Anchored trend should update exactly when emotion changes sign."""
    # Emotion: positive then negative then positive
    emotion = np.array([0.3, 0.2, 0.1, -0.1, -0.2, 0.1, 0.2])
    trend = np.array([0.5, 0.6, 0.7, 0.8, 0.4, 0.3, 0.6])
    ats = anchoring.calculate_anchored_trend_score(trend, emotion)

    # First value is always set
    assert ats[0] == pytest.approx(trend[0])
    # Sign change at index 3 (emotion goes negative) — should update
    assert ats[3] == pytest.approx(trend[3])
    # Sign change back at index 5 — should update
    assert ats[5] == pytest.approx(trend[5])
    # Holds between sign changes
    assert ats[4] == pytest.approx(ats[3])


def test_anchored_trend_range(anchoring):
    """Anchored trend score must stay within [-1, 1] bounds."""
    rng = np.random.default_rng(0)
    n = 500
    trend = np.clip(rng.normal(0, 0.4, n), -1, 1)
    emotion = np.sin(np.linspace(0, 10 * np.pi, n)) * 0.8
    ats = anchoring.calculate_anchored_trend_score(trend, emotion)
    valid = ats[~np.isnan(ats)]
    assert np.all(valid >= -1.001) and np.all(valid <= 1.001)


def test_timing_indicator_formula(anchoring):
    """Timing = Anchored Trend − Emotion."""
    trend = np.array([0.8, 0.8, 0.8])
    emotion = np.array([0.3, -0.1, -0.5])
    ats = anchoring.calculate_anchored_trend_score(trend, emotion)
    timing = anchoring.calculate_timing_indicator(ats, emotion)
    expected = ats - emotion
    np.testing.assert_allclose(timing, expected)


def test_timing_indicator_range(anchoring):
    """Timing indicator must be in [-2, 2]."""
    rng = np.random.default_rng(1)
    n = 500
    trend = np.clip(rng.normal(0, 0.4, n), -1, 1)
    emotion = np.clip(rng.normal(0, 0.3, n), -1, 1)
    ats = anchoring.calculate_anchored_trend_score(trend, emotion)
    timing = anchoring.calculate_timing_indicator(ats, emotion)
    valid = timing[~np.isnan(timing)]
    assert np.all(valid >= -2.001) and np.all(valid <= 2.001)


def test_signal_interpretation():
    anchoring = AnchoringMechanism()
    assert anchoring.get_signal_interpretation(1.5) == "STRONG_BUY"
    assert anchoring.get_signal_interpretation(-1.5) == "STRONG_SELL"
    assert anchoring.get_signal_interpretation(0.7) == "BUY"
    assert anchoring.get_signal_interpretation(-0.7) == "SELL"
    assert anchoring.get_signal_interpretation(0.2) == "NEUTRAL"


def test_max_anchor_hold_bars_forces_update():
    """Anchored trend must update after max_anchor_hold_bars even without sign change."""
    anchoring = AnchoringMechanism(max_anchor_hold_bars=5)
    # Emotion always positive — no sign change, so only expiry can force update
    emotion = np.full(20, 0.3)
    trend = np.linspace(0.1, 0.9, 20)
    ats = anchoring.calculate_anchored_trend_score(trend, emotion)
    # At bar 6 (index 5+1=6) the anchor should have been renewed
    # We verify that ats is not stuck at ats[0] forever
    assert not np.all(ats[~np.isnan(ats)] == ats[0])
