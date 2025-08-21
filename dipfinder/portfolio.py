"""
Portfolio management system for tracking user's stock watchlist.
"""

import json
import os
from typing import List, Dict, Optional, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class WatchlistStock:
    """Represents a stock in the user's watchlist."""
    symbol: str
    name: str
    added_date: str
    target_price: Optional[float] = None
    notes: str = ""
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'WatchlistStock':
        """Create from dictionary."""
        return cls(**data)


@dataclass
class PortfolioSettings:
    """User portfolio settings and preferences."""
    max_stocks: int = 10
    default_analysis_period: str = "1y"
    min_dip_threshold: float = 5.0
    notification_threshold: float = 10.0
    auto_refresh_minutes: int = 30
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'PortfolioSettings':
        """Create from dictionary."""
        return cls(**data)


class Portfolio:
    """Manages user's stock portfolio and watchlist."""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self.portfolio_file = os.path.join(data_dir, "portfolio.json")
        self.settings_file = os.path.join(data_dir, "settings.json")
        
        # Create data directory if it doesn't exist
        os.makedirs(data_dir, exist_ok=True)
        
        self.watchlist: List[WatchlistStock] = []
        self.settings = PortfolioSettings()
        
        self.load_portfolio()
        self.load_settings()
    
    def load_portfolio(self) -> None:
        """Load portfolio from file."""
        try:
            if os.path.exists(self.portfolio_file):
                with open(self.portfolio_file, 'r') as f:
                    data = json.load(f)
                    self.watchlist = [WatchlistStock.from_dict(stock) for stock in data.get('watchlist', [])]
                logger.info(f"Loaded portfolio with {len(self.watchlist)} stocks")
            else:
                logger.info("No existing portfolio found, starting fresh")
        except Exception as e:
            logger.error(f"Error loading portfolio: {str(e)}")
            self.watchlist = []
    
    def save_portfolio(self) -> None:
        """Save portfolio to file."""
        try:
            data = {
                'watchlist': [stock.to_dict() for stock in self.watchlist],
                'last_updated': datetime.now().isoformat()
            }
            with open(self.portfolio_file, 'w') as f:
                json.dump(data, f, indent=2)
            logger.info("Portfolio saved successfully")
        except Exception as e:
            logger.error(f"Error saving portfolio: {str(e)}")
    
    def load_settings(self) -> None:
        """Load settings from file."""
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r') as f:
                    data = json.load(f)
                    self.settings = PortfolioSettings.from_dict(data)
                logger.info("Settings loaded successfully")
            else:
                logger.info("No existing settings found, using defaults")
        except Exception as e:
            logger.error(f"Error loading settings: {str(e)}")
            self.settings = PortfolioSettings()
    
    def save_settings(self) -> None:
        """Save settings to file."""
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings.to_dict(), f, indent=2)
            logger.info("Settings saved successfully")
        except Exception as e:
            logger.error(f"Error saving settings: {str(e)}")
    
    def add_stock(self, symbol: str, name: str, target_price: Optional[float] = None, notes: str = "") -> bool:
        """
        Add a stock to the watchlist.
        
        Args:
            symbol: Stock ticker symbol
            name: Company name
            target_price: Optional target price for alerts
            notes: Optional notes about the stock
        
        Returns:
            True if added successfully, False otherwise
        """
        try:
            symbol = symbol.upper().strip()
            
            # Check if already in watchlist
            if self.is_in_watchlist(symbol):
                logger.warning(f"{symbol} is already in watchlist")
                return False
            
            # Check if watchlist is full
            if len(self.watchlist) >= self.settings.max_stocks:
                logger.warning(f"Watchlist is full (max {self.settings.max_stocks} stocks)")
                return False
            
            # Add the stock
            stock = WatchlistStock(
                symbol=symbol,
                name=name,
                added_date=datetime.now().isoformat(),
                target_price=target_price,
                notes=notes
            )
            
            self.watchlist.append(stock)
            self.save_portfolio()
            logger.info(f"Added {symbol} to watchlist")
            return True
            
        except Exception as e:
            logger.error(f"Error adding stock {symbol}: {str(e)}")
            return False
    
    def remove_stock(self, symbol: str) -> bool:
        """
        Remove a stock from the watchlist.
        
        Args:
            symbol: Stock ticker symbol to remove
        
        Returns:
            True if removed successfully, False otherwise
        """
        try:
            symbol = symbol.upper().strip()
            original_length = len(self.watchlist)
            self.watchlist = [stock for stock in self.watchlist if stock.symbol != symbol]
            
            if len(self.watchlist) < original_length:
                self.save_portfolio()
                logger.info(f"Removed {symbol} from watchlist")
                return True
            else:
                logger.warning(f"{symbol} not found in watchlist")
                return False
                
        except Exception as e:
            logger.error(f"Error removing stock {symbol}: {str(e)}")
            return False
    
    def update_stock(self, symbol: str, **kwargs) -> bool:
        """
        Update stock information in the watchlist.
        
        Args:
            symbol: Stock ticker symbol
            **kwargs: Fields to update (name, target_price, notes)
        
        Returns:
            True if updated successfully, False otherwise
        """
        try:
            symbol = symbol.upper().strip()
            
            for stock in self.watchlist:
                if stock.symbol == symbol:
                    for key, value in kwargs.items():
                        if hasattr(stock, key):
                            setattr(stock, key, value)
                    
                    self.save_portfolio()
                    logger.info(f"Updated {symbol} in watchlist")
                    return True
            
            logger.warning(f"{symbol} not found in watchlist")
            return False
            
        except Exception as e:
            logger.error(f"Error updating stock {symbol}: {str(e)}")
            return False
    
    def is_in_watchlist(self, symbol: str) -> bool:
        """Check if a stock is in the watchlist."""
        symbol = symbol.upper().strip()
        return any(stock.symbol == symbol for stock in self.watchlist)
    
    def get_watchlist_symbols(self) -> List[str]:
        """Get list of all symbols in the watchlist."""
        return [stock.symbol for stock in self.watchlist]
    
    def get_stock_info(self, symbol: str) -> Optional[WatchlistStock]:
        """Get information about a specific stock in the watchlist."""
        symbol = symbol.upper().strip()
        for stock in self.watchlist:
            if stock.symbol == symbol:
                return stock
        return None
    
    def get_watchlist_summary(self) -> Dict:
        """Get summary information about the watchlist."""
        return {
            'total_stocks': len(self.watchlist),
            'max_stocks': self.settings.max_stocks,
            'available_slots': self.settings.max_stocks - len(self.watchlist),
            'symbols': self.get_watchlist_symbols(),
            'last_updated': self._get_last_updated()
        }
    
    def _get_last_updated(self) -> Optional[str]:
        """Get the last updated timestamp from portfolio file."""
        try:
            if os.path.exists(self.portfolio_file):
                with open(self.portfolio_file, 'r') as f:
                    data = json.load(f)
                    return data.get('last_updated')
        except:
            pass
        return None
    
    def clear_watchlist(self) -> None:
        """Clear all stocks from the watchlist."""
        self.watchlist = []
        self.save_portfolio()
        logger.info("Cleared watchlist")
    
    def export_watchlist(self, filename: str) -> bool:
        """Export watchlist to a file."""
        try:
            export_data = {
                'exported_date': datetime.now().isoformat(),
                'settings': self.settings.to_dict(),
                'watchlist': [stock.to_dict() for stock in self.watchlist]
            }
            
            with open(filename, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            logger.info(f"Exported watchlist to {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting watchlist: {str(e)}")
            return False
    
    def import_watchlist(self, filename: str, merge: bool = True) -> bool:
        """
        Import watchlist from a file.
        
        Args:
            filename: File to import from
            merge: If True, merge with existing watchlist; if False, replace
        
        Returns:
            True if imported successfully, False otherwise
        """
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            
            imported_stocks = [WatchlistStock.from_dict(stock) for stock in data.get('watchlist', [])]
            
            if not merge:
                self.watchlist = imported_stocks
            else:
                # Merge, avoiding duplicates
                existing_symbols = set(self.get_watchlist_symbols())
                for stock in imported_stocks:
                    if stock.symbol not in existing_symbols and len(self.watchlist) < self.settings.max_stocks:
                        self.watchlist.append(stock)
            
            self.save_portfolio()
            logger.info(f"Imported watchlist from {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Error importing watchlist: {str(e)}")
            return False
    
    def update_settings(self, **kwargs) -> None:
        """Update portfolio settings."""
        for key, value in kwargs.items():
            if hasattr(self.settings, key):
                setattr(self.settings, key, value)
        
        self.save_settings()
        logger.info("Settings updated")
