"""
Data visualization module for creating charts and graphs.
"""

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
import os
from .analyzer import DipAnalysis
import logging

logger = logging.getLogger(__name__)


class StockVisualizer:
    """Creates visualizations for stock analysis."""
    
    def __init__(self, output_dir: str = "charts"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Set up plotting style
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
        
        # Configure matplotlib
        plt.rcParams['figure.figsize'] = (12, 8)
        plt.rcParams['font.size'] = 10
        plt.rcParams['axes.titlesize'] = 14
        plt.rcParams['axes.labelsize'] = 12
    
    def plot_price_chart(self, symbol: str, data: pd.DataFrame, save: bool = True) -> Optional[str]:
        """
        Create a price chart with moving averages and volume.
        
        Args:
            symbol: Stock ticker symbol
            data: Stock price data
            save: Whether to save the chart to file
        
        Returns:
            Filename if saved, None otherwise
        """
        try:
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10), 
                                         gridspec_kw={'height_ratios': [3, 1]})
            
            # Price chart with moving averages
            ax1.plot(data.index, data['Close'], label='Close Price', linewidth=2, color='blue')
            
            # Calculate and plot moving averages
            data['MA_20'] = data['Close'].rolling(window=20).mean()
            data['MA_50'] = data['Close'].rolling(window=50).mean()
            
            ax1.plot(data.index, data['MA_20'], label='20-day MA', alpha=0.7, color='orange')
            ax1.plot(data.index, data['MA_50'], label='50-day MA', alpha=0.7, color='green')
            
            # Add Bollinger Bands
            ma_20 = data['MA_20']
            std_20 = data['Close'].rolling(window=20).std()
            upper_band = ma_20 + (std_20 * 2)
            lower_band = ma_20 - (std_20 * 2)
            
            ax1.fill_between(data.index, upper_band, lower_band, alpha=0.2, color='gray', label='Bollinger Bands')
            
            ax1.set_title(f'{symbol} - Price Chart with Technical Indicators')
            ax1.set_ylabel('Price ($)')
            ax1.legend()
            ax1.grid(True, alpha=0.3)
            
            # Volume chart
            colors = ['red' if close < open_ else 'green' 
                     for close, open_ in zip(data['Close'], data['Open'])]
            ax2.bar(data.index, data['Volume'], color=colors, alpha=0.6)
            ax2.set_title('Volume')
            ax2.set_ylabel('Volume')
            ax2.set_xlabel('Date')
            ax2.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            if save:
                filename = f"{symbol}_price_chart_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                filepath = os.path.join(self.output_dir, filename)
                plt.savefig(filepath, dpi=300, bbox_inches='tight')
                plt.close()
                logger.info(f"Price chart saved to {filepath}")
                return filepath
            else:
                plt.show()
                return None
                
        except Exception as e:
            logger.error(f"Error creating price chart for {symbol}: {str(e)}")
            return None
    
    def plot_opportunity_heatmap(self, analyses: List[DipAnalysis], save: bool = True) -> Optional[str]:
        """
        Create a heatmap showing opportunity scores and dip percentages.
        
        Args:
            analyses: List of stock analyses
            save: Whether to save the chart to file
        
        Returns:
            Filename if saved, None otherwise
        """
        try:
            if not analyses:
                logger.warning("No analysis data for heatmap")
                return None
            
            # Prepare data
            symbols = [a.symbol for a in analyses]
            opportunity_scores = [a.opportunity_score for a in analyses]
            dip_percentages = [a.dip_percentage for a in analyses]
            
            # Create data matrix
            data_matrix = np.array([opportunity_scores, dip_percentages])
            
            fig, ax = plt.subplots(figsize=(max(8, len(symbols) * 0.8), 6))
            
            # Create heatmap
            sns.heatmap(data_matrix, 
                       xticklabels=symbols,
                       yticklabels=['Opportunity Score', 'Dip Percentage'],
                       annot=True, 
                       fmt='.1f',
                       cmap='RdYlGn_r',
                       ax=ax,
                       cbar_kws={'label': 'Value'})
            
            ax.set_title('Stock Opportunity Heatmap')
            plt.xticks(rotation=45, ha='right')
            plt.tight_layout()
            
            if save:
                filename = f"opportunity_heatmap_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                filepath = os.path.join(self.output_dir, filename)
                plt.savefig(filepath, dpi=300, bbox_inches='tight')
                plt.close()
                logger.info(f"Heatmap saved to {filepath}")
                return filepath
            else:
                plt.show()
                return None
                
        except Exception as e:
            logger.error(f"Error creating heatmap: {str(e)}")
            return None
    
    def plot_portfolio_summary(self, analyses: List[DipAnalysis], save: bool = True) -> Optional[str]:
        """
        Create a summary dashboard for the portfolio.
        
        Args:
            analyses: List of stock analyses
            save: Whether to save the chart to file
        
        Returns:
            Filename if saved, None otherwise
        """
        try:
            if not analyses:
                logger.warning("No analysis data for portfolio summary")
                return None
            
            fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
            
            # 1. Opportunity Score Distribution
            opportunity_scores = [a.opportunity_score for a in analyses]
            ax1.hist(opportunity_scores, bins=10, color='skyblue', alpha=0.7, edgecolor='black')
            ax1.set_title('Opportunity Score Distribution')
            ax1.set_xlabel('Opportunity Score')
            ax1.set_ylabel('Number of Stocks')
            ax1.axvline(np.mean(opportunity_scores), color='red', linestyle='--', 
                       label=f'Mean: {np.mean(opportunity_scores):.1f}')
            ax1.legend()
            ax1.grid(True, alpha=0.3)
            
            # 2. Dip Percentage vs Opportunity Score Scatter
            dip_percentages = [a.dip_percentage for a in analyses]
            colors = ['red' if score > 70 else 'orange' if score > 50 else 'green' 
                     for score in opportunity_scores]
            ax2.scatter(dip_percentages, opportunity_scores, c=colors, alpha=0.7, s=100)
            ax2.set_title('Dip % vs Opportunity Score')
            ax2.set_xlabel('Dip Percentage (%)')
            ax2.set_ylabel('Opportunity Score')
            ax2.grid(True, alpha=0.3)
            
            # Add stock labels
            for i, analysis in enumerate(analyses):
                ax2.annotate(analysis.symbol, 
                           (analysis.dip_percentage, analysis.opportunity_score),
                           xytext=(5, 5), textcoords='offset points', fontsize=8)
            
            # 3. Recommendation Distribution
            recommendations = [a.recommendation for a in analyses]
            rec_counts = pd.Series(recommendations).value_counts()
            colors_pie = ['darkgreen', 'green', 'yellow', 'orange', 'red']
            ax3.pie(rec_counts.values, labels=rec_counts.index, autopct='%1.1f%%', 
                   colors=colors_pie[:len(rec_counts)])
            ax3.set_title('Recommendation Distribution')
            
            # 4. Trend Analysis
            trends = [a.trend for a in analyses]
            trend_counts = pd.Series(trends).value_counts()
            trend_colors = {'upward': 'green', 'downward': 'red', 'sideways': 'gray'}
            colors_bar = [trend_colors.get(trend, 'blue') for trend in trend_counts.index]
            ax4.bar(trend_counts.index, trend_counts.values, color=colors_bar, alpha=0.7)
            ax4.set_title('Trend Distribution')
            ax4.set_ylabel('Number of Stocks')
            ax4.grid(True, alpha=0.3)
            
            plt.suptitle('Portfolio Analysis Dashboard', fontsize=16, fontweight='bold')
            plt.tight_layout()
            
            if save:
                filename = f"portfolio_dashboard_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                filepath = os.path.join(self.output_dir, filename)
                plt.savefig(filepath, dpi=300, bbox_inches='tight')
                plt.close()
                logger.info(f"Portfolio dashboard saved to {filepath}")
                return filepath
            else:
                plt.show()
                return None
                
        except Exception as e:
            logger.error(f"Error creating portfolio summary: {str(e)}")
            return None
    
    def plot_comparison_chart(self, analyses: List[DipAnalysis], save: bool = True) -> Optional[str]:
        """
        Create a comparison chart of multiple stocks.
        
        Args:
            analyses: List of stock analyses
            save: Whether to save the chart to file
        
        Returns:
            Filename if saved, None otherwise
        """
        try:
            if not analyses:
                logger.warning("No analysis data for comparison chart")
                return None
            
            # Sort by opportunity score
            sorted_analyses = sorted(analyses, key=lambda x: x.opportunity_score, reverse=True)
            
            symbols = [a.symbol for a in sorted_analyses]
            opportunity_scores = [a.opportunity_score for a in sorted_analyses]
            dip_percentages = [a.dip_percentage for a in sorted_analyses]
            
            fig, ax1 = plt.subplots(figsize=(12, 8))
            
            # Opportunity scores (bars)
            x = np.arange(len(symbols))
            bars1 = ax1.bar(x - 0.2, opportunity_scores, 0.4, label='Opportunity Score', 
                           color='steelblue', alpha=0.7)
            
            # Dip percentages (bars)
            ax2 = ax1.twinx()
            bars2 = ax2.bar(x + 0.2, dip_percentages, 0.4, label='Dip Percentage', 
                           color='orangered', alpha=0.7)
            
            # Formatting
            ax1.set_xlabel('Stocks')
            ax1.set_ylabel('Opportunity Score', color='steelblue')
            ax2.set_ylabel('Dip Percentage (%)', color='orangered')
            ax1.set_title('Stock Comparison: Opportunity Score vs Dip Percentage')
            
            ax1.set_xticks(x)
            ax1.set_xticklabels(symbols, rotation=45, ha='right')
            
            # Color code the bars based on recommendation
            for i, (bar1, bar2, analysis) in enumerate(zip(bars1, bars2, sorted_analyses)):
                if 'buy' in analysis.recommendation:
                    bar1.set_color('darkgreen')
                elif analysis.recommendation == 'hold':
                    bar1.set_color('orange')
                else:
                    bar1.set_color('red')
            
            # Add legends
            ax1.legend(loc='upper left')
            ax2.legend(loc='upper right')
            
            ax1.grid(True, alpha=0.3)
            plt.tight_layout()
            
            if save:
                filename = f"stock_comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                filepath = os.path.join(self.output_dir, filename)
                plt.savefig(filepath, dpi=300, bbox_inches='tight')
                plt.close()
                logger.info(f"Comparison chart saved to {filepath}")
                return filepath
            else:
                plt.show()
                return None
                
        except Exception as e:
            logger.error(f"Error creating comparison chart: {str(e)}")
            return None
    
    def create_all_charts(self, analyses: List[DipAnalysis], stock_data: Dict = None) -> List[str]:
        """
        Create all available charts for the portfolio.
        
        Args:
            analyses: List of stock analyses
            stock_data: Dictionary of stock data (symbol -> DataFrame)
        
        Returns:
            List of created file paths
        """
        created_files = []
        
        try:
            # Portfolio summary dashboard
            dashboard_file = self.plot_portfolio_summary(analyses, save=True)
            if dashboard_file:
                created_files.append(dashboard_file)
            
            # Opportunity heatmap
            heatmap_file = self.plot_opportunity_heatmap(analyses, save=True)
            if heatmap_file:
                created_files.append(heatmap_file)
            
            # Comparison chart
            comparison_file = self.plot_comparison_chart(analyses, save=True)
            if comparison_file:
                created_files.append(comparison_file)
            
            # Individual price charts (if stock data is provided)
            if stock_data:
                for symbol, data in stock_data.items():
                    if data is not None:
                        price_chart_file = self.plot_price_chart(symbol, data, save=True)
                        if price_chart_file:
                            created_files.append(price_chart_file)
            
            logger.info(f"Created {len(created_files)} chart files")
            return created_files
            
        except Exception as e:
            logger.error(f"Error creating charts: {str(e)}")
            return created_files
