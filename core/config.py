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

    # ── AI 上游：芯片 / 硬件 / 半导体设备 ──────────────────────────────────────
    # 提供算力基础设施，是整个 AI 产业链的原材料层
    AI_UPSTREAM_SYMBOLS: list = [
        "NVDA",  # GPU 霸主，AI 训练推理首选
        "AMD",   # CPU/GPU，NVDA 的主要竞争者
        "AVGO",  # 网络芯片 + ASIC 定制，超级扩展互联
        "QCOM",  # 移动端 AI 芯片，边缘推理
        "ARM",   # 芯片架构授权，几乎所有移动/边缘 AI 芯片基础
        "AMAT",  # 半导体设备龙头，晶圆制造必需
        "LRCX",  # 刻蚀设备，先进制程关键
        "KLAC",  # 工艺控制检测设备
        "ASML",  # EUV 光刻机，唯一供应商
        "MU",    # 内存/HBM，AI 训练大量需求
        "MRVL",  # 数据中心定制 ASIC + 网络芯片
        "SMCI",  # AI 服务器系统集成（超微电脑）
        "ON",    # 智能感知/边缘 AI 芯片
        "TXN",   # 工业/汽车 AI 芯片
        "ADI",   # 模拟信号处理，传感器 AI
    ]

    # ── AI 中游：云平台 / 大模型 / 数据基础设施 ────────────────────────────────
    # 构建 AI 模型与算力平台，向上下游双向赋能
    AI_MIDSTREAM_SYMBOLS: list = [
        "MSFT",  # Azure OpenAI，Copilot 生态最强
        "GOOGL", # GCP + Gemini，搜索 AI 整合
        "AMZN",  # AWS Bedrock，云基础设施最大
        "META",  # Llama 开源，广告 AI 变现
        "ORCL",  # 云数据库 + AI 基础设施，与 NVDA 深度合作
        "PLTR",  # 企业 AI 数据分析平台（AIP）
        "SNOW",  # 数据云平台，AI/ML 工作负载核心
        "DDOG",  # AI 可观测性和监控
        "MDB",   # 向量数据库，AI 应用数据层
        "NET",   # 边缘计算 + AI 推理分发（Cloudflare）
        "DELL",  # AI 服务器 + 存储基础设施
        "GTLB",  # AI 辅助 DevOps 平台（GitLab）
        "AI",    # C3.ai，企业 AI 应用平台
        "BBAI",  # BigBear.ai，政府/国防 AI 分析
        "SOUN",  # SoundHound，语音 AI 平台
    ]

    # ── AI 下游：AI 赋能应用 / 垂直 SaaS ──────────────────────────────────────
    # 直接面向终端用户，将 AI 能力变现
    AI_DOWNSTREAM_SYMBOLS: list = [
        "CRM",   # Salesforce Einstein，企业 CRM + AI
        "NOW",   # ServiceNow，企业 AI 工作流自动化
        "ADBE",  # Adobe Firefly，创意 AI
        "INTU",  # Intuit，财税 AI 助手
        "PANW",  # Palo Alto，AI 驱动网络安全
        "CRWD",  # CrowdStrike，AI 端点安全
        "ZS",    # Zscaler，AI 零信任安全
        "FTNT",  # Fortinet，AI 网络安全
        "SHOP",  # Shopify，电商 AI 工具
        "UBER",  # 智能调度 / 自动驾驶
        "TSLA",  # FSD 自动驾驶，机器人 AI
        "NFLX",  # AI 内容推荐 + 创作工具
        "UPST",  # AI 信贷评分（Upstart）
        "HOOD",  # Robinhood，AI 个人投资助手
        "RXRX",  # Recursion Pharmaceuticals，AI 药物研发
    ]

    # ── AI 全景：上中下游合并精选 ─────────────────────────────────────────────
    AI_ALL_SYMBOLS: list = [
        # 上游核心
        "NVDA", "AMD", "AVGO", "ARM", "AMAT", "LRCX", "ASML", "MU", "MRVL", "SMCI",
        # 中游核心
        "MSFT", "GOOGL", "AMZN", "META", "ORCL", "PLTR", "SNOW", "DDOG", "NET",
        # 下游核心
        "CRM", "NOW", "ADBE", "PANW", "CRWD", "TSLA", "INTU", "ZS",
    ]

    # ── 宽泛科技：大型科技平台 ────────────────────────────────────────────────
    BROAD_TECH_SYMBOLS: list = [
        "AAPL",  # 消费科技 + Apple Intelligence
        "MSFT",  # 企业软件 + AI 云
        "NVDA",  # AI 算力
        "GOOGL", # 搜索 + 云 + AI
        "AMZN",  # 电商 + AWS
        "META",  # 社交 + AI
        "TSLA",  # EV + AI + 机器人
        "AVGO",  # 芯片 + 基础设施
        "ORCL",  # 企业数据库 + 云
        "CRM",   # 企业 SaaS
        "AMD",   # 处理器 + GPU
        "QCOM",  # 移动芯片
        "TXN",   # 模拟芯片
        "AMAT",  # 半导体设备
        "INTU",  # 财税 SaaS
        "NOW",   # 企业工作流
        "ADBE",  # 创意软件
        "PANW",  # 网络安全
        "CRWD",  # 端点安全
        "NFLX",  # 流媒体
    ]

    def get_universe(self, name: str = None) -> list:
        """Return symbol list for named universe or env-configured default."""
        universe = name or os.getenv("UNIVERSE", "dow30")
        mapping = {
            "dow30": self.DOW30_SYMBOLS,
            "nasdaq100": self.NASDAQ100_SYMBOLS,
            "sp500tech": self.SP500_TECH_SYMBOLS,
            "energy": self.ENERGY_SYMBOLS,
            "ai_upstream": self.AI_UPSTREAM_SYMBOLS,
            "ai_midstream": self.AI_MIDSTREAM_SYMBOLS,
            "ai_downstream": self.AI_DOWNSTREAM_SYMBOLS,
            "ai_all": self.AI_ALL_SYMBOLS,
            "broad_tech": self.BROAD_TECH_SYMBOLS,
        }
        return mapping.get(universe.lower(), self.DOW30_SYMBOLS)

    def get_universe_names(self) -> list:
        """Return all available universe names."""
        return [
            "dow30", "nasdaq100", "sp500tech", "energy",
            "ai_upstream", "ai_midstream", "ai_downstream", "ai_all", "broad_tech",
        ]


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
