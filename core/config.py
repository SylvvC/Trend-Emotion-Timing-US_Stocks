"""
Unified Configuration for Trend-Emotion-Timing Framework — US Stocks Edition
All values can be overridden via environment variables or .env file.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # ── Notifications ──────────────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")

    # ── Market Parameters ──────────────────────────────────────────────────────
    TIMEFRAME: str = os.getenv("TIMEFRAME", "1d")
    LOOKBACK_DAYS: int = int(os.getenv("LOOKBACK_DAYS", "900"))
    SCAN_INTERVAL: int = int(os.getenv("SCAN_INTERVAL", "3600"))

    # ── Benchmark ──────────────────────────────────────────────────────────────
    DEFAULT_BENCHMARK: str = os.getenv("DEFAULT_BENCHMARK", "SPY")

    # Sector ETFs — used as secondary benchmarks when available
    SECTOR_ETFS: dict = {
        "Technology": "XLK",
        "Financials": "XLF",
        "Energy": "XLE",
        "Healthcare": "XLV",
        "ConsumerDiscretionary": "XLY",
        "ConsumerStaples": "XLP",
        "Industrials": "XLI",
        "Materials": "XLB",
        "RealEstate": "XLRE",
        "Utilities": "XLU",
        "CommunicationServices": "XLC",
    }

    # ── Signal Thresholds ──────────────────────────────────────────────────────
    STRONG_BUY_THRESHOLD: float = float(os.getenv("STRONG_BUY_THRESHOLD", "1.0"))
    STRONG_SELL_THRESHOLD: float = float(os.getenv("STRONG_SELL_THRESHOLD", "-1.0"))
    UPTREND_THRESHOLD: float = float(os.getenv("UPTREND_THRESHOLD", "0.333"))
    DOWNTREND_THRESHOLD: float = float(os.getenv("DOWNTREND_THRESHOLD", "-0.333"))

    # ── Portfolio Optimization ─────────────────────────────────────────────────
    PORTFOLIO_MIN_TREND: float = float(os.getenv("PORTFOLIO_MIN_TREND", "0.0"))
    PORTFOLIO_MAX_WEIGHT: float = float(os.getenv("PORTFOLIO_MAX_WEIGHT", "0.30"))
    PORTFOLIO_CORR_WEEKS: int = int(os.getenv("PORTFOLIO_CORR_WEEKS", "52"))

    # ── Data & Storage ─────────────────────────────────────────────────────────
    DATA_CACHE_DIR: str = os.getenv("DATA_CACHE_DIR", ".cache")
    SIGNAL_HISTORY_FILE: str = os.getenv("SIGNAL_HISTORY_FILE", "signal_history.json")
    LOG_FILE: str = os.getenv("LOG_FILE", "tet_us.log")
    MAX_HISTORY_RECORDS: int = int(os.getenv("MAX_HISTORY_RECORDS", "1000"))

    # ── API Server ─────────────────────────────────────────────────────────────
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))

    # ── Dow Jones 30 (default universe — same as paper example) ───────────────
    DOW30_SYMBOLS: list = [
        "AAPL", "AMGN", "AMZN", "AXP", "BA",
        "CAT", "CRM", "CSCO", "CVX", "DIS",
        "DOW", "GS", "HD", "HON", "IBM",
        "JNJ", "JPM", "KO", "MCD", "MMM",
        "MRK", "MSFT", "NKE", "PG", "SHW",
        "TRV", "UNH", "V", "VZ", "WMT",
    ]

    # ── NASDAQ 100 top constituents ────────────────────────────────────────────
    NASDAQ100_SYMBOLS: list = [
        "MSFT", "AAPL", "NVDA", "AMZN", "META",
        "TSLA", "GOOGL", "GOOG", "AVGO", "COST",
        "NFLX", "ADBE", "AMD", "INTC", "QCOM",
        "TXN", "AMAT", "LRCX", "KLAC", "MU",
        "REGN", "GILD", "VRTX", "AMGN", "ISRG",
        "ADI", "MRVL", "CDNS", "SNPS", "ASML",
        "PANW", "CRWD", "ZS", "FTNT", "OKTA",
        "INTU", "ADP", "PAYX", "WDAY", "MNST",
        "FAST", "ODFL", "CSX", "PCAR", "MELI",
    ]

    # ── S&P 500 tech-heavy subset ─────────────────────────────────────────────
    SP500_TECH_SYMBOLS: list = [
        "AAPL", "MSFT", "NVDA", "AMZN", "META",
        "GOOGL", "TSLA", "AVGO", "ORCL", "CRM",
        "AMD", "INTC", "QCOM", "TXN", "AMAT",
        "LRCX", "KLAC", "MU", "ADI", "MRVL",
        "ADBE", "INTU", "NOW", "PANW", "CRWD",
        "SNPS", "CDNS", "ANSS", "FTNT", "ZS",
    ]

    # ── Energy & Clean Tech subset ────────────────────────────────────────────
    ENERGY_SYMBOLS: list = [
        "XOM", "CVX", "COP", "EOG", "SLB",
        "MPC", "VLO", "PSX", "OXY", "PXD",
        "NEE", "ENPH", "FSLR", "SEDG", "PLUG",
        "BE", "ITRI", "PWR", "ARRY", "CWEN",
    ]

    def get_universe(self, name: str = None) -> list:
        """Return symbol list for named universe or env-configured default."""
        universe = name or os.getenv("UNIVERSE", "dow30")
        mapping = {
            "dow30": self.DOW30_SYMBOLS,
            "nasdaq100": self.NASDAQ100_SYMBOLS,
            "sp500tech": self.SP500_TECH_SYMBOLS,
            "energy": self.ENERGY_SYMBOLS,
        }
        return mapping.get(universe.lower(), self.DOW30_SYMBOLS)


config = Config()

# Module-level aliases
DEFAULT_SYMBOLS = config.DOW30_SYMBOLS
DEFAULT_BENCHMARK = config.DEFAULT_BENCHMARK
LOOKBACK_DAYS = config.LOOKBACK_DAYS
SCAN_INTERVAL = config.SCAN_INTERVAL
STRONG_BUY_THRESHOLD = config.STRONG_BUY_THRESHOLD
STRONG_SELL_THRESHOLD = config.STRONG_SELL_THRESHOLD
TIMEFRAME = config.TIMEFRAME
DATA_CACHE_DIR = config.DATA_CACHE_DIR
SIGNAL_HISTORY_FILE = config.SIGNAL_HISTORY_FILE
LOG_FILE = config.LOG_FILE
