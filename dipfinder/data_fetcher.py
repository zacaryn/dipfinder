"""
Data fetching module for real-time stock data using Yahoo Finance.
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StockDataFetcher:
    """Handles fetching and processing stock data from Yahoo Finance."""
    
    def __init__(self):
        self.cache = {}
        self.cache_timeout = 300  # 5 minutes cache
    
    def get_stock_data(self, symbol: str, period: str = "1y") -> Optional[pd.DataFrame]:
        """
        Fetch stock data for a given symbol and period.
        
        Args:
            symbol: Stock ticker symbol
            period: Time period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
        
        Returns:
            DataFrame with stock data or None if failed
        """
        try:
            cache_key = f"{symbol}_{period}"
            current_time = datetime.now()
            
            # Check cache
            if cache_key in self.cache:
                data, timestamp = self.cache[cache_key]
                if (current_time - timestamp).seconds < self.cache_timeout:
                    logger.info(f"Using cached data for {symbol}")
                    return data
            
            logger.info(f"Fetching data for {symbol} ({period})")
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period)
            
            if data.empty:
                logger.warning(f"No data found for symbol: {symbol}")
                return None
            
            # Cache the data
            self.cache[cache_key] = (data, current_time)
            return data
            
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {str(e)}")
            return None
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get the current price of a stock."""
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period="1d")
            if not data.empty:
                return float(data['Close'].iloc[-1])
            return None
        except Exception as e:
            logger.error(f"Error getting current price for {symbol}: {str(e)}")
            return None
    
    def get_stock_info(self, symbol: str) -> Optional[Dict]:
        """Get basic stock information."""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return {
                'name': info.get('longName', symbol),
                'sector': info.get('sector', 'Unknown'),
                'market_cap': info.get('marketCap', 0),
                'pe_ratio': info.get('trailingPE'),
                'dividend_yield': info.get('dividendYield'),
            }
        except Exception as e:
            logger.error(f"Error getting info for {symbol}: {str(e)}")
            return None
    
    def validate_symbol(self, symbol: str) -> bool:
        """Validate if a stock symbol exists."""
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period="5d")
            return not data.empty
        except:
            return False
    
    def get_multiple_stocks_data(self, symbols: List[str], period: str = "1y") -> Dict[str, pd.DataFrame]:
        """
        Fetch data for multiple stocks efficiently.
        
        Args:
            symbols: List of stock ticker symbols
            period: Time period for data
        
        Returns:
            Dictionary mapping symbols to their data
        """
        results = {}
        
        for symbol in symbols:
            data = self.get_stock_data(symbol, period)
            if data is not None:
                results[symbol] = data
            else:
                logger.warning(f"Failed to fetch data for {symbol}")
        
        return results


class BlueChipStocks:
    """Predefined lists of blue chip stocks and ETFs for suggestions."""
    
    BLUE_CHIP_STOCKS = [
        'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'BRK-B',
        'JNJ', 'V', 'WMT', 'JPM', 'UNH', 'PG', 'MA', 'HD', 'DIS', 'PYPL',
        'BAC', 'ADBE', 'CRM', 'NFLX', 'XOM', 'CVX', 'PFE', 'TMO', 'ABBV',
        'COST', 'AVGO', 'NKE', 'DHR', 'LLY', 'ACN', 'NEE', 'TXN', 'BMY'
    ]
    
    POPULAR_ETFS = [
        'SPY', 'QQQ', 'VTI', 'VEA', 'VWO', 'AGG', 'BND', 'VYM', 'SCHD',
        'VIG', 'VXUS', 'VTEB', 'IVV', 'VOO', 'VT', 'IEMG', 'VNQ', 'VGIT',
        'VB', 'VO', 'VV', 'IJH', 'IJR', 'IEFA', 'EFA', 'EEM', 'GLD', 'TLT'
    ]
    
    @classmethod
    def get_all_suggestions(cls) -> List[str]:
        """Get combined list of blue chip stocks and ETFs."""
        return cls.BLUE_CHIP_STOCKS + cls.POPULAR_ETFS
    
    @classmethod
    def get_blue_chips_only(cls) -> List[str]:
        """Get only blue chip stocks."""
        return cls.BLUE_CHIP_STOCKS.copy()
    
    @classmethod
    def get_etfs_only(cls) -> List[str]:
        """Get only ETFs."""
        return cls.POPULAR_ETFS.copy()
