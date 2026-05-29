"""
Anchoring Mechanism Module for Trend-Emotion-Timing Framework
Implements the core anchoring logic that only updates trend scores when emotion changes sign
"""

import numpy as np
import logging
from typing import Tuple

logger = logging.getLogger(__name__)

class AnchoringMechanism:
    """
    Implements the anchoring mechanism that updates trend scores only when emotion index changes sign
    """

    def __init__(self, max_anchor_hold_bars: int = 96):
        """
        Args:
            max_anchor_hold_bars: 最大锚定保持期限（K线数）
                                 默认96根 = 24小时（15分钟周期）
                                 防止使用过时的锚定趋势
        """
        self.last_emotion_sign = None
        self.anchored_trend_history = []
        self.max_anchor_hold_bars = max_anchor_hold_bars
    
    def calculate_anchored_trend_score(self, trend_score: np.ndarray, emotion_index: np.ndarray) -> np.ndarray:
        """
        Calculate anchored trend score using the core anchoring mechanism with expiry

        Args:
            trend_score: Array of trend scores [-1, 1]
            emotion_index: Array of emotion indices [-1, 1]

        Returns:
            anchored_trend: Array of anchored trend scores
        """
        if len(trend_score) != len(emotion_index):
            raise ValueError("Trend score and emotion index arrays must have same length")

        anchored_trend = np.full_like(trend_score, np.nan)
        previous_emotion_sign = None
        bars_since_last_anchor = 0  # 追踪距离上次锚定的K线数

        for i in range(len(trend_score)):
            if np.isnan(trend_score[i]) or np.isnan(emotion_index[i]):
                continue

            current_emotion_sign = np.sign(emotion_index[i])

            # Update anchored trend in these cases:
            # 1. First valid data point
            # 2. Emotion index changes sign (including from/to zero)
            # 3. Anchored trend expired (held too long) - 新增超时机制
            should_update = (
                i == 0 or
                previous_emotion_sign is None or
                current_emotion_sign != previous_emotion_sign or
                bars_since_last_anchor >= self.max_anchor_hold_bars  # 超时强制更新
            )

            if should_update:
                # 记录更新原因（在bars_since_last_anchor重置前）
                is_expired = bars_since_last_anchor >= self.max_anchor_hold_bars

                anchored_trend[i] = trend_score[i]

                if is_expired:
                    logger.debug(f"Index {i}: Anchored trend expired (held {bars_since_last_anchor} bars), "
                               f"force updating to {trend_score[i]:.3f}")
                else:
                    logger.debug(f"Index {i}: Emotion sign changed from {previous_emotion_sign} to {current_emotion_sign}, "
                               f"updating anchored trend to {trend_score[i]:.3f}")

                bars_since_last_anchor = 0  # 重置计数器
            else:
                # Keep the previous anchored trend value
                if i > 0:
                    anchored_trend[i] = anchored_trend[i-1]
                    bars_since_last_anchor += 1

            previous_emotion_sign = current_emotion_sign

        return anchored_trend
    
    def calculate_timing_indicator(self, anchored_trend: np.ndarray, emotion_index: np.ndarray) -> np.ndarray:
        """
        Calculate timing indicator as the difference between anchored trend and emotion index
        
        Args:
            anchored_trend: Array of anchored trend scores
            emotion_index: Array of emotion indices
            
        Returns:
            timing_indicator: Array of timing indicators
        """
        timing_indicator = anchored_trend - emotion_index
        return timing_indicator
    
    def get_signal_interpretation(self, timing_value: float) -> str:
        """
        Interpret timing indicator value into actionable signals
        
        Args:
            timing_value: Current timing indicator value
            
        Returns:
            Signal interpretation string
        """
        if timing_value > 1.0:
            return "STRONG_BUY"  # Uptrend + Oversold
        elif timing_value < -1.0:
            return "STRONG_SELL"  # Downtrend + Overbought
        elif timing_value > 0.5:
            return "BUY"
        elif timing_value < -0.5:
            return "SELL"
        else:
            return "NEUTRAL"
    
    def analyze_signal_distribution(self, timing_indicators: np.ndarray) -> dict:
        """
        Analyze the distribution of timing indicator signals
        
        Args:
            timing_indicators: Array of timing indicators
            
        Returns:
            Dictionary with signal statistics
        """
        valid_signals = timing_indicators[~np.isnan(timing_indicators)]
        
        if len(valid_signals) == 0:
            return {"error": "No valid signals found"}
        
        stats = {
            "total_signals": len(valid_signals),
            "strong_buy_count": np.sum(valid_signals > 1.0),
            "buy_count": np.sum((valid_signals > 0.5) & (valid_signals <= 1.0)),
            "neutral_count": np.sum((valid_signals >= -0.5) & (valid_signals <= 0.5)),
            "sell_count": np.sum((valid_signals < -0.5) & (valid_signals >= -1.0)),
            "strong_sell_count": np.sum(valid_signals < -1.0),
            "mean_timing": np.mean(valid_signals),
            "std_timing": np.std(valid_signals),
            "min_timing": np.min(valid_signals),
            "max_timing": np.max(valid_signals)
        }
        
        # Calculate percentages
        total = stats["total_signals"]
        stats["strong_buy_pct"] = (stats["strong_buy_count"] / total) * 100
        stats["buy_pct"] = (stats["buy_count"] / total) * 100
        stats["neutral_pct"] = (stats["neutral_count"] / total) * 100
        stats["sell_pct"] = (stats["sell_count"] / total) * 100
        stats["strong_sell_pct"] = (stats["strong_sell_count"] / total) * 100
        
        return stats
    
    def detect_emotion_sign_changes(self, emotion_index: np.ndarray) -> np.ndarray:
        """
        Detect points where emotion index changes sign
        
        Args:
            emotion_index: Array of emotion indices
            
        Returns:
            Boolean array indicating sign change points
        """
        sign_changes = np.zeros(len(emotion_index), dtype=bool)
        
        previous_sign = None
        for i in range(len(emotion_index)):
            if not np.isnan(emotion_index[i]):
                current_sign = np.sign(emotion_index[i])
                
                if previous_sign is not None and current_sign != previous_sign:
                    sign_changes[i] = True
                    
                previous_sign = current_sign
        
        return sign_changes
    
    def validate_anchoring_effectiveness(self, trend_score: np.ndarray, 
                                       emotion_index: np.ndarray,
                                       anchored_trend: np.ndarray) -> dict:
        """
        Validate the effectiveness of the anchoring mechanism
        
        Args:
            trend_score: Original trend scores
            emotion_index: Emotion indices
            anchored_trend: Anchored trend scores
            
        Returns:
            Dictionary with validation metrics
        """
        sign_changes = self.detect_emotion_sign_changes(emotion_index)
        total_sign_changes = np.sum(sign_changes)
        
        # Count how many times anchored trend was updated
        anchored_changes = np.zeros(len(anchored_trend), dtype=bool)
        for i in range(1, len(anchored_trend)):
            if not (np.isnan(anchored_trend[i]) or np.isnan(anchored_trend[i-1])):
                if anchored_trend[i] != anchored_trend[i-1]:
                    anchored_changes[i] = True
        
        total_anchored_changes = np.sum(anchored_changes)
        
        # Calculate correlation between original and anchored trend
        valid_mask = ~(np.isnan(trend_score) | np.isnan(anchored_trend))
        if np.sum(valid_mask) > 1:
            correlation = np.corrcoef(trend_score[valid_mask], anchored_trend[valid_mask])[0, 1]
        else:
            correlation = np.nan
        
        validation_metrics = {
            "emotion_sign_changes": total_sign_changes,
            "anchored_trend_updates": total_anchored_changes,
            "update_efficiency": total_anchored_changes / max(total_sign_changes, 1),
            "trend_correlation": correlation,
            "anchoring_stability": np.sum(anchored_changes) / len(anchored_trend),
            "emotion_volatility": np.nanstd(emotion_index),
            "trend_volatility": np.nanstd(trend_score),
            "anchored_trend_volatility": np.nanstd(anchored_trend)
        }
        
        return validation_metrics

def test_anchoring_mechanism():
    """Test function for anchoring mechanism"""
    logger.info("Testing Anchoring Mechanism...")
    
    # Create sample data with realistic patterns
    np.random.seed(42)
    n_points = 1000
    
    # Create trending data with noise
    base_trend = np.linspace(-0.5, 0.5, n_points)
    trend_noise = np.random.randn(n_points) * 0.1
    trend_score = np.tanh(base_trend + trend_noise)  # Keep in [-1, 1] range
    
    # Create oscillating emotion data that changes sign periodically
    emotion_base = np.sin(np.linspace(0, 10 * np.pi, n_points))
    emotion_noise = np.random.randn(n_points) * 0.2
    emotion_index = np.tanh(emotion_base + emotion_noise) * 0.8  # Keep in [-1, 1] range
    
    # Test anchoring mechanism
    anchoring = AnchoringMechanism()
    
    anchored_trend = anchoring.calculate_anchored_trend_score(trend_score, emotion_index)
    timing_indicator = anchoring.calculate_timing_indicator(anchored_trend, emotion_index)
    
    # Analyze results
    signal_stats = anchoring.analyze_signal_distribution(timing_indicator)
    validation_metrics = anchoring.validate_anchoring_effectiveness(
        trend_score, emotion_index, anchored_trend
    )
    
    logger.info("Signal Distribution:")
    for key, value in signal_stats.items():
        if isinstance(value, float):
            logger.info(f"  {key}: {value:.3f}")
        else:
            logger.info(f"  {key}: {value}")
    
    logger.info("Validation Metrics:")
    for key, value in validation_metrics.items():
        if isinstance(value, float):
            logger.info(f"  {key}: {value:.3f}")
        else:
            logger.info(f"  {key}: {value}")
    
    return anchored_trend, timing_indicator, signal_stats, validation_metrics

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_anchoring_mechanism()