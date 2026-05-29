"""
Portfolio Optimizer — implements §7 of Dr. Oliver Reiss's paper.

Methodology:
  Return_i  ≈ Volatility_i × AnchoredTrendScore_i  (§7.1)
  Maximize  T(ω) = Σ(ωi * Ri) / Risk(ω)           (§7.2, Sharpe-like ratio)
  Subject to  Σωi = 1,  ωi ≥ 0
  Risk(ω)   = sqrt(ω' C ω)  where C is the weekly return covariance matrix

The optimization is a standard maximum-Sharpe-ratio portfolio (long-only).
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.optimize import minimize, LinearConstraint, Bounds

from core.config import config
from core.tet_analyzer import TETAnalyzer, TETResult
from core.data_processor import USDataProcessor

logger = logging.getLogger(__name__)


@dataclass
class PortfolioResult:
    """Output of portfolio optimization."""
    weights: Dict[str, float] = field(default_factory=dict)          # ωi
    anchored_trends: Dict[str, float] = field(default_factory=dict)  # ATS_i
    volatilities: Dict[str, float] = field(default_factory=dict)     # σ_i
    estimated_returns: Dict[str, float] = field(default_factory=dict) # R_i
    portfolio_return: float = float("nan")   # Σ ωi * Ri
    portfolio_risk: float = float("nan")     # portfolio std
    sharpe_ratio: float = float("nan")       # T(ω)
    timestamp: str = ""

    def to_dict(self) -> dict:
        return {
            "weights": {k: round(v, 4) for k, v in self.weights.items()},
            "anchored_trends": {k: round(v, 4) for k, v in self.anchored_trends.items()},
            "volatilities": {k: round(v, 4) for k, v in self.volatilities.items()},
            "estimated_returns": {k: round(v, 4) for k, v in self.estimated_returns.items()},
            "portfolio_return": round(self.portfolio_return, 4),
            "portfolio_risk": round(self.portfolio_risk, 4),
            "sharpe_ratio": round(self.sharpe_ratio, 4),
            "timestamp": self.timestamp,
        }

    def summary_table(self) -> pd.DataFrame:
        """Printable summary DataFrame matching Figure 4 in the paper."""
        rows = []
        for sym in sorted(self.weights, key=lambda s: self.weights[s], reverse=True):
            rows.append({
                "Ticker": sym,
                "Anchored Trend": f"{self.anchored_trends.get(sym, float('nan')):.0%}",
                "Volatility": f"{self.volatilities.get(sym, float('nan')):.1%}",
                "Est. Return": f"{self.estimated_returns.get(sym, float('nan')):.1%}",
                "Weight": f"{self.weights.get(sym, 0):.1%}",
            })
        df = pd.DataFrame(rows)
        # Portfolio summary row
        summary = pd.DataFrame([{
            "Ticker": "Optimized Portfolio",
            "Anchored Trend": "",
            "Volatility": f"{self.portfolio_risk:.1%}",
            "Est. Return": f"{self.portfolio_return:.1%}",
            "Weight": "100.0%",
        }])
        return pd.concat([df, summary], ignore_index=True)


class PortfolioOptimizer:
    """
    Builds an optimal trend-following portfolio using the TET framework.

    Example:
        opt = PortfolioOptimizer()
        result = opt.optimize(tet_results)
        print(result.summary_table())
    """

    def __init__(
        self,
        min_trend: Optional[float] = None,
        max_weight: Optional[float] = None,
        corr_weeks: Optional[int] = None,
    ):
        self.min_trend = min_trend if min_trend is not None else config.PORTFOLIO_MIN_TREND
        self.max_weight = max_weight if max_weight is not None else config.PORTFOLIO_MAX_WEIGHT
        self.corr_weeks = corr_weeks or config.PORTFOLIO_CORR_WEEKS
        self.data_processor = USDataProcessor()

    # ──────────────────────────────────────────────────────────────────────────

    def optimize(
        self,
        tet_results: Dict[str, TETResult],
        min_trend_override: Optional[float] = None,
    ) -> PortfolioResult:
        """
        Run portfolio optimization given pre-computed TET results.

        Args:
            tet_results: dict of symbol → TETResult from TETAnalyzer.analyze_batch
            min_trend_override: override the minimum anchored-trend filter
        """
        min_trend = min_trend_override if min_trend_override is not None else self.min_trend

        # 1. Filter: only stocks with positive anchored trend
        eligible = {
            sym: res for sym, res in tet_results.items()
            if (not np.isnan(res.anchored_trend_score)
                and res.anchored_trend_score > min_trend
                and not np.isnan(res.historical_volatility)
                and res.historical_volatility > 0)
        }
        if len(eligible) < 2:
            logger.warning("Fewer than 2 eligible stocks — returning equal-weight portfolio")
            return self._fallback_equal_weight(eligible or tet_results)

        symbols = list(eligible.keys())
        logger.info(f"Optimizing portfolio with {len(symbols)} eligible stocks")

        # 2. Estimated returns vector  R_i = σ_i × ATS_i
        returns = np.array([
            eligible[s].historical_volatility * eligible[s].anchored_trend_score
            for s in symbols
        ])

        # 3. Covariance matrix
        cov_df = self.data_processor.get_covariance_matrix(
            symbols, lookback_weeks=self.corr_weeks
        )
        cov_df = cov_df.reindex(index=symbols, columns=symbols).fillna(0)
        C = cov_df.values

        # Ensure positive semi-definiteness
        C = self._ensure_psd(C)

        # 4. Optimise T(ω) = Σ(ωi Ri) / sqrt(ω' C ω)
        weights = self._maximize_sharpe(returns, C, symbols)

        # 5. Compute portfolio metrics
        port_return = float(np.dot(weights, returns))
        port_risk = float(np.sqrt(weights @ C @ weights))
        sharpe = port_return / port_risk if port_risk > 1e-9 else float("nan")

        result = PortfolioResult(
            weights={sym: round(float(w), 4) for sym, w in zip(symbols, weights)},
            anchored_trends={s: eligible[s].anchored_trend_score for s in symbols},
            volatilities={s: eligible[s].historical_volatility for s in symbols},
            estimated_returns={s: float(r) for s, r in zip(symbols, returns)},
            portfolio_return=port_return,
            portfolio_risk=port_risk,
            sharpe_ratio=sharpe,
            timestamp=pd.Timestamp.now().isoformat(),
        )
        logger.info(
            f"Portfolio: Return={port_return:.1%}  Risk={port_risk:.1%}  Sharpe={sharpe:.2f}"
        )
        return result

    # ──────────────────────────────────────────────────────────────────────────
    # Optimization core
    # ──────────────────────────────────────────────────────────────────────────

    def _maximize_sharpe(
        self, returns: np.ndarray, cov: np.ndarray, symbols: List[str]
    ) -> np.ndarray:
        """
        Maximize T(ω) = Σ(ωi Ri) / sqrt(ω'Cω) subject to Σωi=1, 0≤ωi≤max_weight.
        Uses the standard technique: maximize R'y  s.t.  y'Cy = 1, then ω = y/Σy.
        """
        n = len(symbols)
        max_w = self.max_weight

        def neg_sharpe(w: np.ndarray) -> float:
            port_ret = float(np.dot(w, returns))
            variance = float(w @ cov @ w)
            port_risk = np.sqrt(max(variance, 1e-12))
            return -port_ret / port_risk

        def neg_sharpe_grad(w: np.ndarray) -> np.ndarray:
            port_ret = float(np.dot(w, returns))
            variance = float(w @ cov @ w)
            port_risk = np.sqrt(max(variance, 1e-12))
            grad_ret = returns
            grad_risk = (cov @ w) / port_risk
            return -(grad_ret * port_risk - port_ret * grad_risk) / (port_risk ** 2)

        # Initial: equal weight
        w0 = np.ones(n) / n

        constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
        bounds = Bounds(lb=0.0, ub=max_w)

        result = minimize(
            neg_sharpe,
            w0,
            jac=neg_sharpe_grad,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={"maxiter": 1000, "ftol": 1e-9},
        )

        if result.success:
            w = np.clip(result.x, 0, max_w)
            w_sum = w.sum()
            if w_sum > 1e-9:
                return w / w_sum
            logger.warning("Optimization produced zero weights; falling back to equal weight")

        # Fallback: equal weight
        logger.warning(f"Optimization did not converge: {result.message}")
        return np.ones(n) / n

    @staticmethod
    def _ensure_psd(C: np.ndarray, eps: float = 1e-6) -> np.ndarray:
        """Force a covariance matrix to be positive semi-definite."""
        eigvals, eigvecs = np.linalg.eigh(C)
        eigvals = np.maximum(eigvals, eps)
        return eigvecs @ np.diag(eigvals) @ eigvecs.T

    @staticmethod
    def _fallback_equal_weight(results: Dict[str, TETResult]) -> PortfolioResult:
        symbols = list(results.keys())
        if not symbols:
            return PortfolioResult()
        w = 1.0 / len(symbols)
        return PortfolioResult(
            weights={s: w for s in symbols},
            anchored_trends={s: results[s].anchored_trend_score for s in symbols},
            volatilities={s: results[s].historical_volatility for s in symbols},
            estimated_returns={s: results[s].estimated_return for s in symbols},
            timestamp=pd.Timestamp.now().isoformat(),
        )
