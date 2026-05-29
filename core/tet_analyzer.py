"""
TET Analyzer — orchestrates all Trend-Emotion-Timing calculations for a US stock.

Workflow for a single symbol
─────────────────────────────
1. Fetch OHLCV data
2. Calculate Trend-Score  (40 indicators on the stock's close prices)
3. Calculate Benchmark Trend-Score  (40 indicators on stock / benchmark ratio)
4. Combine → Joint Trend-Score
5. Calculate Emotion-Index  (12 oscillators)
6. Anchor Trend-Score at low-emotion crossing points → Anchored-Trend-Score
7. Derive Timing-Indicator = AnchoredTrend − EmotionIndex
8. Compute historical volatility for portfolio use
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from .config import config
from .technical_indicators import TechnicalIndicators
from .anchoring_mechanism import AnchoringMechanism
from .data_processor import USDataProcessor

logger = logging.getLogger(__name__)


@dataclass
class TETResult:
    """Complete TET analysis result for one symbol at the latest date."""
    symbol: str
    timestamp: str

    # Scalar metrics (latest bar)
    trend_score: float = float("nan")
    ratio_trend_score: float = float("nan")
    joint_trend_score: float = float("nan")
    emotion_index: float = float("nan")
    anchored_trend_score: float = float("nan")
    timing_indicator: float = float("nan")
    historical_volatility: float = float("nan")

    # Derived
    signal: str = "NEUTRAL"       # STRONG_BUY | BUY | NEUTRAL | SELL | STRONG_SELL
    estimated_return: float = float("nan")  # volatility × anchored_trend (paper §7.1)

    # Full arrays (for charting)
    trend_history: List[float] = field(default_factory=list)
    emotion_history: List[float] = field(default_factory=list)
    anchored_trend_history: List[float] = field(default_factory=list)
    timing_history: List[float] = field(default_factory=list)
    dates: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "timestamp": self.timestamp,
            "trend_score": round(self.trend_score, 4) if not np.isnan(self.trend_score) else None,
            "ratio_trend_score": round(self.ratio_trend_score, 4) if not np.isnan(self.ratio_trend_score) else None,
            "joint_trend_score": round(self.joint_trend_score, 4) if not np.isnan(self.joint_trend_score) else None,
            "emotion_index": round(self.emotion_index, 4) if not np.isnan(self.emotion_index) else None,
            "anchored_trend_score": round(self.anchored_trend_score, 4) if not np.isnan(self.anchored_trend_score) else None,
            "timing_indicator": round(self.timing_indicator, 4) if not np.isnan(self.timing_indicator) else None,
            "historical_volatility": round(self.historical_volatility, 4) if not np.isnan(self.historical_volatility) else None,
            "signal": self.signal,
            "estimated_return": round(self.estimated_return, 4) if not np.isnan(self.estimated_return) else None,
        }


class TETAnalyzer:
    """
    Runs the complete Trend-Emotion-Timing pipeline for US stocks.

    Example:
        analyzer = TETAnalyzer()
        result = analyzer.analyze("AAPL")
        print(result.signal, result.timing_indicator)
    """

    def __init__(
        self,
        benchmark: Optional[str] = None,
        lookback_days: Optional[int] = None,
        max_anchor_hold_bars: int = 250,
    ):
        self.benchmark = benchmark or config.DEFAULT_BENCHMARK
        self.lookback_days = lookback_days or config.LOOKBACK_DAYS
        self.max_anchor_hold_bars = max_anchor_hold_bars

        self.data_processor = USDataProcessor()
        self.ti = TechnicalIndicators(enable_enhanced_indicators=False)
        self.anchoring = AnchoringMechanism(max_anchor_hold_bars=max_anchor_hold_bars)

        # Cache benchmark data so it's fetched only once per session
        self._benchmark_close: Optional[np.ndarray] = None
        self._benchmark_dates: Optional[pd.DatetimeIndex] = None

    # ──────────────────────────────────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────────────────────────────────

    def analyze(self, symbol: str, include_history: bool = True) -> Optional[TETResult]:
        """
        Full TET analysis for a single symbol.  Returns None if data is insufficient.
        """
        try:
            df_stock = self.data_processor.fetch_ohlcv(symbol, self.lookback_days)
            if df_stock.empty or len(df_stock) < 600:
                logger.warning(f"{symbol}: insufficient data ({len(df_stock)} rows)")
                return None

            df_bench = self._get_benchmark_df()
            if df_bench is None or df_bench.empty:
                logger.warning(f"Benchmark {self.benchmark} unavailable")
                return None

            # Align stock and benchmark on common dates
            df_stock, df_bench = self._align_dataframes(df_stock, df_bench)
            if len(df_stock) < 512:
                logger.warning(f"{symbol}: only {len(df_stock)} aligned rows")
                return None

            close = df_stock["Close"].values.astype(np.float64)
            high = df_stock["High"].values.astype(np.float64)
            low = df_stock["Low"].values.astype(np.float64)
            bench_close = df_bench["Close"].values.astype(np.float64)

            # 1. Trend scores
            trend = self.ti.calculate_trend_score(close)
            _, ratio_trend = self.ti.calculate_ratio_trend_score(close, bench_close)
            joint = self.ti.calculate_joint_trend_score(trend, ratio_trend)

            # 2. Emotion index
            emotion = self.ti.calculate_emotion_index(high, low, close)

            # 3. Anchored trend + timing
            anchored = self.anchoring.calculate_anchored_trend_score(joint, emotion)
            timing = self.anchoring.calculate_timing_indicator(anchored, emotion)

            # 4. Historical volatility
            hist_vol = self.data_processor.get_historical_volatility(symbol, lookback_days=self.lookback_days)

            # 5. Latest values
            latest = self._last_valid(timing)
            latest_anchored = self._last_valid(anchored)
            latest_emotion = self._last_valid(emotion)
            latest_trend = self._last_valid(trend)
            latest_ratio_trend = self._last_valid(ratio_trend)
            latest_joint = self._last_valid(joint)

            signal = self.anchoring.get_signal_interpretation(latest if not np.isnan(latest) else 0.0)

            est_return = (hist_vol * latest_anchored
                          if not (np.isnan(hist_vol) or np.isnan(latest_anchored))
                          else float("nan"))

            result = TETResult(
                symbol=symbol,
                timestamp=df_stock.index[-1].strftime("%Y-%m-%d"),
                trend_score=latest_trend,
                ratio_trend_score=latest_ratio_trend,
                joint_trend_score=latest_joint,
                emotion_index=latest_emotion,
                anchored_trend_score=latest_anchored,
                timing_indicator=latest,
                historical_volatility=hist_vol,
                signal=signal,
                estimated_return=est_return,
            )

            if include_history:
                dates = df_stock.index.strftime("%Y-%m-%d").tolist()
                result.dates = dates
                result.trend_history = self._array_to_list(joint)
                result.emotion_history = self._array_to_list(emotion)
                result.anchored_trend_history = self._array_to_list(anchored)
                result.timing_history = self._array_to_list(timing)

            return result

        except Exception as e:
            logger.exception(f"{symbol}: analysis failed — {e}")
            return None

    def analyze_batch(
        self,
        symbols: List[str],
        include_history: bool = False,
    ) -> Dict[str, TETResult]:
        """Analyse multiple symbols, returning only successful results."""
        results: Dict[str, TETResult] = {}
        for sym in symbols:
            res = self.analyze(sym, include_history=include_history)
            if res is not None:
                results[sym] = res
            else:
                logger.info(f"{sym}: skipped (no result)")
        return results

    # ──────────────────────────────────────────────────────────────────────────
    # Helpers
    # ──────────────────────────────────────────────────────────────────────────

    def _get_benchmark_df(self) -> Optional[pd.DataFrame]:
        """Fetch benchmark data, using instance-level cache."""
        if self._benchmark_close is None:
            df = self.data_processor.fetch_ohlcv(self.benchmark, self.lookback_days)
            if df is None or df.empty:
                return None
            self._benchmark_df = df
        return getattr(self, "_benchmark_df", None)

    def _align_dataframes(
        self, df_stock: pd.DataFrame, df_bench: pd.DataFrame
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Inner-join on trading dates."""
        common_idx = df_stock.index.intersection(df_bench.index)
        return df_stock.loc[common_idx], df_bench.loc[common_idx]

    @staticmethod
    def _last_valid(arr: np.ndarray) -> float:
        """Return the last non-NaN value in an array."""
        valid = arr[~np.isnan(arr)]
        return float(valid[-1]) if len(valid) > 0 else float("nan")

    @staticmethod
    def _array_to_list(arr: np.ndarray) -> List[float]:
        """Convert numpy array to Python list, replacing NaN with None."""
        return [None if np.isnan(v) else round(float(v), 4) for v in arr]
