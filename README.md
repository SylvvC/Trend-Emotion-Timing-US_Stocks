# Trend–Emotion–Timing · US Stocks

A production-ready implementation of the **Trend–Emotion–Timing (TET)** framework
for US equities, based on
[Dr. Oliver Reiss's NAAIM Founders Award 2025 paper](https://naaim.org/programs/naaim-founders-award/).

---

## Core Idea

Markets behave differently at different time scales:

| Time horizon | Dominant behaviour | Our tool |
|---|---|---|
| < 1 month | **Mean-reversion** (emotion-driven) | Emotion-Index |
| 1 month – 2 years | **Momentum** (trend-following) | Trend-Score / Anchored-Trend-Score |

The **Timing-Indicator** = `AnchoredTrendScore − EmotionIndex` combines both:
buy when a stock is **up-trending but temporarily oversold** (timing > +1.0),
short when it is **down-trending but temporarily overbought** (timing < −1.0).

---

## Architecture

```
core/
  config.py              — environment-driven configuration
  technical_indicators.py — 40 trend indicators + 12 emotion oscillators
  anchoring_mechanism.py — anchors TrendScore to low-emotion moments
  data_processor.py      — yfinance data fetching with file cache
  tet_analyzer.py        — orchestrates full TET pipeline per symbol
  visualization.py       — matplotlib charts (TET scatter, time-series, portfolio)

services/
  scanner.py             — batch scan of universe, ranked signal output
  portfolio_optimizer.py — Markowitz + ATS portfolio optimization (§7 of paper)
  api.py                 — FastAPI REST backend
  notifier.py            — Telegram alerts

scripts/
  run_scan.py            — CLI market scanner
  run_portfolio.py       — CLI portfolio optimizer
  run_api.py             — start the API server

frontend/
  src/
    App.tsx              — main layout with Scanner / TET Chart / Portfolio views
    components/
      TETScatterChart.tsx — interactive Recharts implementation of Figure 3
      StockTable.tsx      — sortable/filterable ranking table
      StockDetail.tsx     — single-stock deep-dive
      PortfolioView.tsx   — portfolio weights bar chart + table
      MarketSummary.tsx   — aggregate statistics header
```

---

## Quick Start

### 1. Python backend

```bash
cd Trend-Emotion-Timing-US

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
# Edit .env as needed (Telegram tokens, universe, etc.)
```

#### Option A — CLI scanner (no server needed)

```bash
# Scan Dow 30 (first run downloads ~900 days of data, ~1-2 minutes)
python scripts/run_scan.py

# Scan with a different universe
python scripts/run_scan.py --universe nasdaq100

# Analyze a single stock
python scripts/run_scan.py --symbol NVDA

# Portfolio optimization
python scripts/run_portfolio.py --universe dow30
```

#### Option B — Full API + Frontend

```bash
# Start API server (port 8000)
python scripts/run_api.py
```

### 2. React frontend

```bash
cd frontend
npm install
npm run dev   # starts on http://localhost:5173
```

Open `http://localhost:5173`, select a universe, click **Scan**.

---

## Key Indicators

### Trend-Score (§1.4)

Average of **40 binary indicators** (each votes ±1 or 0):

| Indicator type | Parameters |
|---|---|
| Rate-of-Change | 24, 32, 48, 64, 96, 128, 192, 256, 384, 512 days |
| SMA cross (price vs SMA) | same periods |
| SMA crossover (short/long) | (20,50), (50,100), (100,200), … 10 pairs |
| Linear regression slope | 3–18 months |

Range: **[−1, 1]**. Positive = up-trend, negative = down-trend.

### Benchmark Adjustment (§2)

The joint Trend-Score combines the stock's own trend with its ratio chart
trend (stock ÷ SPY):

```
joint_trend = sign(T_stock, T_ratio) × min(|T_stock|, |T_ratio|)
```

Only stocks that outperform their benchmark receive a positive joint trend.

### Emotion-Index (§3)

Average of **12 oscillators**:

- Rescaled RSI (periods 5, 8, 11, 14, 17, 20)  → [-1, 1]
- Rescaled Candle-Range (periods 3, 6, 9, 12, 15, 18) → [-1, 1]

Range: **[−1, 1]**. +1 = overbought, −1 = oversold.

### Anchored-Trend-Score (§4)

The Trend-Score is only **re-evaluated when the Emotion-Index changes sign**
(crosses through zero). Between crossings the score stays constant.
This eliminates the pro-cyclical noise of direct trend-following signals.

### Timing-Indicator (§5)

```
TimingIndicator = AnchoredTrendScore − EmotionIndex
```

Range: **[−2, 2]**

| Value | Interpretation |
|---|---|
| > +1.0 | STRONG BUY — up-trend + oversold |
| +0.5 to +1.0 | BUY |
| −0.5 to +0.5 | NEUTRAL |
| −1.0 to −0.5 | SELL |
| < −1.0 | STRONG SELL — down-trend + overbought |

### TET Scatter Chart (§6 / Figure 3)

Plots every stock in a 2D space:
- **X-axis**: Anchored-Trend-Score
- **Y-axis**: Emotion-Index
- Green background: up-trend zone (ATS > 1/3)
- Red background: down-trend zone (ATS < −1/3)
- Gold diagonals: Timing = ±1.0

Stocks in the **lower-right triangle** (ATS > 0, Emotion < 0, Timing > 1) are
prime buy candidates. Stocks in the **upper-left** are short candidates.

### Portfolio Optimization (§7)

1. **Return estimation**: `R_i = Volatility_i × AnchoredTrendScore_i`
   - Non-procyclical: negative in down-trends
2. **Risk model**: Portfolio standard deviation via weekly-return covariance matrix
3. **Objective**: Maximize modified Sharpe ratio `T(ω) = Σ(ωi Ri) / Risk(ω)`
4. **Constraints**: `Σωi = 1`, `ωi ≥ 0`, `ωi ≤ max_weight`

---

## API Reference

Start server: `python scripts/run_api.py`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/scan?universe=dow30` | Run scan, return rankings |
| GET | `/api/stock/{SYMBOL}` | Full TET for one symbol |
| GET | `/api/stock/{SYMBOL}/chart` | Time-series PNG |
| GET | `/api/tet-chart` | TET scatter chart PNG |
| GET | `/api/portfolio` | Portfolio optimization |
| GET | `/api/portfolio/chart` | Portfolio bar chart PNG |
| GET | `/api/signals/strong` | STRONG_BUY + STRONG_SELL |
| GET | `/api/market/summary` | Aggregate stats |
| GET | `/api/config/universe` | Available universes |

Interactive docs: `http://localhost:8000/docs`

---

## Configuration

All settings are in `.env` (see `.env.example`):

```bash
UNIVERSE=dow30              # dow30 | nasdaq100 | sp500tech | energy
DEFAULT_BENCHMARK=SPY       # SPY | QQQ | DIA
LOOKBACK_DAYS=900           # must cover 512 trading days (~2 calendar years)
SCAN_INTERVAL=3600          # seconds between auto-scans
STRONG_BUY_THRESHOLD=1.0    # Timing > this → STRONG_BUY
STRONG_SELL_THRESHOLD=-1.0
PORTFOLIO_MIN_TREND=0.0     # minimum ATS to include in portfolio
PORTFOLIO_MAX_WEIGHT=0.30   # max single position size
TELEGRAM_BOT_TOKEN=         # optional Telegram alerts
TELEGRAM_CHAT_ID=
```

---

## Running Tests

```bash
# Unit tests (no network required)
pytest tests/test_indicators.py tests/test_anchoring.py -v

# All tests including network calls to Yahoo Finance
pytest tests/ -v -m "not network"   # skip network tests
pytest tests/ -v                    # include network tests
```

---

## Project Structure

```
Trend-Emotion-Timing-US/
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
├── core/               ← algorithm implementation
├── services/           ← scanner, optimizer, API
├── scripts/            ← CLI entry points
├── tests/              ← pytest test suite
└── frontend/           ← React dashboard (Vite + TypeScript + Tailwind)
```

---

## Data Source

Price data is downloaded from **Yahoo Finance** via [`yfinance`](https://github.com/ranaroussi/yfinance)
(free, no API key required). Data is cached locally as Parquet files in `.cache/ohlcv/`
for 4 hours to avoid redundant downloads.

---

## Disclaimer

This software is for **educational and research purposes only**.
It is not financial advice. Past performance of any indicator does not guarantee
future results. Always do your own due diligence before making investment decisions.

---

## References

- Reiss, O. (2025). *Trend–Emotion–Timing*. NAAIM Founders Award 2025 submission.
  Tremti GmbH, Düsseldorf, Germany.
- Markowitz, H. (1952). Portfolio Selection. *Journal of Finance*, 7(1), 77–91.
- Sharpe, W.F. (1966). Mutual Fund Performance. *Journal of Business*, 39(1), 119–138.
