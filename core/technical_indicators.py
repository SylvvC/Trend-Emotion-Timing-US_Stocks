"""
Technical Indicators — Trend-Emotion-Timing Framework (US Stocks Edition)
40 trend indicators + 12 emotion oscillators per Dr. Oliver Reiss, NAAIM 2025.
"""

import numpy as np
import pandas as pd
from typing import List, Tuple, Optional
import logging
import warnings
import os

logger = logging.getLogger(__name__)

class TechnicalIndicators:
    """
    Technical Indicators Calculator for Trend-Emotion-Timing Framework
    """
    
    def __init__(self, enable_enhanced_indicators: bool = False,
                 liq_min_total: Optional[float] = None,
                 liq_pressure_threshold: Optional[float] = None):
        # Enhanced indicators control switch (default: disabled)
        self.enable_enhanced_indicators = enable_enhanced_indicators

        # Trend indicator parameters
        self.roc_periods = [24, 32, 48, 64, 96, 128, 192, 256, 384, 512]
        self.sma_periods = [24, 32, 48, 64, 96, 128, 192, 256, 384, 512]
        self.crossover_pairs = [
            (20, 50), (50, 100), (100, 200), (20, 100), (20, 200),
            (50, 200), (100, 400), (200, 400), (20, 400), (50, 400)
        ]
        # Linear regression periods (in bars). For daily A-share data these represent
        # roughly 1–2 months to ~2 years of trading days.
        self.lr_periods = [24, 48, 72, 96, 144, 192, 240, 288, 384, 480]

        # Emotion indicator parameters
        # 增加中长周期(30, 50)以降低噪音，提升稳定性
        self.rsi_periods = [5, 8, 11, 14, 17, 20, 30, 50]
        self.candle_periods = [3, 6, 9, 12, 15, 18, 24, 36]

        # Numerical stability constants
        self.eps = 1e-10
        self.max_value = 1e6

        # Risk management indicator parameters
        self.atr_period = 14  # Standard ATR period
        self.sar_acceleration = 0.02  # SAR acceleration factor
        self.sar_max_acceleration = 0.2  # SAR maximum acceleration

        # Enhanced indicators parameters (only if enabled)
        # Order flow indicator parameters
        self.order_flow_periods = [5, 10, 20, 50]
        self.bid_ask_periods = [3, 5, 10, 15]
        self.imbalance_threshold = 1.2
        self.pressure_threshold = 1.5
        # Normalized thresholds and minimum totals to reduce noise
        self.imbalance_norm_threshold = 0.2
        self.order_flow_min_total = 1000.0
        self.depth_min_total = 100.0

        # Liquidation indicator parameters
        self.liquidation_periods = [15, 30]  # minutes
        self.liquidation_cascade_periods = [30, 60]  # minutes
        # Allow configuration via constructor or environment variables
        if liq_min_total is None:
            env_val = os.getenv('LIQ_MIN_TOTAL')
            self.liq_min_total = float(env_val) if env_val else 200.0
        else:
            self.liq_min_total = float(liq_min_total)

        if liq_pressure_threshold is None:
            env_val = os.getenv('LIQ_PRESSURE_THRESHOLD')
            self.liq_pressure_threshold = float(env_val) if env_val else 0.2
        else:
            self.liq_pressure_threshold = float(liq_pressure_threshold)

        # OI indicator parameters
        self.oi_divergence_periods = [24, 72]  # hours
        self.oi_momentum_periods = [24, 168]   # hours
        self.oi_change_threshold = 0.15
        self.oi_divergence_threshold = 0.05
        # Data frequency assumption (15m candles ~ 4 points/hour)
        self.points_per_hour = 4
    
    def safe_divide(self, numerator: float, denominator: float, default: float = 0.0) -> float:
        """Safe division with overflow and zero-division protection"""
        if abs(denominator) < self.eps:
            return default
        
        result = numerator / denominator
        return np.clip(result, -self.max_value, self.max_value)
    
    def validate_prices(self, prices: np.ndarray) -> np.ndarray:
        """Validate and clean price data"""
        # Convert to float64 for better precision
        prices = np.asarray(prices, dtype=np.float64)
        
        # Replace infinite values with NaN
        prices = np.where(np.isfinite(prices), prices, np.nan)
        
        # Clamp extreme values
        valid_mask = ~np.isnan(prices)
        if np.any(valid_mask):
            prices = np.where(valid_mask, 
                            np.clip(prices, -self.max_value, self.max_value), 
                            prices)
        
        return prices
    
    def calculate_roc_signal(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate Rate of Change signal"""
        signals = np.zeros_like(prices)
        
        for i in range(period, len(prices)):
            current_price = prices[i]
            past_price = prices[i - period]
            
            if current_price > past_price:
                signals[i] = 1.0
            elif current_price < past_price:
                signals[i] = -1.0
            else:
                signals[i] = 0.0
                
        return signals
    
    def calculate_sma(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate Simple Moving Average with numerical stability"""
        if len(prices) < period:
            return np.full_like(prices, np.nan)
            
        sma = np.full_like(prices, np.nan, dtype=np.float64)
        
        for i in range(period - 1, len(prices)):
            window = prices[i - period + 1:i + 1]
            # Skip if any NaN values in window
            if not np.isnan(window).any():
                sma[i] = np.mean(window)
            
        return sma
    
    def calculate_sma_signal(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate SMA signal"""
        sma = self.calculate_sma(prices, period)
        signals = np.zeros_like(prices)
        
        for i in range(len(prices)):
            if not np.isnan(sma[i]):
                if prices[i] > sma[i]:
                    signals[i] = 1.0
                elif prices[i] < sma[i]:
                    signals[i] = -1.0
                else:
                    signals[i] = 0.0
                    
        return signals
    
    def calculate_crossover_signal(self, prices: np.ndarray, short_period: int, long_period: int) -> np.ndarray:
        """Calculate crossover system signal"""
        short_sma = self.calculate_sma(prices, short_period)
        long_sma = self.calculate_sma(prices, long_period)
        signals = np.zeros_like(prices)
        
        for i in range(len(prices)):
            if not (np.isnan(short_sma[i]) or np.isnan(long_sma[i])):
                if short_sma[i] > long_sma[i]:
                    signals[i] = 1.0
                elif short_sma[i] < long_sma[i]:
                    signals[i] = -1.0
                else:
                    signals[i] = 0.0
                    
        return signals
    
    def calculate_linear_regression_slope(self, prices: np.ndarray, period: int) -> Tuple[np.ndarray, np.ndarray]:
        """Calculate linear regression slope and standard error using robust numerical methods"""
        slopes = np.full_like(prices, np.nan)
        slope_errors = np.full_like(prices, np.nan)
        
        for i in range(period - 1, len(prices)):
            price_window = prices[i - period + 1:i + 1]
            
            # Skip if any NaN values in price window
            if np.isnan(price_window).any():
                continue
            
            # Use normalized x values to avoid overflow
            x_values = np.arange(period, dtype=np.float64)
            
            # Normalize data to prevent overflow
            # Center x values around 0
            x_centered = x_values - np.mean(x_values)
            
            # Center and scale y values to prevent overflow
            y_mean = np.mean(price_window)
            y_centered = price_window - y_mean
            
            try:
                # Calculate slope using centered values
                sum_x2 = np.sum(x_centered ** 2)
                sum_xy = np.sum(x_centered * y_centered)
                
                if sum_x2 > 1e-12:  # Avoid division by near-zero
                    slope = sum_xy / sum_x2
                    
                    # Calculate slope standard error
                    y_pred = slope * x_centered + y_mean
                    residuals = price_window - y_pred
                    mse = np.mean(residuals ** 2)
                    
                    if mse > 0 and sum_x2 > 0:
                        slope_se = np.sqrt(mse / sum_x2)
                        
                        slopes[i] = slope
                        slope_errors[i] = slope_se
                    
            except (OverflowError, FloatingPointError, ZeroDivisionError):
                # Skip this calculation if numerical issues occur
                continue
        
        return slopes, slope_errors
    
    def calculate_lr_signal(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate Linear Regression signal"""
        slopes, slope_errors = self.calculate_linear_regression_slope(prices, period)
        signals = np.zeros_like(prices)
        
        for i in range(len(prices)):
            if not (np.isnan(slopes[i]) or np.isnan(slope_errors[i])):
                if abs(slopes[i]) > slope_errors[i]:
                    if slopes[i] > 0:
                        signals[i] = 1.0
                    else:
                        signals[i] = -1.0
                else:
                    signals[i] = 0.0
                    
        return signals
    
    def calculate_rsi(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate RSI indicator with numerical stability"""
        if len(prices) < period + 1:
            return np.full_like(prices, np.nan)
            
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0.0)
        losses = np.where(deltas < 0, -deltas, 0.0)
        
        # Calculate initial average gain and loss
        avg_gains = np.full(len(prices), np.nan, dtype=np.float64)
        avg_losses = np.full(len(prices), np.nan, dtype=np.float64)
        
        if len(gains) >= period:
            avg_gains[period] = np.mean(gains[:period])
            avg_losses[period] = np.mean(losses[:period])
            
            # Calculate smoothed averages using exponential smoothing
            alpha = 1.0 / period
            for i in range(period + 1, len(prices)):
                avg_gains[i] = alpha * gains[i-1] + (1 - alpha) * avg_gains[i-1]
                avg_losses[i] = alpha * losses[i-1] + (1 - alpha) * avg_losses[i-1]
        
        # Calculate RSI with numerical stability
        rsi = np.full_like(prices, np.nan, dtype=np.float64)
        eps = 1e-10  # Small epsilon to prevent division by zero
        
        for i in range(len(prices)):
            if not (np.isnan(avg_gains[i]) or np.isnan(avg_losses[i])):
                avg_loss = max(avg_losses[i], eps)  # Prevent division by zero
                rs = avg_gains[i] / avg_loss
                
                # Clamp RS to reasonable range to prevent overflow
                rs = np.clip(rs, 0, 1e6)
                rsi[i] = 100.0 - (100.0 / (1.0 + rs))
        
        return rsi
    
    def calculate_rescaled_rsi(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate rescaled RSI (from [0,100] to [-1,1])"""
        rsi = self.calculate_rsi(prices, period)
        rescaled_rsi = 2.0 * (rsi / 100.0) - 1.0
        return rescaled_rsi
    
    def calculate_rescaled_candle_range(self, high: np.ndarray, low: np.ndarray, 
                                     close: np.ndarray, period: int) -> np.ndarray:
        """Calculate rescaled candle range indicator"""
        candle_range = np.full_like(close, np.nan)
        
        for i in range(period - 1, len(close)):
            window_high = np.max(high[i - period + 1:i + 1])
            window_low = np.min(low[i - period + 1:i + 1])
            
            if window_high != window_low:
                candle_range[i] = 2.0 * (close[i] - window_low) / (window_high - window_low) - 1.0
            else:
                candle_range[i] = 0.0
                
        return candle_range
    
    def calculate_trend_score(self, prices: np.ndarray) -> np.ndarray:
        """Calculate comprehensive trend score from 40 indicators"""
        # Validate input prices
        prices = self.validate_prices(prices)
        
        # Check minimum data requirement (at least 600 data points for longest period)
        min_required = max(self.roc_periods + self.sma_periods + [400] + self.lr_periods)
        if len(prices) < min_required:
            logger.warning(f"数据不足: 需要至少 {min_required} 个数据点，但只有 {len(prices)} 个")
            return np.full_like(prices, np.nan)
        
        all_signals = []
        
        # ROC signals (10 indicators)
        for period in self.roc_periods:
            signals = self.calculate_roc_signal(prices, period)
            all_signals.append(signals)
        
        # SMA signals (10 indicators)
        for period in self.sma_periods:
            signals = self.calculate_sma_signal(prices, period)
            all_signals.append(signals)
        
        # Crossover signals (10 indicators)
        for short, long in self.crossover_pairs:
            signals = self.calculate_crossover_signal(prices, short, long)
            all_signals.append(signals)
        
        # Linear regression signals (10 indicators)
        for period in self.lr_periods:
            signals = self.calculate_lr_signal(prices, period)
            all_signals.append(signals)
        
        # Calculate average trend score with safety checks
        if not all_signals:
            # No signals calculated, return array of NaN
            return np.full_like(prices, np.nan)
        
        all_signals = np.array(all_signals)
        
        # Check if we have valid data
        if all_signals.size == 0:
            return np.full_like(prices, np.nan)
        
        # Calculate mean, handling empty slices
        with np.errstate(invalid='ignore'):
            trend_score = np.nanmean(all_signals, axis=0)
        
        # If all values are NaN, the result might be NaN array
        if np.all(np.isnan(trend_score)):
            logger.warning("所有趋势指标都返回NaN值，可能是数据不足")
        
        return trend_score
    
    def calculate_emotion_index(self, high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
        """Calculate comprehensive emotion index from 12 oscillators"""
        # Validate input data
        high = self.validate_prices(high)
        low = self.validate_prices(low)
        close = self.validate_prices(close)
        
        # Check minimum data requirement
        min_required = max(self.rsi_periods + self.candle_periods)
        if len(close) < min_required * 2:  # Need extra buffer for RSI calculation
            logger.warning(f"情绪指数数据不足: 需要至少 {min_required * 2} 个数据点，但只有 {len(close)} 个")
            return np.full_like(close, np.nan)
        
        all_oscillators = []
        
        # RSI oscillators (6 indicators)
        for period in self.rsi_periods:
            oscillator = self.calculate_rescaled_rsi(close, period)
            all_oscillators.append(oscillator)
        
        # Candle range oscillators (6 indicators)
        for period in self.candle_periods:
            oscillator = self.calculate_rescaled_candle_range(high, low, close, period)
            all_oscillators.append(oscillator)
        
        # Calculate average emotion index with safety checks
        if not all_oscillators:
            # No oscillators calculated, return array of NaN
            return np.full_like(close, np.nan)
        
        all_oscillators = np.array(all_oscillators)
        
        # Check if we have valid data
        if all_oscillators.size == 0:
            return np.full_like(close, np.nan)
        
        # Calculate mean, handling empty slices
        with np.errstate(invalid='ignore'), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            emotion_index = np.nanmean(all_oscillators, axis=0)
        
        # If all values are NaN, the result might be NaN array
        if np.all(np.isnan(emotion_index)):
            logger.warning("所有情绪振荡器都返回NaN值，可能是数据不足")
        
        return emotion_index
    
    def calculate_ratio_trend_score(self, stock_prices: np.ndarray, benchmark_prices: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Calculate ratio chart and its trend score for benchmarking"""
        # Validate inputs
        stock_prices = self.validate_prices(stock_prices)
        benchmark_prices = self.validate_prices(benchmark_prices)
        
        # Calculate ratio chart with safe division
        ratio_chart = np.full_like(stock_prices, np.nan)
        
        for i in range(len(stock_prices)):
            if not (np.isnan(stock_prices[i]) or np.isnan(benchmark_prices[i])):
                ratio_chart[i] = self.safe_divide(stock_prices[i], benchmark_prices[i], np.nan)
        
        # Calculate trend score for ratio
        ratio_trend = self.calculate_trend_score(ratio_chart)
        
        return ratio_chart, ratio_trend
    
    def calculate_joint_trend_score(self, stock_trend: np.ndarray, ratio_trend: np.ndarray) -> np.ndarray:
        """Calculate joint trend score combining stock and ratio trends"""
        joint_trend = np.zeros_like(stock_trend)
        
        for i in range(len(stock_trend)):
            stock_val = stock_trend[i]
            ratio_val = ratio_trend[i]
            
            # Check if both trends have same sign
            if stock_val > 0 and ratio_val > 0:
                joint_trend[i] = min(abs(stock_val), abs(ratio_val))
            elif stock_val < 0 and ratio_val < 0:
                joint_trend[i] = -min(abs(stock_val), abs(ratio_val))
            else:
                joint_trend[i] = 0.0
                
        return joint_trend
    
    def calculate_atr(self, high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = None) -> np.ndarray:
        """
        Calculate Average True Range (ATR) for dynamic stop loss
        
        Args:
            high: Array of high prices
            low: Array of low prices
            close: Array of close prices
            period: ATR period (default: self.atr_period)
            
        Returns:
            Array of ATR values
        """
        if period is None:
            period = self.atr_period
            
        high = self.validate_prices(high)
        low = self.validate_prices(low)
        close = self.validate_prices(close)
        
        if len(high) != len(low) or len(high) != len(close):
            raise ValueError("High, low, and close arrays must have the same length")
            
        # Calculate True Range
        tr = np.zeros_like(high)
        
        for i in range(1, len(high)):
            # TR = max(H-L, |H-Cp|, |L-Cp|) where Cp is previous close
            range1 = high[i] - low[i]  # Current high - low
            range2 = abs(high[i] - close[i-1])  # Current high - previous close
            range3 = abs(low[i] - close[i-1])   # Current low - previous close
            
            tr[i] = max(range1, range2, range3)
        
        # Calculate ATR using Exponential Moving Average
        atr = np.zeros_like(tr)
        atr[period-1] = np.mean(tr[1:period])  # First ATR is simple average
        
        alpha = 2.0 / (period + 1)  # EMA smoothing factor
        
        for i in range(period, len(tr)):
            atr[i] = alpha * tr[i] + (1 - alpha) * atr[i-1]
            
        return atr
    
    def calculate_parabolic_sar(self, high: np.ndarray, low: np.ndarray, close: np.ndarray,
                               af_start: float = None, af_increment: float = None, 
                               af_max: float = None) -> Tuple[np.ndarray, np.ndarray]:
        """
        Calculate Parabolic SAR for trailing stop
        
        Args:
            high: Array of high prices
            low: Array of low prices
            close: Array of close prices
            af_start: Starting acceleration factor (default: self.sar_acceleration)
            af_increment: Acceleration factor increment (default: self.sar_acceleration)
            af_max: Maximum acceleration factor (default: self.sar_max_acceleration)
            
        Returns:
            Tuple of (SAR values, trend direction: 1=up, -1=down)
        """
        if af_start is None:
            af_start = self.sar_acceleration
        if af_increment is None:
            af_increment = self.sar_acceleration
        if af_max is None:
            af_max = self.sar_max_acceleration
            
        high = self.validate_prices(high)
        low = self.validate_prices(low)
        close = self.validate_prices(close)
        
        n = len(high)
        if n < 2:
            return np.full(n, np.nan), np.full(n, np.nan)
            
        sar = np.zeros(n)
        trend = np.zeros(n)  # 1 for uptrend, -1 for downtrend
        
        # Initialize
        af = af_start
        ep = 0.0  # Extreme Point
        
        # Determine initial trend
        if close[1] > close[0]:
            trend[0] = 1  # Uptrend
            sar[0] = low[0]
            ep = high[1]
        else:
            trend[0] = -1  # Downtrend
            sar[0] = high[0]
            ep = low[1]
            
        trend[1] = trend[0]
        sar[1] = sar[0] + af * (ep - sar[0])
        
        for i in range(2, n):
            # Calculate SAR
            prev_sar = sar[i-1]
            prev_trend = trend[i-1]
            
            # Calculate new SAR
            new_sar = prev_sar + af * (ep - prev_sar)
            
            # Check for trend reversal
            if prev_trend == 1:  # Was in uptrend
                # Check if price breaks below SAR (reversal to downtrend)
                if low[i] <= new_sar:
                    trend[i] = -1  # Switch to downtrend
                    sar[i] = ep    # SAR becomes the previous extreme point
                    af = af_start  # Reset acceleration factor
                    ep = low[i]    # New extreme point is current low
                else:
                    trend[i] = 1   # Continue uptrend
                    
                    # Adjust SAR to not exceed previous two lows
                    if new_sar > low[i-1]:
                        new_sar = low[i-1]
                    if new_sar > low[i-2] if i >= 2 else float('inf'):
                        new_sar = low[i-2] if i >= 2 else new_sar
                        
                    sar[i] = new_sar
                    
                    # Update extreme point and acceleration factor
                    if high[i] > ep:
                        ep = high[i]
                        af = min(af + af_increment, af_max)
                        
            else:  # Was in downtrend
                # Check if price breaks above SAR (reversal to uptrend)
                if high[i] >= new_sar:
                    trend[i] = 1   # Switch to uptrend
                    sar[i] = ep    # SAR becomes the previous extreme point
                    af = af_start  # Reset acceleration factor
                    ep = high[i]   # New extreme point is current high
                else:
                    trend[i] = -1  # Continue downtrend
                    
                    # Adjust SAR to not exceed previous two highs
                    if new_sar < high[i-1]:
                        new_sar = high[i-1]
                    if new_sar < high[i-2] if i >= 2 else float('-inf'):
                        new_sar = high[i-2] if i >= 2 else new_sar
                        
                    sar[i] = new_sar
                    
                    # Update extreme point and acceleration factor
                    if low[i] < ep:
                        ep = low[i]
                        af = min(af + af_increment, af_max)
        
        return sar, trend

    # ===== Enhanced Indicators: Order Flow =====
    def calculate_order_flow_imbalance_signal(self, buy_volume: np.ndarray, sell_volume: np.ndarray, period: int) -> np.ndarray:
        """
        Order flow imbalance emotion signal

        Logic:
        - buy_volume > sell_volume * 1.2 → 1.0 (strong bullish emotion)
        - sell_volume > buy_volume * 1.2 → -1.0 (strong bearish emotion)
        - otherwise → 0.0 (neutral emotion)

        20% threshold ensures only significant volume imbalance generates emotion signals
        """
        # Check if enhanced indicators are enabled
        if not self.enable_enhanced_indicators:
            logger.debug("Enhanced indicators disabled, returning zero signal for order flow imbalance")
            return np.zeros_like(buy_volume)

        logger.debug(f"Calculating order flow imbalance signal with period={period}, threshold={self.imbalance_threshold}")
        signals = np.zeros_like(buy_volume)
        bullish_count = 0
        bearish_count = 0
        neutral_count = 0

        for i in range(period - 1, len(buy_volume)):
            # Calculate average buy/sell volume in window
            window_buy = np.mean(buy_volume[i - period + 1:i + 1])
            window_sell = np.mean(sell_volume[i - period + 1:i + 1])
            total = window_buy + window_sell

            if total < self.order_flow_min_total:
                signals[i] = 0.0
                neutral_count += 1
                if i >= len(buy_volume) - 10:
                    logger.debug(f"Order flow imbalance [i={i}]: Insufficient flow - buy={window_buy:.2f}, sell={window_sell:.2f}, total={total:.2f}")
                continue

            # Normalized imbalance in [-1, 1]
            norm_imbalance = self.safe_divide(window_buy - window_sell, total, 0.0)

            if norm_imbalance > self.imbalance_norm_threshold:
                signals[i] = 1.0    # Bullish emotion
                bullish_count += 1
                if i >= len(buy_volume) - 10:
                    logger.debug(f"Order flow imbalance [i={i}]: Bullish emotion - norm={norm_imbalance:.3f}, buy={window_buy:.2f}, sell={window_sell:.2f}")
            elif norm_imbalance < -self.imbalance_norm_threshold:
                signals[i] = -1.0   # Bearish emotion
                bearish_count += 1
                if i >= len(buy_volume) - 10:
                    logger.debug(f"Order flow imbalance [i={i}]: Bearish emotion - norm={norm_imbalance:.3f}, buy={window_buy:.2f}, sell={window_sell:.2f}")
            else:
                signals[i] = 0.0    # Neutral emotion
                neutral_count += 1
                if i >= len(buy_volume) - 10:
                    logger.debug(f"Order flow imbalance [i={i}]: Neutral emotion - norm={norm_imbalance:.3f}, buy={window_buy:.2f}, sell={window_sell:.2f}")

        logger.debug(f"Order flow imbalance signal summary: {bullish_count} bullish, {bearish_count} bearish, {neutral_count} neutral")
        return signals

    def calculate_bid_ask_pressure_signal(self, bid_depth: np.ndarray, ask_depth: np.ndarray, period: int) -> np.ndarray:
        """
        Bid-ask pressure ratio emotion signal

        Logic:
        - bid_depth > ask_depth * 1.5 → 1.0 (strong buying intention)
        - ask_depth > bid_depth * 1.5 → -1.0 (strong selling intention)
        - otherwise → 0.0 (pressure balance)

        50% threshold ensures only significant depth imbalance generates pressure signals
        """
        # Check if enhanced indicators are enabled
        if not self.enable_enhanced_indicators:
            logger.debug("Enhanced indicators disabled, returning zero signal for bid-ask pressure")
            return np.zeros_like(bid_depth)

        logger.debug(f"Calculating bid-ask pressure signal with period={period}, threshold={self.pressure_threshold}")
        signals = np.zeros_like(bid_depth)
        buying_pressure_count = 0
        selling_pressure_count = 0
        balance_count = 0

        for i in range(period - 1, len(bid_depth)):
            # Calculate average bid/ask depth in window
            window_bid = np.mean(bid_depth[i - period + 1:i + 1])
            window_ask = np.mean(ask_depth[i - period + 1:i + 1])

            total = window_bid + window_ask

            if total < self.depth_min_total:
                signals[i] = 0.0
                balance_count += 1
                if i >= len(bid_depth) - 10:  # Log last 10 signals
                    logger.debug(f"Bid-ask pressure [i={i}]: Insufficient depth - bid={window_bid:.2f}, ask={window_ask:.2f}, total={total:.2f}")
                continue

            # Normalized pressure in [-1, 1]
            norm_pressure = self.safe_divide(window_bid - window_ask, total, 0.0)

            if norm_pressure > 0.5:
                signals[i] = 1.0    # Buying pressure dominates
                buying_pressure_count += 1
                if i >= len(bid_depth) - 10:  # Log last 10 signals
                    logger.debug(f"Bid-ask pressure [i={i}]: Buying pressure - norm={norm_pressure:.3f}, bid={window_bid:.2f}, ask={window_ask:.2f}")
            elif norm_pressure < -0.5:
                signals[i] = -1.0   # Selling pressure dominates
                selling_pressure_count += 1
                if i >= len(bid_depth) - 10:  # Log last 10 signals
                    logger.debug(f"Bid-ask pressure [i={i}]: Selling pressure - norm={norm_pressure:.3f}, bid={window_bid:.2f}, ask={window_ask:.2f}")
            else:
                signals[i] = 0.0    # Pressure balance
                balance_count += 1
                if i >= len(bid_depth) - 10:  # Log last 10 signals
                    logger.debug(f"Bid-ask pressure [i={i}]: Pressure balance - norm={norm_pressure:.3f}, bid={window_bid:.2f}, ask={window_ask:.2f}")

        logger.debug(f"Bid-ask pressure signal summary: {buying_pressure_count} buying pressure, {selling_pressure_count} selling pressure, {balance_count} balanced")
        return signals

    # ===== Enhanced Indicators: Liquidation =====
    def calculate_liquidation_pressure_signal(self, long_liq: np.ndarray, short_liq: np.ndarray, period: int) -> np.ndarray:
        """
        Liquidation pressure emotion signal

        Logic:
        - Calculate liquidation pressure = (short_liq - long_liq) / total_liq
        - pressure > 0.3 → 1.0 (panic emotion, shorts liquidated more)
        - pressure < -0.3 → -1.0 (greed emotion, longs liquidated more)
        - otherwise → 0.0 (neutral emotion)
        """
        # Check if enhanced indicators are enabled
        if not self.enable_enhanced_indicators:
            logger.debug("Enhanced indicators disabled, returning zero signal for liquidation pressure")
            return np.zeros_like(long_liq)

        logger.debug(f"Calculating liquidation pressure signal with period={period}")
        signals = np.zeros_like(long_liq)
        panic_count = 0
        greed_count = 0
        neutral_count = 0
        insufficient_volume_count = 0

        for i in range(period - 1, len(long_liq)):
            window_long = np.sum(long_liq[i - period + 1:i + 1])
            window_short = np.sum(short_liq[i - period + 1:i + 1])
            total_liq = window_long + window_short

            if total_liq > self.liq_min_total:  # Minimum liquidation amount threshold
                pressure = self.safe_divide(window_short - window_long, total_liq, 0.0)
                if pressure > self.liq_pressure_threshold:
                    signals[i] = 1.0  # Panic emotion (more short liquidations)
                    panic_count += 1
                    if i >= len(long_liq) - 10:  # Log last 10 signals
                        logger.debug(f"Liquidation pressure [i={i}]: Panic emotion - long_liq={window_long:.0f}, short_liq={window_short:.0f}, pressure={pressure:.3f}")
                elif pressure < -self.liq_pressure_threshold:
                    signals[i] = -1.0  # Greed emotion (more long liquidations)
                    greed_count += 1
                    if i >= len(long_liq) - 10:  # Log last 10 signals
                        logger.debug(f"Liquidation pressure [i={i}]: Greed emotion - long_liq={window_long:.0f}, short_liq={window_short:.0f}, pressure={pressure:.3f}")
                else:
                    signals[i] = 0.0
                    neutral_count += 1
                    if i >= len(long_liq) - 10:  # Log last 10 signals
                        logger.debug(f"Liquidation pressure [i={i}]: Neutral emotion - long_liq={window_long:.0f}, short_liq={window_short:.0f}, pressure={pressure:.3f}")
            else:
                signals[i] = 0.0
                insufficient_volume_count += 1
                if i >= len(long_liq) - 10:  # Log last 10 signals
                    logger.debug(f"Liquidation pressure [i={i}]: Insufficient volume - long_liq={window_long:.0f}, short_liq={window_short:.0f}, total={total_liq:.0f}")

        logger.debug(f"Liquidation pressure signal summary: {panic_count} panic, {greed_count} greed, {neutral_count} neutral, {insufficient_volume_count} insufficient volume")
        return signals

    # ===== Enhanced Indicators: Open Interest =====
    def calculate_oi_price_divergence_signal(self, prices: np.ndarray, oi_data: np.ndarray, period: int) -> np.ndarray:
        """
        OI-Price divergence trend signal (Four-quadrant analysis)

        Signal logic:
        - price_up + oi_up = strong bull trend → 1.0 (buy)
        - price_down + oi_up = strong bear trend → -1.0 (sell)
        - price_up + oi_down = weak bounce → -1.0 (short the bounce)
        - price_down + oi_down = weak decline → 1.0 (buy the dip)
        - insignificant change → 0.0 (wait)
        """
        # Check if enhanced indicators are enabled
        if not self.enable_enhanced_indicators:
            logger.debug("Enhanced indicators disabled, returning zero signal for OI-price divergence")
            return np.zeros_like(prices)

        logger.debug(f"Calculating OI-price divergence signal with period={period}, threshold={self.oi_divergence_threshold}")
        signals = np.zeros_like(prices)
        strong_bull_count = 0
        strong_bear_count = 0
        weak_bounce_count = 0
        weak_decline_count = 0
        insignificant_count = 0

        for i in range(period, len(prices)):
            price_base = prices[i - period]
            oi_base = oi_data[i - period]
            price_change = self.safe_divide(prices[i] - price_base, price_base, 0.0)
            oi_change = self.safe_divide(oi_data[i] - oi_base, oi_base, 0.0)

            # Require both price and OI to exceed divergence thresholds
            if (abs(price_change) < self.oi_divergence_threshold) or (abs(oi_change) < self.oi_divergence_threshold):
                signals[i] = 0.0
                insignificant_count += 1
                if i >= len(prices) - 10:  # Log last 10 signals
                    logger.debug(f"OI-price divergence [i={i}]: Insignificant price change - price_chg={price_change:.3f}, oi_chg={oi_change:.3f}")
                continue

            # Four-quadrant signal logic
            if price_change > 0 and oi_change > 0:
                signals[i] = 1.0    # Strong bull trend
                strong_bull_count += 1
                if i >= len(prices) - 10:  # Log last 10 signals
                    logger.debug(f"OI-price divergence [i={i}]: Strong bull trend - price_chg={price_change:.3f}, oi_chg={oi_change:.3f}")
            elif price_change < 0 and oi_change > 0:
                signals[i] = -1.0   # Strong bear trend
                strong_bear_count += 1
                if i >= len(prices) - 10:  # Log last 10 signals
                    logger.debug(f"OI-price divergence [i={i}]: Strong bear trend - price_chg={price_change:.3f}, oi_chg={oi_change:.3f}")
            elif price_change > 0 and oi_change < 0:
                signals[i] = -1.0   # Weak bounce
                weak_bounce_count += 1
                if i >= len(prices) - 10:  # Log last 10 signals
                    logger.debug(f"OI-price divergence [i={i}]: Weak bounce - price_chg={price_change:.3f}, oi_chg={oi_change:.3f}")
            elif price_change < 0 and oi_change < 0:
                signals[i] = 1.0    # Weak decline
                weak_decline_count += 1
                if i >= len(prices) - 10:  # Log last 10 signals
                    logger.debug(f"OI-price divergence [i={i}]: Weak decline - price_chg={price_change:.3f}, oi_chg={oi_change:.3f}")
            else:
                signals[i] = 0.0

        logger.debug(f"OI-price divergence signal summary: {strong_bull_count} strong bull, {strong_bear_count} strong bear, {weak_bounce_count} weak bounce, {weak_decline_count} weak decline, {insignificant_count} insignificant")
        return signals

    def calculate_oi_momentum_signal(self, oi_data: np.ndarray, period: int) -> np.ndarray:
        """
        OI momentum trend signal

        Logic:
        - oi_change_rate > 15% → 1.0 (trend acceleration)
        - oi_change_rate < -15% → -1.0 (trend exhaustion)
        - within threshold → 0.0 (maintain position)
        """
        # Check if enhanced indicators are enabled
        if not self.enable_enhanced_indicators:
            logger.debug("Enhanced indicators disabled, returning zero signal for OI momentum")
            return np.zeros_like(oi_data)

        logger.debug(f"Calculating OI momentum signal with period={period}, threshold={self.oi_change_threshold}")
        signals = np.zeros_like(oi_data)
        acceleration_count = 0
        exhaustion_count = 0
        maintain_count = 0

        for i in range(period, len(oi_data)):
            base = oi_data[i - period]
            oi_change_rate = self.safe_divide(oi_data[i] - base, base, 0.0)

            if oi_change_rate > self.oi_change_threshold:
                signals[i] = 1.0    # Trend acceleration
                acceleration_count += 1
                if i >= len(oi_data) - 10:  # Log last 10 signals
                    logger.debug(f"OI momentum [i={i}]: Trend acceleration - oi_change_rate={oi_change_rate:.3f}")
            elif oi_change_rate < -self.oi_change_threshold:
                signals[i] = -1.0   # Trend exhaustion
                exhaustion_count += 1
                if i >= len(oi_data) - 10:  # Log last 10 signals
                    logger.debug(f"OI momentum [i={i}]: Trend exhaustion - oi_change_rate={oi_change_rate:.3f}")
            else:
                signals[i] = 0.0    # Maintain current state
                maintain_count += 1
                if i >= len(oi_data) - 10:  # Log last 10 signals
                    logger.debug(f"OI momentum [i={i}]: Maintain position - oi_change_rate={oi_change_rate:.3f}")

        logger.debug(f"OI momentum signal summary: {acceleration_count} acceleration, {exhaustion_count} exhaustion, {maintain_count} maintain")
        return signals

    # ===== Enhanced Calculation Methods =====
    def calculate_enhanced_emotion_index(self, high: np.ndarray, low: np.ndarray, close: np.ndarray,
                                       order_flow_data: Optional[dict] = None,
                                       liquidation_data: Optional[dict] = None) -> np.ndarray:
        """
        Calculate enhanced emotion index including order flow and liquidation data

        Components:
        - Original 12 RSI and CandleRange indicators
        - 8 order flow indicators (if data available)
        - 4 liquidation indicators (if data available)

        Returns: Enhanced emotion index [-1, 1]
        """
        logger.debug("Calculating enhanced emotion index")
        all_emotion_indicators = []
        indicator_count = 0

        # Original 12 emotion indicators
        logger.debug("Adding original 12 emotion indicators (RSI + CandleRange)")
        for period in self.rsi_periods:
            oscillator = self.calculate_rescaled_rsi(close, period)
            all_emotion_indicators.append(oscillator)
            indicator_count += 1

        for period in self.candle_periods:
            oscillator = self.calculate_rescaled_candle_range(high, low, close, period)
            all_emotion_indicators.append(oscillator)
            indicator_count += 1

        # Order flow indicators (if available and enabled)
        if self.enable_enhanced_indicators and order_flow_data is not None:
            logger.debug("Adding order flow indicators")
            for period in self.order_flow_periods:
                signal = self.calculate_order_flow_imbalance_signal(
                    order_flow_data['buy_volume'],
                    order_flow_data['sell_volume'],
                    period
                )
                all_emotion_indicators.append(signal)
                indicator_count += 1

            for period in self.bid_ask_periods:
                signal = self.calculate_bid_ask_pressure_signal(
                    order_flow_data['bid_depth'],
                    order_flow_data['ask_depth'],
                    period
                )
                all_emotion_indicators.append(signal)
                indicator_count += 1
        else:
            logger.debug("Order flow data not available or enhanced indicators disabled")

        # Liquidation indicators (if available and enabled)
        if self.enable_enhanced_indicators and liquidation_data is not None:
            logger.debug("Adding liquidation indicators")
            for period in self.liquidation_periods:
                signal = self.calculate_liquidation_pressure_signal(
                    liquidation_data['long_liquidations'],
                    liquidation_data['short_liquidations'],
                    period
                )
                all_emotion_indicators.append(signal)
                indicator_count += 1
        else:
            logger.debug("Liquidation data not available or enhanced indicators disabled")

        # Calculate enhanced emotion index
        all_indicators = np.array(all_emotion_indicators)
        logger.debug(f"Enhanced emotion index using {indicator_count} indicators")

        # Replace NaN with 0.0 (insufficient data) then take mean
        with np.errstate(invalid='ignore'):
            all_indicators = np.nan_to_num(all_indicators, nan=0.0)
            enhanced_emotion_index = np.mean(all_indicators, axis=0)

        # Log final statistics
        valid_indices = ~np.isnan(enhanced_emotion_index)
        if np.any(valid_indices):
            final_range = [np.nanmin(enhanced_emotion_index), np.nanmax(enhanced_emotion_index)]
            final_mean = np.nanmean(enhanced_emotion_index)
            logger.debug(f"Enhanced emotion index range: [{final_range[0]:.3f}, {final_range[1]:.3f}], mean: {final_mean:.3f}")

        return enhanced_emotion_index

    def calculate_enhanced_trend_score(self, prices: np.ndarray, oi_data: Optional[np.ndarray] = None) -> np.ndarray:
        """
        Calculate enhanced trend score including OI data

        Indicator composition:
        - Original 40 trend indicators: ROC(10) + SMA(10) + Crossover(10) + LinearRegression(10)
        - New 4 OI trend indicators: OI_divergence(2) + OI_momentum(2)
        - Total 44 indicators with equal weight

        Returns: Enhanced trend score [-1, 1]
        """
        logger.debug("Calculating enhanced trend score")
        all_signals = []
        indicator_count = 0

        # Original 40 trend indicators
        logger.debug("Adding original 40 trend indicators")
        for period in self.roc_periods:
            signals = self.calculate_roc_signal(prices, period)
            all_signals.append(signals)
            indicator_count += 1

        for period in self.sma_periods:
            signals = self.calculate_sma_signal(prices, period)
            all_signals.append(signals)
            indicator_count += 1

        for short, long in self.crossover_pairs:
            signals = self.calculate_crossover_signal(prices, short, long)
            all_signals.append(signals)
            indicator_count += 1

        for period in self.lr_periods:
            signals = self.calculate_lr_signal(prices, period)
            all_signals.append(signals)
            indicator_count += 1

        # New OI trend indicators (if data available and enabled)
        if self.enable_enhanced_indicators and oi_data is not None:
            logger.debug("Adding OI trend indicators")
            oi_indicators_added = 0

            for period_hours in [24, 72]:  # Convert to data points
                period_points = period_hours * self.points_per_hour  # points per hour
                if len(prices) >= period_points:
                    signals = self.calculate_oi_price_divergence_signal(prices, oi_data, period_points)
                    all_signals.append(signals)
                    indicator_count += 1
                    oi_indicators_added += 1
                    logger.debug(f"Added OI-price divergence indicator with {period_hours}h period")

            for period_hours in [24, 168]:
                period_points = period_hours * self.points_per_hour  # points per hour
                if len(oi_data) >= period_points:
                    signals = self.calculate_oi_momentum_signal(oi_data, period_points)
                    all_signals.append(signals)
                    indicator_count += 1
                    oi_indicators_added += 1
                    logger.debug(f"Added OI momentum indicator with {period_hours}h period")

            logger.debug(f"Successfully added {oi_indicators_added} OI indicators")
        else:
            # OI data not available or enhanced indicators disabled, fill with 0.0 for 4 OI indicators
            if not self.enable_enhanced_indicators:
                logger.debug("Enhanced indicators disabled, skipping OI trend indicators")
            else:
                logger.debug("OI data not available, skipping OI trend indicators")

            for _ in range(4):
                all_signals.append(np.zeros_like(prices))
                indicator_count += 1

        # Calculate enhanced trend score
        all_signals = np.array(all_signals)
        logger.debug(f"Enhanced trend score using {indicator_count} indicators")

        with np.errstate(invalid='ignore'):
            enhanced_trend_score = np.nanmean(all_signals, axis=0)

        # Log final statistics
        valid_indices = ~np.isnan(enhanced_trend_score)
        if np.any(valid_indices):
            final_range = [np.nanmin(enhanced_trend_score), np.nanmax(enhanced_trend_score)]
            final_mean = np.nanmean(enhanced_trend_score)
            logger.debug(f"Enhanced trend score range: [{final_range[0]:.3f}, {final_range[1]:.3f}], mean: {final_mean:.3f}")

        return enhanced_trend_score

def test_technical_indicators():
    """Test function for technical indicators"""
    # Create sample data
    np.random.seed(42)
    prices = np.cumsum(np.random.randn(1000) * 0.01) + 100
    high = prices + np.random.rand(1000) * 2
    low = prices - np.random.rand(1000) * 2
    
    ti = TechnicalIndicators()
    
    # Test trend score calculation
    trend_score = ti.calculate_trend_score(prices)
    logger.info(f"Trend score range: [{np.nanmin(trend_score):.3f}, {np.nanmax(trend_score):.3f}]")
    
    # Test emotion index calculation
    emotion_index = ti.calculate_emotion_index(high, low, prices)
    logger.info(f"Emotion index range: [{np.nanmin(emotion_index):.3f}, {np.nanmax(emotion_index):.3f}]")
    
    return trend_score, emotion_index

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_technical_indicators()
