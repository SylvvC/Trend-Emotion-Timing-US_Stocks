"""
Visualization Module — Trend-Emotion-Timing Framework (US Stocks).
Generates the signature TET scatter chart and time-series plots described in
Dr. Oliver Reiss's paper (Section 6, Figure 3).
"""

import io
import logging
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Colour palette matching the paper
_GREEN = "#c8f0c8"   # uptrend background
_RED = "#f5c6c6"     # downtrend background
_GOLD = "#FFD700"    # timing diagonals


class TETVisualizer:
    """Generates TET charts as matplotlib Figures or PNG bytes."""

    def __init__(self, figsize=(14, 10)):
        self.figsize = figsize

    # ── Primary: TET Scatter Chart (the "Figure 3" from the paper) ─────────

    def plot_tet_chart(
        self,
        results: Dict,          # {symbol: TETResult}
        title: str = "Trend–Emotion–Timing Chart",
        uptrend_threshold: float = 1 / 3,
        save_path: Optional[str] = None,
    ) -> plt.Figure:
        """
        2-D scatter chart with:
          X-axis : Anchored-Trend-Score  [-1, 1]
          Y-axis : Emotion-Index         [-1, 1]
          Green shading : up-trend zone  (ATS > 1/3)
          Red shading   : down-trend zone (ATS < -1/3)
          Gold diagonals: Timing = ±1.0
          Each stock plotted as an anchor symbol with a horizontal "rope"
          pointing to the current plain Trend-Score.
        """
        fig, ax = plt.subplots(figsize=self.figsize)

        # ── Background regions ──────────────────────────────────────────────
        ax.axvspan(uptrend_threshold, 1.0, color=_GREEN, alpha=0.4, label="Up-trend")
        ax.axvspan(-1.0, -uptrend_threshold, color=_RED, alpha=0.4, label="Down-trend")

        # ── Timing diagonal lines  (y = x ± 1) ─────────────────────────────
        x_line = np.linspace(-1, 1, 200)
        ax.plot(x_line, x_line + 1, color=_GOLD, lw=1.8, ls="--", label="Timing = ±1.0")
        ax.plot(x_line, x_line - 1, color=_GOLD, lw=1.8, ls="--")

        # ── Reference lines ─────────────────────────────────────────────────
        ax.axhline(0, color="black", lw=0.8, alpha=0.4)
        ax.axvline(0, color="black", lw=0.8, alpha=0.4)
        ax.axvline(uptrend_threshold, color="gray", lw=0.5, ls=":")
        ax.axvline(-uptrend_threshold, color="gray", lw=0.5, ls=":")

        # ── Plot each stock ─────────────────────────────────────────────────
        for symbol, res in results.items():
            ats = res.anchored_trend_score
            ei = res.emotion_index
            ts = res.trend_score        # plain trend score (for rope end)

            if any(v is None or (isinstance(v, float) and np.isnan(v))
                   for v in (ats, ei, ts)):
                continue

            # Anchor symbol: ⚓ drawn as circle + vertical stem + crossbar
            color = self._signal_color(res.signal)
            ax.annotate(
                "⚓",
                xy=(ats, ei),
                fontsize=11,
                ha="center", va="center",
                color=color,
                fontweight="bold",
            )

            # Rope: horizontal line from anchor (ats) to current trend-score (ts)
            if abs(ts - ats) > 0.01:
                ax.annotate(
                    "",
                    xy=(ts, ei),
                    xytext=(ats, ei),
                    arrowprops=dict(
                        arrowstyle="-",
                        color=color,
                        lw=1.2,
                    ),
                )
                # Small circle at rope end (current trend score position)
                ax.plot(ts, ei, "o", color=color, ms=5, alpha=0.8)

            # Ticker label below the anchor
            ax.text(
                ats, ei - 0.07, symbol,
                ha="center", va="top",
                fontsize=7.5, color="black",
                fontweight="bold",
            )

        # ── Axes formatting ─────────────────────────────────────────────────
        ax.set_xlim(-1.05, 1.05)
        ax.set_ylim(-1.15, 1.15)
        ax.set_xlabel("Anchored-Trend-Score", fontsize=12)
        ax.set_ylabel("Emotion-Index", fontsize=12)
        ax.set_title(title, fontsize=14, fontweight="bold")

        # Legend
        patches = [
            mpatches.Patch(color=_GREEN, alpha=0.5, label="Up-trend (ATS > 1/3)"),
            mpatches.Patch(color=_RED, alpha=0.5, label="Down-trend (ATS < -1/3)"),
            mpatches.Patch(color=_GOLD, label="Timing = ±1.0"),
            mpatches.Patch(color="green", label="STRONG_BUY / BUY"),
            mpatches.Patch(color="red", label="STRONG_SELL / SELL"),
            mpatches.Patch(color="gray", label="NEUTRAL"),
        ]
        ax.legend(handles=patches, loc="upper left", fontsize=8, framealpha=0.8)

        plt.tight_layout()
        if save_path:
            fig.savefig(save_path, dpi=150, bbox_inches="tight")
            logger.info(f"TET chart saved to {save_path}")
        return fig

    def plot_tet_chart_png(self, results: Dict, title: str = "TET Chart") -> bytes:
        """Return TET chart as PNG bytes (for FastAPI response)."""
        fig = self.plot_tet_chart(results, title=title)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        buf.seek(0)
        return buf.read()

    # ── Time-series chart for a single stock ────────────────────────────────

    def plot_time_series(
        self,
        symbol: str,
        dates: List[str],
        trend_history: List[Optional[float]],
        emotion_history: List[Optional[float]],
        anchored_trend_history: List[Optional[float]],
        timing_history: List[Optional[float]],
        save_path: Optional[str] = None,
    ) -> plt.Figure:
        """Four-panel time-series chart for a single stock."""
        fig, axes = plt.subplots(4, 1, figsize=(14, 14), sharex=True)
        dt = pd.to_datetime(dates)

        panels = [
            (anchored_trend_history, "Anchored-Trend-Score", "steelblue"),
            (emotion_history, "Emotion-Index", "darkorange"),
            (trend_history, "Trend-Score (plain)", "slateblue"),
            (timing_history, "Timing-Indicator", "darkgreen"),
        ]

        for ax, (data, label, color) in zip(axes, panels):
            vals = np.array([np.nan if v is None else v for v in data])
            ax.plot(dt, vals, color=color, lw=1.2)
            ax.axhline(0, color="black", lw=0.7, alpha=0.3)

            if label == "Timing-Indicator":
                ax.axhline(1.0, color="green", lw=1.0, ls="--", alpha=0.8, label="Buy threshold")
                ax.axhline(-1.0, color="red", lw=1.0, ls="--", alpha=0.8, label="Sell threshold")
                ax.fill_between(dt, vals, 1.0, where=(vals >= 1.0), alpha=0.2, color="green")
                ax.fill_between(dt, vals, -1.0, where=(vals <= -1.0), alpha=0.2, color="red")
                ax.legend(fontsize=8)

            ax.set_ylabel(label, fontsize=9)
            ax.set_ylim(-1.1, 1.1)
            ax.grid(True, alpha=0.2)

        axes[0].set_title(f"TET Analysis — {symbol}", fontsize=13, fontweight="bold")
        axes[-1].set_xlabel("Date", fontsize=10)
        plt.tight_layout()

        if save_path:
            fig.savefig(save_path, dpi=120, bbox_inches="tight")
        return fig

    def plot_time_series_png(
        self, symbol: str, dates, trend_history, emotion_history,
        anchored_trend_history, timing_history
    ) -> bytes:
        """Return time-series chart as PNG bytes."""
        fig = self.plot_time_series(
            symbol, dates, trend_history, emotion_history,
            anchored_trend_history, timing_history
        )
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
        plt.close(fig)
        buf.seek(0)
        return buf.read()

    # ── Portfolio chart ──────────────────────────────────────────────────────

    def plot_portfolio(
        self,
        weights: Dict[str, float],
        anchored_trends: Dict[str, float],
        volatilities: Dict[str, float],
        est_returns: Dict[str, float],
        save_path: Optional[str] = None,
    ) -> plt.Figure:
        """Horizontal bar chart of optimised portfolio weights."""
        symbols = sorted(weights, key=lambda s: weights[s], reverse=True)
        w = [weights[s] for s in symbols]
        colors = ["#2E8B57" if weights[s] > 0.01 else "#AAAAAA" for s in symbols]

        fig, ax = plt.subplots(figsize=(10, max(5, len(symbols) * 0.55)))
        bars = ax.barh(symbols, w, color=colors, edgecolor="white", height=0.6)

        for bar, sym in zip(bars, symbols):
            at = anchored_trends.get(sym, float("nan"))
            vol = volatilities.get(sym, float("nan"))
            er = est_returns.get(sym, float("nan"))
            label = (
                f"ATS={at:.0%}  Vol={vol:.1%}  Est.R={er:.1%}"
                if not any(np.isnan(v) for v in (at, vol, er))
                else ""
            )
            ax.text(bar.get_width() + 0.003, bar.get_y() + bar.get_height() / 2,
                    label, va="center", fontsize=7.5)

        ax.set_xlabel("Portfolio Weight", fontsize=11)
        ax.set_title("Optimised TET Portfolio Weights", fontsize=13, fontweight="bold")
        ax.set_xlim(0, max(w) * 1.6 if w else 1)
        ax.axvline(0, color="black", lw=0.5)
        plt.tight_layout()

        if save_path:
            fig.savefig(save_path, dpi=120, bbox_inches="tight")
        return fig

    def plot_portfolio_png(self, weights, anchored_trends, volatilities, est_returns) -> bytes:
        fig = self.plot_portfolio(weights, anchored_trends, volatilities, est_returns)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
        plt.close(fig)
        buf.seek(0)
        return buf.read()

    # ── Helpers ─────────────────────────────────────────────────────────────

    @staticmethod
    def _signal_color(signal: str) -> str:
        if signal in ("STRONG_BUY", "BUY"):
            return "#1a7a1a"
        if signal in ("STRONG_SELL", "SELL"):
            return "#cc1111"
        return "#555555"
