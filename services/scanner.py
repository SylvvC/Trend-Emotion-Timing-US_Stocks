"""
Market Scanner — runs TET analysis on a configurable universe of US stocks,
ranks them by Timing-Indicator and persists results to JSON.
"""

import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from core.config import config
from core.tet_analyzer import TETAnalyzer, TETResult
from services.notifier import TelegramNotifier

logger = logging.getLogger(__name__)


class MarketScanner:
    """
    Scans the configured universe, stores results and optionally sends
    Telegram alerts for STRONG_BUY / STRONG_SELL signals.

    Example:
        scanner = MarketScanner()
        results = scanner.run_scan()
        top = scanner.get_top_timing(results, n=10)
    """

    def __init__(
        self,
        universe: Optional[List[str]] = None,
        benchmark: Optional[str] = None,
        signal_file: Optional[str] = None,
        notify: bool = True,
    ):
        self.universe = universe or config.get_universe()
        self.benchmark = benchmark or config.DEFAULT_BENCHMARK
        self.signal_file = Path(signal_file or config.SIGNAL_HISTORY_FILE)
        self.notify = notify and bool(config.TELEGRAM_BOT_TOKEN)

        self.analyzer = TETAnalyzer(benchmark=self.benchmark)
        self.notifier = TelegramNotifier() if self.notify else None
        self._history: List[dict] = self._load_history()

    # ──────────────────────────────────────────────────────────────────────────

    def run_scan(self, force_refresh: bool = False) -> Dict[str, TETResult]:
        """
        Run TET analysis on all symbols in the universe.
        Returns dict of symbol → TETResult (only successful analyses).
        """
        logger.info(f"Scanning {len(self.universe)} symbols vs benchmark {self.benchmark}")
        start = time.time()

        # Force-refresh the benchmark cache first
        self.analyzer.data_processor.fetch_ohlcv(
            self.benchmark, force_refresh=force_refresh
        )
        self.analyzer._benchmark_df = None  # reset instance cache

        results = self.analyzer.analyze_batch(self.universe, include_history=False)
        elapsed = time.time() - start
        logger.info(f"Scan complete: {len(results)}/{len(self.universe)} symbols in {elapsed:.1f}s")

        self._persist_scan(results)

        if self.notify:
            self._send_alerts(results)

        return results

    # ── Ranking helpers ────────────────────────────────────────────────────────

    @staticmethod
    def get_top_timing(
        results: Dict[str, TETResult],
        n: int = 10,
        signal_filter: Optional[str] = None,
    ) -> List[dict]:
        """
        Return top-n stocks sorted by Timing-Indicator (descending = buy side).
        Optionally filter by signal type ("STRONG_BUY", "BUY", etc.).
        """
        rows = []
        for sym, res in results.items():
            if np.isnan(res.timing_indicator):
                continue
            if signal_filter and res.signal != signal_filter:
                continue
            rows.append(res.to_dict())

        rows.sort(key=lambda r: r.get("timing_indicator") or -99, reverse=True)
        return rows[:n]

    @staticmethod
    def get_uptrend_stocks(
        results: Dict[str, TETResult], threshold: float = 0.0
    ) -> List[dict]:
        """Stocks with positive anchored trend score (potential long candidates)."""
        candidates = [
            r.to_dict() for r in results.values()
            if not np.isnan(r.anchored_trend_score) and r.anchored_trend_score > threshold
        ]
        candidates.sort(key=lambda r: r.get("anchored_trend_score") or 0, reverse=True)
        return candidates

    @staticmethod
    def get_strong_signals(results: Dict[str, TETResult]) -> dict:
        """Return separate lists of STRONG_BUY and STRONG_SELL signals."""
        strong_buy = [
            r.to_dict() for r in results.values()
            if r.signal == "STRONG_BUY"
        ]
        strong_sell = [
            r.to_dict() for r in results.values()
            if r.signal == "STRONG_SELL"
        ]
        strong_buy.sort(key=lambda r: r.get("timing_indicator") or 0, reverse=True)
        strong_sell.sort(key=lambda r: r.get("timing_indicator") or 0)
        return {"strong_buy": strong_buy, "strong_sell": strong_sell}

    def get_market_summary(self, results: Dict[str, TETResult]) -> dict:
        """Aggregate market statistics for the scanned universe."""
        valid = [r for r in results.values() if not np.isnan(r.timing_indicator)]
        if not valid:
            return {}

        signals = [r.signal for r in valid]
        timings = [r.timing_indicator for r in valid]
        emotions = [r.emotion_index for r in valid if not np.isnan(r.emotion_index)]
        anchored = [r.anchored_trend_score for r in valid if not np.isnan(r.anchored_trend_score)]

        return {
            "universe_size": len(self.universe),
            "analyzed": len(valid),
            "strong_buy": signals.count("STRONG_BUY"),
            "buy": signals.count("BUY"),
            "neutral": signals.count("NEUTRAL"),
            "sell": signals.count("SELL"),
            "strong_sell": signals.count("STRONG_SELL"),
            "avg_timing": round(float(np.mean(timings)), 4),
            "avg_emotion": round(float(np.mean(emotions)), 4) if emotions else None,
            "avg_anchored_trend": round(float(np.mean(anchored)), 4) if anchored else None,
            "uptrend_pct": round(100 * sum(1 for a in anchored if a > 0) / max(len(anchored), 1), 1),
            "scan_time": datetime.now().isoformat(),
            "benchmark": self.benchmark,
        }

    def get_history(self, limit: int = 100) -> List[dict]:
        """Return last `limit` scan snapshots from history."""
        return self._history[-limit:]

    # ── Persistence ────────────────────────────────────────────────────────────

    def _persist_scan(self, results: Dict[str, TETResult]) -> None:
        scan_entry = {
            "timestamp": datetime.now().isoformat(),
            "benchmark": self.benchmark,
            "results": {sym: res.to_dict() for sym, res in results.items()},
        }
        self._history.append(scan_entry)
        # Trim
        max_records = config.MAX_HISTORY_RECORDS
        if len(self._history) > max_records:
            self._history = self._history[-max_records:]
        try:
            with open(self.signal_file, "w") as f:
                json.dump(self._history, f, indent=2, default=str)
        except Exception as e:
            logger.warning(f"Could not persist scan history: {e}")

    def _load_history(self) -> List[dict]:
        if not self.signal_file.exists():
            return []
        try:
            with open(self.signal_file) as f:
                return json.load(f)
        except Exception:
            return []

    # ── Notifications ──────────────────────────────────────────────────────────

    def _send_alerts(self, results: Dict[str, TETResult]) -> None:
        signals = self.get_strong_signals(results)
        buys = signals["strong_buy"]
        sells = signals["strong_sell"]

        if not buys and not sells:
            return

        lines = [f"📊 *TET US Scan — {datetime.now().strftime('%Y-%m-%d %H:%M')}*\n"]
        if buys:
            lines.append("🟢 *STRONG BUY*")
            for r in buys[:5]:
                lines.append(
                    f"  `{r['symbol']}` · Timing={r['timing_indicator']:.2f}"
                    f" · ATS={r['anchored_trend_score']:.2f}"
                    f" · Vol={r['historical_volatility']:.1%}"
                )
        if sells:
            lines.append("\n🔴 *STRONG SELL*")
            for r in sells[:5]:
                lines.append(
                    f"  `{r['symbol']}` · Timing={r['timing_indicator']:.2f}"
                    f" · ATS={r['anchored_trend_score']:.2f}"
                    f" · Vol={r['historical_volatility']:.1%}"
                )

        if self.notifier:
            self.notifier.send("\n".join(lines))
