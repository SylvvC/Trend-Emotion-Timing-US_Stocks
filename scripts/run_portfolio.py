#!/usr/bin/env python
"""
CLI portfolio optimizer.

Usage:
    python scripts/run_portfolio.py
    python scripts/run_portfolio.py --universe dow30 --min-trend 0.2
    python scripts/run_portfolio.py --save portfolio.png
"""

import argparse
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import config
from core.tet_analyzer import TETAnalyzer
from services.portfolio_optimizer import PortfolioOptimizer
from core.visualization import TETVisualizer

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)-7s  %(message)s")


def main():
    parser = argparse.ArgumentParser(description="TET US Portfolio Optimizer")
    parser.add_argument("--universe", default="ai_all",
                        choices=[
                            "dow30", "nasdaq100", "sp500tech", "energy",
                            "ai_upstream", "ai_midstream", "ai_downstream",
                            "ai_all", "broad_tech",
                        ])
    parser.add_argument("--benchmark", default=None)
    parser.add_argument("--min-trend", type=float, default=0.0,
                        help="Minimum anchored trend score to include in portfolio")
    parser.add_argument("--max-weight", type=float, default=0.30,
                        help="Maximum weight for any single position")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--save", default=None, help="Save portfolio chart to this PNG path")
    args = parser.parse_args()

    symbols = config.get_universe(args.universe)
    bench = args.benchmark or config.DEFAULT_BENCHMARK

    print(f"\n{'='*65}")
    print(f"  TET Portfolio Optimizer  |  Universe: {args.universe} ({len(symbols)} stocks)")
    print(f"  Benchmark: {bench}  |  Min ATS: {args.min_trend:.0%}  |  Max Weight: {args.max_weight:.0%}")
    print(f"{'='*65}\n")

    print("Step 1/2 — Running TET analysis…")
    analyzer = TETAnalyzer(benchmark=bench)
    tet_results = analyzer.analyze_batch(symbols, include_history=False)
    print(f"  {len(tet_results)} stocks analyzed\n")

    print("Step 2/2 — Optimizing portfolio weights…")
    opt = PortfolioOptimizer(min_trend=args.min_trend, max_weight=args.max_weight)
    result = opt.optimize(tet_results)

    print("\nOptimized Portfolio:")
    print(result.summary_table().to_string(index=False))
    print(f"\n  Portfolio Return: {result.portfolio_return:.1%}")
    print(f"  Portfolio Risk:   {result.portfolio_risk:.1%}")
    print(f"  Sharpe Ratio:     {result.sharpe_ratio:.2f}")

    if args.save:
        viz = TETVisualizer()
        viz.plot_portfolio(result.weights, result.anchored_trends,
                           result.volatilities, result.estimated_returns,
                           save_path=args.save)
        print(f"\nChart saved to {args.save}")


if __name__ == "__main__":
    main()
