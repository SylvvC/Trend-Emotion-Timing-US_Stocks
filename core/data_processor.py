"""
US Stock Data Processor for Trend-Emotion-Timing Framework.
Fetches OHLCV data via yfinance with file-based caching.
"""

import os
import json
import logging
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import yfinance as yf

from .config import config

logger = logging.getLogger(__name__)

_CACHE_STALE_HOURS = 4  # re-download if cache is older than this


class USDataProcessor:
    """
    Fetches and caches OHLCV data for US stocks using yfinance.

    Usage:
        dp = USDataProcessor()
        df = dp.fetch_ohlcv("AAPL", lookback_days=900)
        close = df["Close"].values
    """

    def __init__(self, cache_dir: Optional[str] = None):
        self.cache_dir = Path(cache_dir or config.DATA_CACHE_DIR) / "ohlcv"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    # ──────────────────────────────────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────────────────────────────────

    def fetch_ohlcv(
        self,
        symbol: str,
        lookback_days: int = None,
        force_refresh: bool = False,
    ) -> pd.DataFrame:
        """
        Return a DataFrame with columns [Open, High, Low, Close, Volume]
        indexed by date (timezone-naive).  Returns empty DataFrame on failure.

        Args:
            symbol: Ticker symbol, e.g. "AAPL", "SPY"
            lookback_days: Calendar days of history to fetch (default from config)
            force_refresh: Bypass cache and re-download
        """
        lookback_days = lookback_days or config.LOOKBACK_DAYS
        cache_path = self._cache_path(symbol, lookback_days)

        if not force_refresh and self._cache_valid(cache_path):
            df = self._load_cache(cache_path)
            if df is not None and len(df) > 0:
                logger.debug(f"{symbol}: loaded {len(df)} rows from cache")
                return df

        df = self._download(symbol, lookback_days)
        if df is not None and len(df) > 0:
            self._save_cache(df, cache_path)
        return df if df is not None else pd.DataFrame()

    def fetch_multi(
        self,
        symbols: List[str],
        lookback_days: int = None,
        force_refresh: bool = False,
    ) -> Dict[str, pd.DataFrame]:
        """
        Fetch OHLCV for multiple symbols.  Returns dict symbol → DataFrame.
        Symbols with no data are omitted.
        """
        results: Dict[str, pd.DataFrame] = {}
        for sym in symbols:
            try:
                df = self.fetch_ohlcv(sym, lookback_days, force_refresh)
                if len(df) >= 100:
                    results[sym] = df
                else:
                    logger.warning(f"{sym}: only {len(df)} rows — skipping")
            except Exception as e:
                logger.error(f"{sym}: fetch failed — {e}")
        return results

    def get_close_array(self, symbol: str, lookback_days: int = None) -> np.ndarray:
        """Convenience: return close prices as numpy array."""
        df = self.fetch_ohlcv(symbol, lookback_days)
        if df.empty:
            return np.array([])
        return df["Close"].values.astype(np.float64)

    def get_hlc_arrays(
        self, symbol: str, lookback_days: int = None
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return (high, low, close) numpy arrays."""
        df = self.fetch_ohlcv(symbol, lookback_days)
        if df.empty:
            empty = np.array([])
            return empty, empty, empty
        h = df["High"].values.astype(np.float64)
        l = df["Low"].values.astype(np.float64)
        c = df["Close"].values.astype(np.float64)
        return h, l, c

    def get_historical_volatility(
        self, symbol: str, window: int = 252, lookback_days: int = None
    ) -> float:
        """
        Annualised historical volatility (std of log-returns × √252).
        Returns NaN on insufficient data.
        """
        close = self.get_close_array(symbol, lookback_days)
        if len(close) < window + 1:
            return float("nan")
        log_returns = np.diff(np.log(close[-window - 1 :]))
        return float(np.std(log_returns) * np.sqrt(252))

    def get_return_correlation_matrix(
        self,
        symbols: List[str],
        lookback_weeks: int = None,
        lookback_days: int = None,
    ) -> pd.DataFrame:
        """
        Weekly-return correlation matrix for portfolio optimisation.
        Matches the paper's methodology (weekly returns over past year).
        """
        lookback_weeks = lookback_weeks or config.PORTFOLIO_CORR_WEEKS
        lookback_days = lookback_days or config.LOOKBACK_DAYS

        weekly_returns: Dict[str, pd.Series] = {}
        for sym in symbols:
            df = self.fetch_ohlcv(sym, lookback_days)
            if df.empty:
                continue
            weekly = df["Close"].resample("W").last().pct_change().dropna()
            weekly_returns[sym] = weekly.tail(lookback_weeks)

        if not weekly_returns:
            return pd.DataFrame()

        ret_df = pd.DataFrame(weekly_returns).dropna(how="all")
        return ret_df.corr()

    def get_covariance_matrix(
        self,
        symbols: List[str],
        lookback_weeks: int = None,
        lookback_days: int = None,
    ) -> pd.DataFrame:
        """Weekly-return covariance matrix (annualised by × 52)."""
        corr = self.get_return_correlation_matrix(symbols, lookback_weeks, lookback_days)
        if corr.empty:
            return pd.DataFrame()
        # Get annualised volatilities
        vols = {sym: self.get_historical_volatility(sym, lookback_days=lookback_days)
                for sym in corr.columns}
        vol_series = pd.Series(vols).reindex(corr.columns)
        cov = corr.mul(vol_series, axis=0).mul(vol_series, axis=1)
        return cov

    # ──────────────────────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────────────────────

    def _download(self, symbol: str, lookback_days: int) -> Optional[pd.DataFrame]:
        """Download data from Yahoo Finance."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=lookback_days)
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(
                start=start_date.strftime("%Y-%m-%d"),
                end=end_date.strftime("%Y-%m-%d"),
                interval="1d",
                auto_adjust=True,
                actions=False,
            )
            if df.empty:
                logger.warning(f"{symbol}: yfinance returned empty DataFrame")
                return None

            # Normalise index to timezone-naive date
            df.index = pd.to_datetime(df.index).tz_localize(None)
            df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
            df = df.dropna(subset=["Close"])
            df = df[df["Close"] > 0]
            logger.info(f"{symbol}: downloaded {len(df)} rows")
            return df
        except Exception as e:
            logger.error(f"{symbol}: download error — {e}")
            return None

    def _cache_path(self, symbol: str, lookback_days: int) -> Path:
        key = f"{symbol}_{lookback_days}"
        return self.cache_dir / f"{key}.parquet"

    def _cache_valid(self, path: Path) -> bool:
        if not path.exists():
            return False
        age_hours = (datetime.now().timestamp() - path.stat().st_mtime) / 3600
        return age_hours < _CACHE_STALE_HOURS

    def _save_cache(self, df: pd.DataFrame, path: Path) -> None:
        try:
            df.to_parquet(path)
        except Exception as e:
            logger.warning(f"Cache write failed: {e}")

    def _load_cache(self, path: Path) -> Optional[pd.DataFrame]:
        try:
            return pd.read_parquet(path)
        except Exception as e:
            logger.warning(f"Cache read failed: {e}")
            return None
