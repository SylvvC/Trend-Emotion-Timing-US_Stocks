"""
FastAPI backend for Trend-Emotion-Timing US.

Endpoints:
  GET  /api/health                 health check
  GET  /api/scan                   run / return latest scan
  GET  /api/stock/{symbol}         full TET analysis for one symbol
  GET  /api/stock/{symbol}/chart   time-series PNG
  GET  /api/tet-chart              TET scatter chart PNG
  GET  /api/portfolio              portfolio optimization
  GET  /api/signals/strong         STRONG_BUY + STRONG_SELL list
  GET  /api/market/summary         aggregate market statistics
  GET  /api/config/universe        list current universe symbols
  POST /api/config/universe        update universe
"""

import logging
import os
import sys
from datetime import datetime
from typing import Dict, List, Optional

import numpy as np
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Path setup so the app can be run from the project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import config
from core.tet_analyzer import TETAnalyzer, TETResult
from core.visualization import TETVisualizer
from services.scanner import MarketScanner
from services.portfolio_optimizer import PortfolioOptimizer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Trend-Emotion-Timing US API",
    description="TET trading assistant for US stocks — based on Dr. Oliver Reiss (NAAIM 2025)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Shared state ──────────────────────────────────────────────────────────────
_scanner: Optional[MarketScanner] = None
_last_results: Dict[str, TETResult] = {}
_analyzer = TETAnalyzer()
_viz = TETVisualizer()
_optimizer = PortfolioOptimizer()


def _get_scanner() -> MarketScanner:
    global _scanner
    if _scanner is None:
        _scanner = MarketScanner()
    return _scanner


# ── Pydantic models ───────────────────────────────────────────────────────────

class UniverseUpdate(BaseModel):
    symbols: List[str]
    benchmark: Optional[str] = None


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "universe": config.get_universe(),
        "benchmark": config.DEFAULT_BENCHMARK,
    }


@app.get("/api/scan")
def run_scan(
    refresh: bool = Query(False, description="Force re-download of price data"),
    universe: str = Query(None, description="Universe name: dow30|nasdaq100|sp500tech|energy"),
):
    """Run TET scan on the configured universe and return ranked results."""
    global _last_results
    try:
        scanner = _get_scanner()
        if universe:
            scanner.universe = config.get_universe(universe)
        results = scanner.run_scan(force_refresh=refresh)
        _last_results = results

        ranked = scanner.get_top_timing(results, n=len(results))
        summary = scanner.get_market_summary(results)
        return {
            "summary": summary,
            "stocks": ranked,
        }
    except Exception as e:
        logger.exception("Scan failed")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/stock/{symbol}")
def get_stock(
    symbol: str,
    benchmark: str = Query(None),
    include_history: bool = Query(True),
):
    """Full TET analysis for a single symbol."""
    sym = symbol.upper()
    try:
        bench = benchmark or config.DEFAULT_BENCHMARK
        analyzer = TETAnalyzer(benchmark=bench)
        result = analyzer.analyze(sym, include_history=include_history)
        if result is None:
            raise HTTPException(status_code=404, detail=f"No data for {sym}")
        return result.to_dict() | {
            "dates": result.dates,
            "trend_history": result.trend_history,
            "emotion_history": result.emotion_history,
            "anchored_trend_history": result.anchored_trend_history,
            "timing_history": result.timing_history,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Analysis failed for {sym}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/stock/{symbol}/chart", response_class=Response)
def stock_chart(symbol: str, benchmark: str = Query(None)):
    """PNG time-series chart for a single symbol."""
    sym = symbol.upper()
    try:
        bench = benchmark or config.DEFAULT_BENCHMARK
        analyzer = TETAnalyzer(benchmark=bench)
        result = analyzer.analyze(sym, include_history=True)
        if result is None:
            raise HTTPException(status_code=404, detail=f"No data for {sym}")
        png = _viz.plot_time_series_png(
            sym, result.dates, result.trend_history, result.emotion_history,
            result.anchored_trend_history, result.timing_history,
        )
        return Response(content=png, media_type="image/png")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/tet-chart", response_class=Response)
def tet_chart(
    universe: str = Query(None),
    benchmark: str = Query(None),
    refresh: bool = Query(False),
):
    """TET scatter chart PNG (the signature Figure 3 from the paper)."""
    global _last_results
    try:
        scanner = _get_scanner()
        if universe:
            scanner.universe = config.get_universe(universe)
        if not _last_results or refresh:
            _last_results = scanner.run_scan(force_refresh=refresh)

        bench = benchmark or config.DEFAULT_BENCHMARK
        title = f"TET Chart — {bench} benchmark — {datetime.now().strftime('%Y-%m-%d')}"
        png = _viz.plot_tet_chart_png(_last_results, title=title)
        return Response(content=png, media_type="image/png")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/portfolio")
def get_portfolio(
    universe: str = Query(None),
    min_trend: float = Query(None),
    refresh: bool = Query(False),
):
    """Run Markowitz + ATS portfolio optimization."""
    global _last_results
    try:
        scanner = _get_scanner()
        if universe:
            scanner.universe = config.get_universe(universe)
        if not _last_results or refresh:
            _last_results = scanner.run_scan(force_refresh=refresh)

        result = _optimizer.optimize(_last_results, min_trend_override=min_trend)
        return result.to_dict()
    except Exception as e:
        logger.exception("Portfolio optimization failed")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/portfolio/chart", response_class=Response)
def portfolio_chart(universe: str = Query(None), refresh: bool = Query(False)):
    """Portfolio weights bar chart PNG."""
    global _last_results
    try:
        scanner = _get_scanner()
        if universe:
            scanner.universe = config.get_universe(universe)
        if not _last_results or refresh:
            _last_results = scanner.run_scan(force_refresh=refresh)

        result = _optimizer.optimize(_last_results)
        png = _viz.plot_portfolio_png(
            result.weights, result.anchored_trends,
            result.volatilities, result.estimated_returns,
        )
        return Response(content=png, media_type="image/png")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/signals/strong")
def strong_signals(universe: str = Query(None), refresh: bool = Query(False)):
    """Return STRONG_BUY and STRONG_SELL signals."""
    global _last_results
    try:
        scanner = _get_scanner()
        if universe:
            scanner.universe = config.get_universe(universe)
        if not _last_results or refresh:
            _last_results = scanner.run_scan(force_refresh=refresh)
        return scanner.get_strong_signals(_last_results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/market/summary")
def market_summary(refresh: bool = Query(False)):
    """Aggregate statistics for the last scan."""
    global _last_results
    try:
        scanner = _get_scanner()
        if not _last_results or refresh:
            _last_results = scanner.run_scan()
        return scanner.get_market_summary(_last_results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/config/universe")
def get_universe_config():
    return {
        "current": config.get_universe(),
        "available": {
            "dow30": config.DOW30_SYMBOLS,
            "nasdaq100": config.NASDAQ100_SYMBOLS,
            "sp500tech": config.SP500_TECH_SYMBOLS,
            "energy": config.ENERGY_SYMBOLS,
        },
        "benchmark": config.DEFAULT_BENCHMARK,
    }


@app.get("/api/history")
def get_history(limit: int = Query(50)):
    """Return recent scan history snapshots."""
    scanner = _get_scanner()
    return {"history": scanner.get_history(limit=limit)}
