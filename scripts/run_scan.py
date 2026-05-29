#!/usr/bin/env python
"""
CLI scanner — runs TET analysis and prints a ranked table.

Usage:
    python scripts/run_scan.py
    python scripts/run_scan.py --universe nasdaq100
    python scripts/run_scan.py --universe dow30 --refresh
    python scripts/run_scan.py --symbol AAPL
"""

import argparse
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import config
from core.tet_analyzer import TETAnalyzer
from services.scanner import MarketScanner

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s  %(name)s — %(message)s",
)


def main():
    parser = argparse.ArgumentParser(description="TET US Stock Scanner")
    parser.add_argument("--universe", default="ai_all",
                        choices=[
                            "dow30", "nasdaq100", "sp500tech", "energy",
                            "ai_upstream", "ai_midstream", "ai_downstream",
                            "ai_all", "broad_tech",
                        ],
                        help="Stock universe to scan")
    parser.add_argument("--benchmark", default=None, help="Benchmark ticker (default SPY)")
    parser.add_argument("--refresh", action="store_true", help="Force re-download price data")
    parser.add_argument("--symbol", default=None, help="Analyze a single symbol")
    parser.add_argument("--top", type=int, default=15, help="Show top N results")
    args = parser.parse_args()

    bench = args.benchmark or config.DEFAULT_BENCHMARK

    if args.symbol:
        _analyze_single(args.symbol.upper(), bench)
        return

    symbols = config.get_universe(args.universe)
    print(f"\n{'='*70}")
    print(f"  TET US Stock Scanner  |  Universe: {args.universe} ({len(symbols)} stocks)")
    print(f"  Benchmark: {bench}  |  Lookback: {config.LOOKBACK_DAYS} days")
    print(f"{'='*70}\n")

    scanner = MarketScanner(universe=symbols, benchmark=bench, notify=False)
    results = scanner.run_scan(force_refresh=args.refresh)

    if not results:
        print("No results — check data availability.")
        sys.exit(1)

    summary = scanner.get_market_summary(results)
    print(f"  Analyzed: {summary['analyzed']}/{summary['universe_size']} stocks")
    print(f"  Up-trend: {summary['uptrend_pct']:.1f}%  |  "
          f"StrongBuy: {summary['strong_buy']}  StrongSell: {summary['strong_sell']}")
    print()

    ranked = scanner.get_top_timing(results, n=args.top)
    _print_table(ranked)

    # Also show strong signals
    strong = scanner.get_strong_signals(results)
    if strong["strong_buy"]:
        print(f"\n🟢 STRONG BUY ({len(strong['strong_buy'])} stocks):")
        for r in strong["strong_buy"]:
            print(f"  {r['symbol']:6s}  Timing={r['timing_indicator']:.2f}"
                  f"  ATS={r['anchored_trend_score']:.2f}"
                  f"  Vol={r['historical_volatility']:.1%}"
                  f"  EstR={r['estimated_return']:.1%}")

    if strong["strong_sell"]:
        print(f"\n🔴 STRONG SELL ({len(strong['strong_sell'])} stocks):")
        for r in strong["strong_sell"]:
            print(f"  {r['symbol']:6s}  Timing={r['timing_indicator']:.2f}"
                  f"  ATS={r['anchored_trend_score']:.2f}"
                  f"  Vol={r['historical_volatility']:.1%}"
                  f"  EstR={r['estimated_return']:.1%}")


def _analyze_single(symbol: str, benchmark: str) -> None:
    print(f"\nAnalyzing {symbol} vs {benchmark}…\n")
    analyzer = TETAnalyzer(benchmark=benchmark)
    result = analyzer.analyze(symbol, include_history=False)
    if result is None:
        print(f"No result for {symbol}")
        return

    d = result.to_dict()
    for k, v in d.items():
        if isinstance(v, float):
            print(f"  {k:30s}: {v:.4f}")
        elif v is not None:
            print(f"  {k:30s}: {v}")


def _print_table(rows: list) -> None:
    hdr = f"{'#':>3}  {'Symbol':6}  {'Signal':12}  {'Timing':>7}  {'ATS':>6}  {'Emotion':>7}  {'Vol':>6}  {'EstR':>6}"
    print(hdr)
    print("-" * len(hdr))
    for i, r in enumerate(rows, 1):
        ti = r.get("timing_indicator")
        ats = r.get("anchored_trend_score")
        ei = r.get("emotion_index")
        vol = r.get("historical_volatility")
        er = r.get("estimated_return")
        sig = r.get("signal", "NEUTRAL")
        if "BUY" in sig:
            color = "\033[92m"
        elif "SELL" in sig:
            color = "\033[91m"
        else:
            color = ""
        reset = "\033[0m" if color else ""
        print(
            f"{i:>3}  {r['symbol']:6}  {color}{sig:12}{reset}  "
            f"{ti:+.3f}  {ats:+.3f}  {ei:+.4f}  "
            f"{(vol or 0):.1%}  {(er or 0):.1%}"
        )


if __name__ == "__main__":
    main()
