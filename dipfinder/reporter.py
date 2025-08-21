"""Reporting system for generating different types of reports."""

import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import seaborn as sns
from .analyzer import DipAnalysis, TimeFrameAnalysis
from .portfolio import WatchlistStock
import logging

logger = logging.getLogger(__name__)


class StockReporter:
    """Generates various reports for stock analysis."""
    
    def __init__(self):
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
    
    def format_currency(self, value: float) -> str:
        return f"${value:.2f}"
    
    def format_percentage(self, value: float) -> str:
        return f"{value:.1f}%"
    
    def generate_summary_report(self, analyses: List[DipAnalysis]) -> Dict:
        """Generate a summary report with key statistics."""
        if not analyses:
            return {"error": "No analysis data available"}
        
        total_stocks = len(analyses)
        stocks_in_dip = len([a for a in analyses if a.dip_percentage > 5])
        strong_opportunities = len([a for a in analyses if a.opportunity_score > 70])
        buy_recommendations = len([a for a in analyses if 'buy' in a.recommendation])
        
        avg_dip = sum(a.dip_percentage for a in analyses) / total_stocks
        avg_opportunity = sum(a.opportunity_score for a in analyses) / total_stocks
        
        upward_trends = len([a for a in analyses if a.trend == 'upward'])
        downward_trends = len([a for a in analyses if a.trend == 'downward'])
        
        return {
            'total_stocks': total_stocks,
            'stocks_in_dip': stocks_in_dip,
            'strong_opportunities': strong_opportunities,
            'buy_recommendations': buy_recommendations,
            'average_dip_percentage': avg_dip,
            'average_opportunity_score': avg_opportunity,
            'upward_trends': upward_trends,
            'downward_trends': downward_trends,
            'dip_ratio': stocks_in_dip / total_stocks if total_stocks > 0 else 0,
            'opportunity_ratio': strong_opportunities / total_stocks if total_stocks > 0 else 0
        }
    
    # Summary display handled by GUI
    
    def save_csv_report(self, analyses: List[DipAnalysis], filename: str) -> bool:
        """Save analysis results to CSV file."""
        try:
            data = []
            for analysis in analyses:
                data.append({
                    'Symbol': analysis.symbol,
                    'Current_Price': analysis.current_price,
                    'Dip_Percentage': analysis.dip_percentage,
                    'Dip_From_High': analysis.dip_from_high,
                    'Opportunity_Score': analysis.opportunity_score,
                    'Trend': analysis.trend,
                    'Support_Level': analysis.support_level,
                    'Resistance_Level': analysis.resistance_level,
                    'Volume_Trend': analysis.volume_trend,
                    'Recommendation': analysis.recommendation
                })
            
            df = pd.DataFrame(data)
            df.to_csv(filename, index=False)
            logger.info(f"Report saved to {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving CSV report: {str(e)}")
            return False
