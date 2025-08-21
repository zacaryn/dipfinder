"""
Stock analysis module for identifying dips and opportunities.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class DipAnalysis:
    """Container for dip analysis results."""
    symbol: str
    current_price: float
    dip_percentage: float
    dip_from_high: float
    opportunity_score: float
    trend: str  # 'upward', 'downward', 'sideways'
    support_level: Optional[float]
    resistance_level: Optional[float]
    volume_trend: str  # 'increasing', 'decreasing', 'stable'
    recommendation: str  # 'strong_buy', 'buy', 'hold', 'sell', 'strong_sell'


@dataclass
class TimeFrameAnalysis:
    """Analysis results for different time frames."""
    daily: DipAnalysis
    weekly: DipAnalysis
    monthly: DipAnalysis


class StockAnalyzer:
    """Analyzes stock data to identify dips and opportunities."""
    
    def __init__(self):
        self.analysis_cache = {}
    
    def calculate_moving_averages(self, data: pd.DataFrame) -> pd.DataFrame:
        """Calculate various moving averages."""
        data = data.copy()
        data['MA_5'] = data['Close'].rolling(window=5).mean()
        data['MA_10'] = data['Close'].rolling(window=10).mean()
        data['MA_20'] = data['Close'].rolling(window=20).mean()
        data['MA_50'] = data['Close'].rolling(window=50).mean()
        data['MA_200'] = data['Close'].rolling(window=200).mean()
        return data
    
    def calculate_rsi(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Relative Strength Index."""
        delta = data['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_bollinger_bands(self, data: pd.DataFrame, period: int = 20, std_dev: int = 2) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """Calculate Bollinger Bands."""
        ma = data['Close'].rolling(window=period).mean()
        std = data['Close'].rolling(window=period).std()
        upper_band = ma + (std * std_dev)
        lower_band = ma - (std * std_dev)
        return upper_band, ma, lower_band
    
    def identify_support_resistance(self, data: pd.DataFrame, window: int = 20) -> Tuple[Optional[float], Optional[float]]:
        """Identify support and resistance levels."""
        try:
            # Find local minima and maxima
            recent_data = data.tail(50)  # Use last 50 days
            
            # Support level (recent lows)
            low_points = recent_data['Low'].rolling(window=window, center=True).min()
            support_candidates = recent_data[recent_data['Low'] == low_points]['Low']
            support_level = support_candidates.median() if not support_candidates.empty else None
            
            # Resistance level (recent highs)
            high_points = recent_data['High'].rolling(window=window, center=True).max()
            resistance_candidates = recent_data[recent_data['High'] == high_points]['High']
            resistance_level = resistance_candidates.median() if not resistance_candidates.empty else None
            
            return support_level, resistance_level
        except Exception as e:
            logger.warning(f"Error calculating support/resistance: {str(e)}")
            return None, None
    
    def calculate_volume_trend(self, data: pd.DataFrame, period: int = 10) -> str:
        """Determine volume trend."""
        try:
            recent_volume = data['Volume'].tail(period)
            earlier_volume = data['Volume'].tail(period * 2).head(period)
            
            if recent_volume.mean() > earlier_volume.mean() * 1.1:
                return 'increasing'
            elif recent_volume.mean() < earlier_volume.mean() * 0.9:
                return 'decreasing'
            else:
                return 'stable'
        except:
            return 'stable'
    
    def determine_trend(self, data: pd.DataFrame) -> str:
        """Determine overall price trend."""
        try:
            # Use multiple moving averages to determine trend
            data_with_ma = self.calculate_moving_averages(data)
            recent_data = data_with_ma.tail(10)
            
            # Check if price is above/below moving averages
            above_ma5 = recent_data['Close'].iloc[-1] > recent_data['MA_5'].iloc[-1]
            above_ma20 = recent_data['Close'].iloc[-1] > recent_data['MA_20'].iloc[-1]
            above_ma50 = recent_data['Close'].iloc[-1] > recent_data['MA_50'].iloc[-1]
            
            # Check if moving averages are trending up/down
            ma5_trend = recent_data['MA_5'].iloc[-1] > recent_data['MA_5'].iloc[-5]
            ma20_trend = recent_data['MA_20'].iloc[-1] > recent_data['MA_20'].iloc[-5]
            
            upward_signals = sum([above_ma5, above_ma20, above_ma50, ma5_trend, ma20_trend])
            
            if upward_signals >= 4:
                return 'upward'
            elif upward_signals <= 1:
                return 'downward'
            else:
                return 'sideways'
        except:
            return 'sideways'
    
    def calculate_opportunity_score(self, data: pd.DataFrame, current_price: float) -> float:
        """
        Calculate opportunity score based on multiple factors.
        Score ranges from 0-100, higher is better opportunity.
        """
        try:
            score = 50  # Base score
            
            # RSI analysis (oversold is good opportunity)
            rsi = self.calculate_rsi(data)
            latest_rsi = rsi.iloc[-1] if not rsi.empty else 50
            if latest_rsi < 30:
                score += 20  # Oversold
            elif latest_rsi < 40:
                score += 10
            elif latest_rsi > 70:
                score -= 20  # Overbought
            elif latest_rsi > 60:
                score -= 10
            
            # Bollinger Bands analysis
            upper_bb, middle_bb, lower_bb = self.calculate_bollinger_bands(data)
            if not lower_bb.empty and current_price < lower_bb.iloc[-1]:
                score += 15  # Below lower Bollinger Band
            elif not upper_bb.empty and current_price > upper_bb.iloc[-1]:
                score -= 15  # Above upper Bollinger Band
            
            # Volume trend (increasing volume on dips is good)
            volume_trend = self.calculate_volume_trend(data)
            if volume_trend == 'increasing':
                score += 10
            elif volume_trend == 'decreasing':
                score -= 5
            
            # Distance from 52-week high
            year_high = data['High'].tail(252).max()  # Approximate 1 year
            distance_from_high = (year_high - current_price) / year_high * 100
            if distance_from_high > 30:
                score += 15
            elif distance_from_high > 20:
                score += 10
            elif distance_from_high > 10:
                score += 5
            
            # Moving average position
            data_with_ma = self.calculate_moving_averages(data)
            if not data_with_ma.empty:
                ma20 = data_with_ma['MA_20'].iloc[-1]
                ma50 = data_with_ma['MA_50'].iloc[-1]
                
                if current_price < ma50 < ma20:  # Price below both MAs, good entry
                    score += 10
                elif current_price > ma20 > ma50:  # Strong uptrend
                    score -= 5
            
            return max(0, min(100, score))  # Clamp between 0-100
            
        except Exception as e:
            logger.warning(f"Error calculating opportunity score: {str(e)}")
            return 50  # Default neutral score
    
    def get_recommendation(self, analysis: DipAnalysis) -> str:
        """Get buy/sell recommendation based on analysis."""
        score = analysis.opportunity_score
        
        if score >= 80:
            return 'strong_buy'
        elif score >= 65:
            return 'buy'
        elif score >= 35:
            return 'hold'
        elif score >= 20:
            return 'sell'
        else:
            return 'strong_sell'
    
    def analyze_stock_dip(self, symbol: str, data: pd.DataFrame, timeframe: str = 'daily') -> DipAnalysis:
        """
        Analyze a stock for dip opportunities.
        
        Args:
            symbol: Stock ticker symbol
            data: Stock price data
            timeframe: Analysis timeframe ('daily', 'weekly', 'monthly')
        
        Returns:
            DipAnalysis object with results
        """
        try:
            if data.empty:
                raise ValueError(f"No data available for {symbol}")
            
            current_price = float(data['Close'].iloc[-1])
            
            # Calculate dip percentage from recent high
            if timeframe == 'daily':
                period_high = data['High'].tail(5).max()  # 5-day high
            elif timeframe == 'weekly':
                period_high = data['High'].tail(20).max()  # 20-day high
            else:  # monthly
                period_high = data['High'].tail(60).max()  # 60-day high
            
            # Calculate return percentage over timeframe
            if timeframe == 'daily' or timeframe == '1d':
                period_start = data['Close'].iloc[-2] if len(data) >= 2 else data['Close'].iloc[0]
            elif timeframe == 'weekly' or timeframe == '5d':
                period_start = data['Close'].iloc[-6] if len(data) >= 6 else data['Close'].iloc[0]
            elif timeframe == '1mo':
                period_start = data['Close'].iloc[-22] if len(data) >= 22 else data['Close'].iloc[0]
            elif timeframe == '3mo':
                period_start = data['Close'].iloc[-66] if len(data) >= 66 else data['Close'].iloc[0]
            elif timeframe == '6mo':
                period_start = data['Close'].iloc[-126] if len(data) >= 126 else data['Close'].iloc[0]
            elif timeframe == '1y':
                period_start = data['Close'].iloc[-252] if len(data) >= 252 else data['Close'].iloc[0]
            else:
                period_start = data['Close'].iloc[-22] if len(data) >= 22 else data['Close'].iloc[0]
            
            return_percentage = ((current_price - period_start) / period_start) * 100
            overall_dip = -return_percentage
            dip_from_high = overall_dip  # Keep consistent
            
            # Get trend and other metrics
            trend = self.determine_trend(data)
            support_level, resistance_level = self.identify_support_resistance(data)
            volume_trend = self.calculate_volume_trend(data)
            opportunity_score = self.calculate_opportunity_score(data, current_price)
            
            analysis = DipAnalysis(
                symbol=symbol,
                current_price=current_price,
                dip_percentage=overall_dip,
                dip_from_high=dip_from_high,
                opportunity_score=opportunity_score,
                trend=trend,
                support_level=support_level,
                resistance_level=resistance_level,
                volume_trend=volume_trend,
                recommendation=''  # Will be set below
            )
            
            analysis.recommendation = self.get_recommendation(analysis)
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {str(e)}")
            # Return default analysis
            return DipAnalysis(
                symbol=symbol,
                current_price=0.0,
                dip_percentage=0.0,
                dip_from_high=0.0,
                opportunity_score=0.0,
                trend='unknown',
                support_level=None,
                resistance_level=None,
                volume_trend='unknown',
                recommendation='hold'
            )
    
    def analyze_multiple_timeframes(self, symbol: str, data: pd.DataFrame) -> TimeFrameAnalysis:
        """Analyze stock across multiple timeframes."""
        daily = self.analyze_stock_dip(symbol, data, 'daily')
        weekly = self.analyze_stock_dip(symbol, data, 'weekly')
        monthly = self.analyze_stock_dip(symbol, data, 'monthly')
        
        return TimeFrameAnalysis(
            daily=daily,
            weekly=weekly,
            monthly=monthly
        )
    
    def rank_opportunities(self, analyses: List[DipAnalysis]) -> List[DipAnalysis]:
        """Rank stocks by opportunity score (highest first)."""
        return sorted(analyses, key=lambda x: x.opportunity_score, reverse=True)
    
    def filter_dips(self, analyses: List[DipAnalysis], min_dip_percent: float = 5.0) -> List[DipAnalysis]:
        """Filter stocks that are in a significant dip."""
        return [analysis for analysis in analyses if analysis.dip_percentage >= min_dip_percent]
