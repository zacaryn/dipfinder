"""Modern GUI application for DipFinder using CustomTkinter."""

import customtkinter as ctk
from tkinter import messagebox, filedialog
import threading
import queue
import os
import math
from datetime import datetime
from typing import List, Dict, Optional
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import pandas as pd
import logging

from .portfolio import Portfolio, WatchlistStock
from .data_fetcher import StockDataFetcher, BlueChipStocks
from .analyzer import StockAnalyzer, DipAnalysis
from .reporter import StockReporter

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configure CustomTkinter
ctk.set_appearance_mode("light")  # Force light mode globally
ctk.set_default_color_theme("blue")


class ModernStockCard(ctk.CTkFrame):
    """Modern stock card widget using CustomTkinter."""
    
    def __init__(self, parent, stock: WatchlistStock, analysis: Optional[DipAnalysis] = None, 
                 on_remove=None, on_details=None, **kwargs):
        kwargs.setdefault('fg_color', 'white')
        super().__init__(parent, **kwargs)
        
        self.stock = stock
        self.analysis = analysis
        self.on_remove = on_remove
        self.on_details = on_details
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the stock card UI."""
        # Configure grid with better column weights
        self.grid_columnconfigure(1, weight=1)
        
        # Header frame for symbol and name
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=15, pady=(15, 10))
        header_frame.grid_columnconfigure(1, weight=1)
        
        # Stock symbol
        symbol_label = ctk.CTkLabel(header_frame, text=self.stock.symbol, 
                                   font=ctk.CTkFont(size=20, weight="bold"))
        symbol_label.grid(row=0, column=0, sticky="w")
        
        # Stock name (truncated if too long)
        display_name = self.stock.name[:40] + "..." if len(self.stock.name) > 40 else self.stock.name
        name_label = ctk.CTkLabel(header_frame, text=display_name,
                                 font=ctk.CTkFont(size=12),
                                 text_color=("gray60", "gray40"))
        name_label.grid(row=0, column=1, sticky="w", padx=(15, 0))
        
        if self.analysis:
            # Metrics frame with better spacing
            metrics_frame = ctk.CTkFrame(self)
            metrics_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=15, pady=(0, 10))
            metrics_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
            
            # Price
            price_label = ctk.CTkLabel(metrics_frame, text="Price",
                                      font=ctk.CTkFont(size=10))
            price_label.grid(row=0, column=0, padx=5, pady=2)
            
            price_value = ctk.CTkLabel(metrics_frame, text=f"${self.analysis.current_price:.2f}",
                                      font=ctk.CTkFont(size=12, weight="bold"))
            price_value.grid(row=1, column=0, padx=5, pady=2)
            
            # Dip
            dip_label = ctk.CTkLabel(metrics_frame, text="Dip",
                                    font=ctk.CTkFont(size=10))
            dip_label.grid(row=0, column=1, padx=5, pady=2)
            
            dip_color = self.get_dip_color(self.analysis.dip_percentage)
            dip_value = ctk.CTkLabel(metrics_frame, text=f"{self.analysis.dip_percentage:.1f}%",
                                    font=ctk.CTkFont(size=12, weight="bold"),
                                    text_color=dip_color)
            dip_value.grid(row=1, column=1, padx=5, pady=2)
            
            # Opportunity
            opp_label = ctk.CTkLabel(metrics_frame, text="Opportunity",
                                    font=ctk.CTkFont(size=10))
            opp_label.grid(row=0, column=2, padx=5, pady=2)
            
            opp_color = self.get_opportunity_color(self.analysis.opportunity_score)
            opp_value = ctk.CTkLabel(metrics_frame, text=f"{self.analysis.opportunity_score:.0f}",
                                    font=ctk.CTkFont(size=12, weight="bold"),
                                    text_color=opp_color)
            opp_value.grid(row=1, column=2, padx=5, pady=2)
            
            # Recommendation badge
            rec_color = self.get_recommendation_color(self.analysis.recommendation)
            rec_text = self.analysis.recommendation.replace('_', ' ').title()
            rec_badge = ctk.CTkLabel(metrics_frame, text=rec_text,
                                    font=ctk.CTkFont(size=10, weight="bold"),
                                    text_color="white",
                                    fg_color=rec_color,
                                    corner_radius=6)
            rec_badge.grid(row=0, column=3, rowspan=2, padx=5, pady=2, sticky="ew")
        
        # Buttons frame
        buttons_frame = ctk.CTkFrame(self, fg_color="transparent")
        buttons_frame.grid(row=2, column=0, columnspan=2, sticky="ew", padx=15, pady=(0, 15))
        buttons_frame.grid_columnconfigure(1, weight=1)
        
        if self.on_details and self.analysis:
            details_btn = ctk.CTkButton(buttons_frame, text="Details", width=80, height=28,
                                       command=lambda: self.on_details(self.stock.symbol, self.analysis))
            details_btn.grid(row=0, column=0, padx=(0, 5))
        
        if self.on_remove:
            remove_btn = ctk.CTkButton(buttons_frame, text="Remove", width=80, height=28,
                                      fg_color="transparent", 
                                      border_width=1,
                                      text_color=("gray10", "gray90"),
                                      command=lambda: self.on_remove(self.stock.symbol))
            remove_btn.grid(row=0, column=2)
    
    def get_dip_color(self, dip_percentage):
        """Get color for dip percentage."""
        if dip_percentage > 15:
            return "#ff6b6b"  # Red
        elif dip_percentage > 5:
            return "#ffd93d"  # Yellow
        else:
            return "#00d4aa"  # Green
    
    def get_opportunity_color(self, opportunity_score):
        """Get color for opportunity score."""
        if opportunity_score > 70:
            return "#00d4aa"  # Green
        elif opportunity_score > 50:
            return "#4dabf7"  # Blue
        else:
            return "#ff6b6b"  # Red
    
    def get_recommendation_color(self, recommendation):
        """Get color for recommendation."""
        colors = {
            'strong_buy': "#00d4aa",
            'buy': "#4dabf7",
            'hold': "#ffd93d",
            'sell': "#ff8c42",
            'strong_sell': "#ff6b6b"
        }
        return colors.get(recommendation, "#6c757d")


class ModernMetricCard(ctk.CTkFrame):
    """Modern metric display card."""
    
    def __init__(self, parent, title, value, color="#4dabf7", **kwargs):
        kwargs.setdefault('fg_color', 'white')
        super().__init__(parent, **kwargs)
        
        self.title = title
        self.value_var = ctk.StringVar(value=str(value))
        self.color = color
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the metric card UI."""
        # Title
        title_label = ctk.CTkLabel(self, text=self.title,
                                  font=ctk.CTkFont(size=10),
                                  text_color=("gray60", "gray40"))
        title_label.pack(pady=(5, 2))
        
        # Value
        self.value_label = ctk.CTkLabel(self, textvariable=self.value_var,
                                       font=ctk.CTkFont(size=16, weight="bold"),
                                       text_color=self.color)
        self.value_label.pack()
        
        # Spacer
        ctk.CTkLabel(self, text="", height=5).pack()
    
    def update_value(self, value):
        """Update the metric value."""
        self.value_var.set(str(value))


class ModernSearchWidget(ctk.CTkFrame):
    """Modern stock search widget."""
    
    def __init__(self, parent, on_select_callback=None, **kwargs):
        kwargs.setdefault('fg_color', 'white')
        super().__init__(parent, **kwargs)
        
        self.on_select_callback = on_select_callback
        self.suggestions_visible = False
        
        # Popular stocks data
        self.popular_stocks = {
            'AAPL': 'Apple Inc.', 'MSFT': 'Microsoft Corporation', 'GOOGL': 'Alphabet Inc.',
            'AMZN': 'Amazon.com Inc.', 'TSLA': 'Tesla Inc.', 'META': 'Meta Platforms Inc.',
            'NVDA': 'NVIDIA Corporation', 'JPM': 'JPMorgan Chase & Co.', 'V': 'Visa Inc.',
            'JNJ': 'Johnson & Johnson', 'WMT': 'Walmart Inc.', 'PG': 'Procter & Gamble Co.',
            'UNH': 'UnitedHealth Group Inc.', 'HD': 'Home Depot Inc.', 'MA': 'Mastercard Inc.',
            'BAC': 'Bank of America Corp.', 'DIS': 'Walt Disney Co.', 'ADBE': 'Adobe Inc.',
            'CRM': 'Salesforce Inc.', 'NFLX': 'Netflix Inc.', 'XOM': 'Exxon Mobil Corp.',
            'CVX': 'Chevron Corp.', 'PFE': 'Pfizer Inc.', 'ABBV': 'AbbVie Inc.',
            'SPY': 'SPDR S&P 500 ETF', 'QQQ': 'Invesco QQQ Trust', 'VTI': 'Vanguard Total Stock Market ETF'
        }
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the search widget UI."""
        # Search frame
        self.search_frame = ctk.CTkFrame(self, fg_color="white")
        self.search_frame.pack(fill="x", padx=10, pady=10)
        self.search_frame.grid_columnconfigure(0, weight=1)
        
        # Entry
        self.search_entry = ctk.CTkEntry(self.search_frame, placeholder_text="Enter stock symbol (e.g., AAPL)")
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(10, 5), pady=10)
        self.search_entry.bind("<KeyRelease>", self.on_search_change)
        self.search_entry.bind("<Return>", self.on_enter_pressed)
        
        # Search button
        search_btn = ctk.CTkButton(self.search_frame, text="Search", width=80,
                                  command=self.on_search_clicked)
        search_btn.grid(row=0, column=1, padx=(5, 10), pady=10)
        
        # Suggestions frame (hidden by default)
        self.suggestions_frame = ctk.CTkScrollableFrame(self, height=150, fg_color="white")
        self.suggestion_buttons = []
        
        # Popular stocks grid
        popular_frame = ctk.CTkFrame(self, fg_color="white")
        popular_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        popular_label = ctk.CTkLabel(popular_frame, text="Popular Stocks & ETFs",
                                    font=ctk.CTkFont(size=14, weight="bold"))
        popular_label.pack(pady=(10, 5))
        
        # Grid of popular stock buttons
        grid_frame = ctk.CTkFrame(popular_frame, fg_color="white")
        grid_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Configure grid
        for i in range(6):
            grid_frame.grid_columnconfigure(i, weight=1)
        
        row, col = 0, 0
        for symbol, name in list(self.popular_stocks.items())[:24]:  # Show first 24
            btn = ctk.CTkButton(grid_frame, text=symbol, width=60, height=32,
                               font=ctk.CTkFont(size=10),
                               command=lambda s=symbol: self.select_stock(s))
            btn.grid(row=row, column=col, padx=2, pady=2, sticky="ew")
            
            col += 1
            if col >= 6:
                col = 0
                row += 1
    
    def on_search_change(self, event):
        """Handle search text changes."""
        search_text = self.search_entry.get().upper()
        
        if len(search_text) < 1:
            self.hide_suggestions()
            return
        
        # Find matches
        matches = []
        for symbol, name in self.popular_stocks.items():
            if symbol.startswith(search_text) or search_text in name.upper():
                matches.append((symbol, name))
        
        if matches:
            self.show_suggestions(matches[:8])  # Show top 8 matches
        else:
            self.hide_suggestions()
    
    def show_suggestions(self, matches):
        """Show suggestion buttons."""
        if not self.suggestions_visible:
            self.suggestions_frame.pack(fill="x", padx=10, pady=(0, 10), after=self.search_frame)
            self.suggestions_visible = True
        
        # Clear existing buttons
        for btn in self.suggestion_buttons:
            btn.destroy()
        self.suggestion_buttons.clear()
        
        # Create new suggestion buttons
        for symbol, name in matches:
            btn = ctk.CTkButton(self.suggestions_frame, text=f"{symbol} - {name}",
                               anchor="w", height=32,
                               command=lambda s=symbol: self.select_stock(s))
            btn.pack(fill="x", pady=1)
            self.suggestion_buttons.append(btn)
    
    def hide_suggestions(self):
        """Hide suggestions."""
        if self.suggestions_visible:
            self.suggestions_frame.pack_forget()
            self.suggestions_visible = False
    
    def on_enter_pressed(self, event):
        """Handle Enter key."""
        symbol = self.search_entry.get().upper().strip()
        if symbol:
            self.select_stock(symbol)
    
    def on_search_clicked(self):
        """Handle search button click."""
        symbol = self.search_entry.get().upper().strip()
        if symbol:
            self.select_stock(symbol)
    
    def select_stock(self, symbol):
        """Select a stock symbol."""
        self.search_entry.delete(0, "end")
        self.search_entry.insert(0, symbol)
        self.hide_suggestions()
        
        if self.on_select_callback:
            self.on_select_callback(symbol)
    
    def get_selected_symbol(self):
        """Get the selected symbol."""
        return self.search_entry.get().upper().strip()


class ModernDipFinderGUI:
    """Modern DipFinder GUI using CustomTkinter."""
    
    def __init__(self):
        # Initialize CustomTkinter app
        self.app = ctk.CTk()
        self.app.title("DipFinder - Stock Analysis")
        self.app.geometry("1600x1000")
        self.app.minsize(1200, 800)
        
        # Set clean professional styling
        ctk.set_appearance_mode("light")  # Force light mode
        ctk.set_default_color_theme("blue")
        
        # Initialize components
        self.portfolio = Portfolio()
        self.data_fetcher = StockDataFetcher()
        self.analyzer = StockAnalyzer()
        self.reporter = StockReporter()
        
        # Data
        self.current_analyses = {}
        
        # Task queue for threading
        self.task_queue = queue.Queue()
        
        # Set up UI
        self.setup_ui()
        
        # Start with portfolio refresh and show DipFinder chart by default
        self.app.after(1000, self.refresh_portfolio)
        self.app.after(2000, self.show_initial_chart)
        
        # Process task queue
        self.process_queue()
    
    def setup_ui(self):
        """Set up the modern user interface."""
        # Configure grid - adjust column weights for better sizing
        self.app.grid_columnconfigure(0, weight=2, minsize=500)  # Larger sidebar
        self.app.grid_columnconfigure(1, weight=3, minsize=700)  # Main content
        self.app.grid_rowconfigure(0, weight=1)
        
        # Left sidebar (bigger)
        self.setup_sidebar()
        
        # Main content area
        self.setup_main_content()
        
        # Status bar
        self.setup_status_bar()
    
    def setup_sidebar(self):
        """Set up the left sidebar."""
        sidebar = ctk.CTkFrame(self.app, width=500, corner_radius=0, fg_color="white")
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 1), pady=0)
        sidebar.grid_rowconfigure(3, weight=1)
        
        # Clean header
        header_label = ctk.CTkLabel(sidebar, text="DipFinder",
                                   font=ctk.CTkFont(size=20, weight="bold"),
                                   text_color="black")
        header_label.grid(row=0, column=0, padx=20, pady=(20, 5), sticky="w")
        
        subtitle_label = ctk.CTkLabel(sidebar, text="Stock Analysis",
                                     font=ctk.CTkFont(size=11),
                                     text_color="gray")
        subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 15), sticky="w")
        
        # Portfolio stats (more compact)
        self.setup_portfolio_stats(sidebar)
        
        # Portfolio list (bigger)
        self.setup_portfolio_list(sidebar)
        
        # Control buttons
        self.setup_control_buttons(sidebar)
    
    def setup_portfolio_stats(self, parent):
        """Set up portfolio statistics cards."""
        stats_frame = ctk.CTkFrame(parent, fg_color="transparent")
        stats_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 15))
        stats_frame.grid_columnconfigure((0, 1), weight=1)
        
        # Clean metric cards
        self.total_stocks_card = ModernMetricCard(stats_frame, "Stocks", "0", color="black")
        self.total_stocks_card.grid(row=0, column=0, sticky="ew", padx=(0, 5), pady=3)
        
        self.opportunities_card = ModernMetricCard(stats_frame, "Opportunities", "0", color="#4a90e2")
        self.opportunities_card.grid(row=0, column=1, sticky="ew", padx=(5, 0), pady=3)
        
        self.avg_dip_card = ModernMetricCard(stats_frame, "Avg Return", "0%", color="black")
        self.avg_dip_card.grid(row=1, column=0, sticky="ew", padx=(0, 5), pady=3)
        
        self.buy_signals_card = ModernMetricCard(stats_frame, "Positive", "0", color="#00aa44")
        self.buy_signals_card.grid(row=1, column=1, sticky="ew", padx=(5, 0), pady=3)
    
    def setup_portfolio_list(self, parent):
        """Set up the portfolio watchlist as a clean table."""
        # Remove the container frame and make watchlist take full space
        list_frame = ctk.CTkFrame(parent, fg_color="white")
        list_frame.grid(row=3, column=0, sticky="nsew", padx=10, pady=(0, 10))
        list_frame.grid_rowconfigure(1, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        
        # Simple header
        header_frame = ctk.CTkFrame(list_frame, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=15, pady=10)
        header_frame.grid_columnconfigure(0, weight=1)
        
        portfolio_label = ctk.CTkLabel(header_frame, text="Watchlist",
                                      font=ctk.CTkFont(size=14, weight="bold"),
                                      text_color="black")
        portfolio_label.grid(row=0, column=0, sticky="w")
        
        add_btn = ctk.CTkButton(header_frame, text="Add", width=50, height=24,
                               command=self.add_stock_dialog,
                               fg_color="#4a90e2", hover_color="#357abd")
        add_btn.grid(row=0, column=1)
        
        # Create table-style watchlist
        self.portfolio_table = ctk.CTkScrollableFrame(list_frame, fg_color="white")
        self.portfolio_table.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
    
    def setup_control_buttons(self, parent):
        """Set up control buttons."""
        controls_frame = ctk.CTkFrame(parent, fg_color="transparent")
        controls_frame.grid(row=4, column=0, sticky="ew", padx=20, pady=(0, 20))
        controls_frame.grid_columnconfigure((0, 1), weight=1)
        
        refresh_btn = ctk.CTkButton(controls_frame, text="Refresh",
                                   command=self.refresh_portfolio,
                                   fg_color="#4a90e2", hover_color="#357abd")
        refresh_btn.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        
        settings_btn = ctk.CTkButton(controls_frame, text="Settings",
                                    fg_color="transparent",
                                    border_width=1, border_color="gray",
                                    text_color="gray",
                                    command=self.show_settings)
        settings_btn.grid(row=0, column=1, sticky="ew", padx=(5, 0))
    
    def setup_main_content(self):
        """Set up the main content area."""
        # Clean tabview with light styling
        self.tabview = ctk.CTkTabview(self.app, 
                                     fg_color="white", 
                                     segmented_button_fg_color="#f8f9fa",
                                     segmented_button_selected_color="#4a90e2",
                                     segmented_button_selected_hover_color="#357abd",
                                     text_color="black")
        self.tabview.grid(row=0, column=1, sticky="nsew", padx=(0, 0), pady=0)
        
        # Add clean tabs without emojis
        self.tabview.add("Summary")
        self.tabview.add("Opportunities")
        self.tabview.add("Blue Chips")
        self.tabview.add("Charts")
        
        # Set up tabs
        self.setup_summary_tab()
        self.setup_opportunities_tab()
        self.setup_blue_chips_tab()
        self.setup_charts_tab()
    
    def setup_summary_tab(self):
        """Set up the visually interesting summary tab."""
        tab = self.tabview.tab("Summary")
        tab.configure(fg_color="white")
        
        # Main scroll frame
        scroll_frame = ctk.CTkScrollableFrame(tab, fg_color="white")
        scroll_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Header section
        header_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_label = ctk.CTkLabel(header_frame, 
                                  text="Portfolio Summary", 
                                  font=ctk.CTkFont(size=24, weight="bold"),
                                  text_color="black")
        title_label.pack(anchor="w")
        
        timestamp_label = ctk.CTkLabel(header_frame,
                                      text=f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                                      font=ctk.CTkFont(size=12),
                                      text_color="gray")
        timestamp_label.pack(anchor="w", pady=(5, 0))
        
        # Key metrics grid
        metrics_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        metrics_frame.pack(fill="x", pady=(0, 20))
        metrics_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        # Metric cards
        self.summary_cards = {}
        self.setup_summary_metric_cards(metrics_frame)
        
        # Performance chart section
        chart_frame = ctk.CTkFrame(scroll_frame, fg_color="#f8f9fa", border_width=1, border_color="#e9ecef")
        chart_frame.pack(fill="both", expand=True, pady=(0, 20))
        
        chart_title = ctk.CTkLabel(chart_frame,
                                  text="Top Performers vs Worst Performers",
                                  font=ctk.CTkFont(size=16, weight="bold"),
                                  text_color="black")
        chart_title.pack(pady=(15, 10))
        
        # Chart container
        self.summary_chart_frame = ctk.CTkFrame(chart_frame, fg_color="white")
        self.summary_chart_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        # Opportunities list section
        opportunities_frame = ctk.CTkFrame(scroll_frame, fg_color="#f8f9fa", border_width=1, border_color="#e9ecef")
        opportunities_frame.pack(fill="x", pady=(0, 20))
        
        opp_title = ctk.CTkLabel(opportunities_frame,
                                text="Current Opportunities",
                                font=ctk.CTkFont(size=16, weight="bold"),
                                text_color="black")
        opp_title.pack(pady=(15, 10))
        
        self.opportunities_list = ctk.CTkFrame(opportunities_frame, fg_color="white")
        self.opportunities_list.pack(fill="x", padx=15, pady=(0, 15))
    
    def setup_summary_metric_cards(self, parent):
        """Set up metric cards for the summary."""
        # Card data structure
        cards_config = [
            {"title": "Total Stocks", "key": "total_stocks", "color": "#4a90e2"},
            {"title": "Avg Return", "key": "avg_return", "color": "#28a745"},
            {"title": "Best Performer", "key": "best_performer", "color": "#17a2b8"},
            {"title": "Worst Performer", "key": "worst_performer", "color": "#dc3545"}
        ]
        
        for i, config in enumerate(cards_config):
            card = ctk.CTkFrame(parent, fg_color="white", border_width=1, border_color="#e9ecef")
            card.grid(row=0, column=i, padx=10, pady=10, sticky="ew")
            
            # Card content
            icon_label = ctk.CTkLabel(card,
                                    text="●",
                                    font=ctk.CTkFont(size=24),
                                    text_color=config["color"])
            icon_label.pack(pady=(15, 5))
            
            value_label = ctk.CTkLabel(card,
                                     text="--",
                                     font=ctk.CTkFont(size=20, weight="bold"),
                                     text_color="black")
            value_label.pack()
            
            title_label = ctk.CTkLabel(card,
                                     text=config["title"],
                                     font=ctk.CTkFont(size=12),
                                     text_color="gray")
            title_label.pack(pady=(5, 15))
            
            # Store references
            self.summary_cards[config["key"]] = {
                "value": value_label,
                "color": config["color"]
            }
    
    def setup_opportunities_tab(self):
        """Set up the opportunities tab."""
        tab = self.tabview.tab("Opportunities")
        tab.configure(fg_color="white")
        
        # Controls frame
        controls_frame = ctk.CTkFrame(tab, fg_color="white")
        controls_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        # Timeframe selector
        timeframe_label = ctk.CTkLabel(controls_frame, text="Timeframe:")
        timeframe_label.pack(side="left", padx=(10, 5))
        
        self.opportunities_timeframe = ctk.StringVar(value="1mo")
        timeframe_menu = ctk.CTkOptionMenu(controls_frame, 
                                          values=["1d", "5d", "1mo", "3mo", "6mo", "1y"],
                                          variable=self.opportunities_timeframe,
                                          command=self.update_opportunities_display)
        timeframe_menu.pack(side="left", padx=5)
        
        # Minimum dip filter
        dip_label = ctk.CTkLabel(controls_frame, text="Min Dip %:")
        dip_label.pack(side="left", padx=(20, 5))
        
        self.min_dip_var = ctk.StringVar(value="5")
        dip_entry = ctk.CTkEntry(controls_frame, textvariable=self.min_dip_var, width=60)
        dip_entry.pack(side="left", padx=5)
        
        refresh_opportunities_btn = ctk.CTkButton(controls_frame, text="Refresh",
                                                 command=self.refresh_opportunities,
                                                 fg_color="#4a90e2", hover_color="#357abd")
        refresh_opportunities_btn.pack(side="left", padx=10)
        
        # Opportunities display frame
        self.opportunities_frame = ctk.CTkScrollableFrame(tab, fg_color="white")
        self.opportunities_frame.pack(fill="both", expand=True, padx=20, pady=(10, 20))
    
    def setup_blue_chips_tab(self):
        """Set up the blue chips tab."""
        tab = self.tabview.tab("Blue Chips")
        tab.configure(fg_color="white")
        
        # Controls
        controls_frame = ctk.CTkFrame(tab, fg_color="white")
        controls_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        category_label = ctk.CTkLabel(controls_frame, text="Category:")
        category_label.pack(side="left", padx=(10, 5))
        
        self.category_var = ctk.StringVar(value="Blue Chip Stocks")
        category_menu = ctk.CTkOptionMenu(controls_frame, 
                                         values=["Blue Chip Stocks", "Popular ETFs", "All"],
                                         variable=self.category_var)
        category_menu.pack(side="left", padx=5)
        
        analyze_btn = ctk.CTkButton(controls_frame, text="Analyze",
                                   command=self.analyze_blue_chips,
                                   fg_color="#4a90e2", hover_color="#357abd")
        analyze_btn.pack(side="left", padx=10)
        
        # Results frame
        self.blue_chips_frame = ctk.CTkScrollableFrame(tab, fg_color="white")
        self.blue_chips_frame.pack(fill="both", expand=True, padx=20, pady=(10, 20))
    
    def setup_charts_tab(self):
        """Set up the charts tab."""
        tab = self.tabview.tab("Charts")
        tab.configure(fg_color="white")
        
        # Chart controls
        controls_frame = ctk.CTkFrame(tab, fg_color="white")
        controls_frame.pack(fill="x", padx=20, pady=(20, 10))
        
        # Chart type selector
        chart_label = ctk.CTkLabel(controls_frame, text="Chart Type:")
        chart_label.pack(side="left", padx=(10, 5))
        
        self.chart_type_var = ctk.StringVar(value="DipFinder Chart")
        chart_menu = ctk.CTkOptionMenu(controls_frame, 
                                      values=["DipFinder Chart", "Portfolio Overview", "Opportunity Scores"],
                                      variable=self.chart_type_var,
                                      command=self.update_chart_display)
        chart_menu.pack(side="left", padx=5)
        
        # Info label
        info_label = ctk.CTkLabel(controls_frame, text="Shows actual returns over timeframe")
        info_label.pack(side="left", padx=(20, 5))
        
        # Timeframe for chart
        timeframe_label = ctk.CTkLabel(controls_frame, text="Period:")
        timeframe_label.pack(side="left", padx=(20, 5))
        
        self.chart_timeframe_var = ctk.StringVar(value="1mo")
        chart_timeframe_menu = ctk.CTkOptionMenu(controls_frame, 
                                               values=["1d", "5d", "1mo", "3mo", "6mo", "1y"],
                                               variable=self.chart_timeframe_var)
        chart_timeframe_menu.pack(side="left", padx=5)
        
        generate_chart_btn = ctk.CTkButton(controls_frame, text="Generate Chart",
                                          command=self.generate_selected_chart,
                                          fg_color="#4a90e2", hover_color="#357abd")
        generate_chart_btn.pack(side="right", padx=10)
        
        # Bind timeframe change to auto-update
        self.chart_timeframe_var.trace('w', self.on_chart_timeframe_change)
        
        # Chart display
        self.chart_frame = ctk.CTkFrame(tab, fg_color="white")
        self.chart_frame.pack(fill="both", expand=True, padx=20, pady=(10, 20))
    
    def setup_status_bar(self):
        """Set up the status bar."""
        self.status_frame = ctk.CTkFrame(self.app, height=30, corner_radius=0, fg_color="white")
        self.status_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 10))
        
        self.status_label = ctk.CTkLabel(self.status_frame, text="Ready",
                                        font=ctk.CTkFont(size=10))
        self.status_label.pack(side="left", padx=10, pady=5)
        
        self.connection_label = ctk.CTkLabel(self.status_frame, text="Connected",
                                            font=ctk.CTkFont(size=10),
                                            text_color="#00aa44")
        self.connection_label.pack(side="right", padx=10, pady=5)
    
    def refresh_portfolio_display(self):
        """Refresh the portfolio display as a clean table."""
        # Clear existing widgets
        for widget in self.portfolio_table.winfo_children():
            widget.destroy()
        
        if not self.portfolio.watchlist:
            empty_label = ctk.CTkLabel(self.portfolio_table, text="No stocks in watchlist",
                                      font=ctk.CTkFont(size=12),
                                      text_color="gray")
            empty_label.pack(pady=30)
            self.update_portfolio_stats({})
            return
        
        # Create table header
        header_frame = ctk.CTkFrame(self.portfolio_table, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 5))
        header_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        ctk.CTkLabel(header_frame, text="Symbol", font=ctk.CTkFont(size=10, weight="bold"), 
                    text_color="gray").grid(row=0, column=0, sticky="w", padx=5)
        ctk.CTkLabel(header_frame, text="Price", font=ctk.CTkFont(size=10, weight="bold"), 
                    text_color="gray").grid(row=0, column=1, sticky="w", padx=5)
        ctk.CTkLabel(header_frame, text="Return", font=ctk.CTkFont(size=10, weight="bold"), 
                    text_color="gray").grid(row=0, column=2, sticky="w", padx=5)
        ctk.CTkLabel(header_frame, text="Action", font=ctk.CTkFont(size=10, weight="bold"), 
                    text_color="gray").grid(row=0, column=3, sticky="w", padx=5)
        
        # Create table rows
        for i, stock in enumerate(self.portfolio.watchlist):
            analysis = self.current_analyses.get(stock.symbol)
            
            # Alternate row colors for readability
            bg_color = "#f8f9fa" if i % 2 == 0 else "white"
            row_frame = ctk.CTkFrame(self.portfolio_table, fg_color=bg_color, height=40)
            row_frame.pack(fill="x", pady=1)
            row_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
            
            # Symbol
            symbol_label = ctk.CTkLabel(row_frame, text=stock.symbol,
                                       font=ctk.CTkFont(size=12, weight="bold"),
                                       text_color="black")
            symbol_label.grid(row=0, column=0, sticky="w", padx=10, pady=8)
            
            # Price and return
            if analysis:
                price_label = ctk.CTkLabel(row_frame, text=f"${analysis.current_price:.2f}",
                                          font=ctk.CTkFont(size=11),
                                          text_color="black")
                price_label.grid(row=0, column=1, sticky="w", padx=10, pady=8)
                
                # Calculate actual return
                actual_return = -analysis.dip_percentage
                return_color = "#00aa44" if actual_return > 0 else "#cc3333" if actual_return < 0 else "black"
                return_text = f"{actual_return:+.1f}%" if actual_return != 0 else "0.0%"
                
                return_label = ctk.CTkLabel(row_frame, text=return_text,
                                           font=ctk.CTkFont(size=11, weight="bold"),
                                           text_color=return_color)
                return_label.grid(row=0, column=2, sticky="w", padx=10, pady=8)
            else:
                ctk.CTkLabel(row_frame, text="Loading...",
                            font=ctk.CTkFont(size=11),
                            text_color="gray").grid(row=0, column=1, sticky="w", padx=10, pady=8)
                ctk.CTkLabel(row_frame, text="--",
                            font=ctk.CTkFont(size=11),
                            text_color="gray").grid(row=0, column=2, sticky="w", padx=10, pady=8)
            
            # Remove button
            remove_btn = ctk.CTkButton(row_frame, text="×", width=24, height=24,
                                      fg_color="transparent", text_color="gray",
                                      hover_color="#ffebee",
                                      command=lambda s=stock.symbol: self.remove_stock(s))
            remove_btn.grid(row=0, column=3, sticky="w", padx=10, pady=8)
        
        # Update stats
        self.update_portfolio_stats(self.current_analyses)
    
    def update_portfolio_stats(self, analyses):
        """Update portfolio statistics."""
        if not analyses:
            self.total_stocks_card.update_value("0")
            self.opportunities_card.update_value("0")
            self.avg_dip_card.update_value("0%")
            self.buy_signals_card.update_value("0")
            return
        
        analyses_list = list(analyses.values())
        total_stocks = len(analyses_list)
        opportunities = len([a for a in analyses_list if a.opportunity_score > 70])
        avg_dip = sum(a.dip_percentage for a in analyses_list) / total_stocks if total_stocks > 0 else 0
        buy_signals = len([a for a in analyses_list if 'buy' in a.recommendation])
        
        self.total_stocks_card.update_value(str(total_stocks))
        self.opportunities_card.update_value(str(opportunities))
        self.avg_dip_card.update_value(f"{avg_dip:.1f}%")
        self.buy_signals_card.update_value(str(buy_signals))
    
    def add_stock_dialog(self):
        """Show modern add stock dialog."""
        dialog = ctk.CTkToplevel(self.app)
        dialog.title("Add Stock to Watchlist")
        dialog.geometry("600x500")
        dialog.transient(self.app)
        dialog.grab_set()
        
        # Center dialog
        dialog.geometry(f"+{self.app.winfo_x() + 100}+{self.app.winfo_y() + 100}")
        
        # Search widget
        search_widget = ModernSearchWidget(dialog, on_select_callback=lambda s: None)
        search_widget.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Buttons
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        def add_stock():
            symbol = search_widget.get_selected_symbol()
            if not symbol:
                messagebox.showerror("Error", "Please enter a stock symbol")
                return
            
            if self.portfolio.is_in_watchlist(symbol):
                messagebox.showwarning("Duplicate", f"{symbol} is already in your watchlist")
                return
            
            # Validate and add in background
            def validate_and_add():
                try:
                    if self.data_fetcher.validate_symbol(symbol):
                        stock_info = self.data_fetcher.get_stock_info(symbol)
                        name = stock_info.get('name', symbol) if stock_info else symbol
                        
                        if self.portfolio.add_stock(symbol, name):
                            self.app.after(0, lambda: [
                                messagebox.showinfo("Success", f"Added {symbol} to watchlist!"),
                                dialog.destroy(),
                                self.refresh_portfolio()
                            ])
                        else:
                            self.app.after(0, lambda: messagebox.showerror("Error", f"Failed to add {symbol}"))
                    else:
                        self.app.after(0, lambda: messagebox.showerror("Error", f"Invalid symbol: {symbol}"))
                except Exception as e:
                    self.app.after(0, lambda: messagebox.showerror("Error", f"Error: {str(e)}"))
            
            threading.Thread(target=validate_and_add, daemon=True).start()
        
        add_btn = ctk.CTkButton(button_frame, text="✅ Add to Watchlist", command=add_stock)
        add_btn.pack(side="right", padx=(10, 0))
        
        cancel_btn = ctk.CTkButton(button_frame, text="❌ Cancel", 
                                  fg_color="transparent", border_width=1,
                                  command=dialog.destroy)
        cancel_btn.pack(side="right")
    
    def remove_stock(self, symbol):
        """Remove stock from watchlist."""
        if messagebox.askyesno("Confirm Removal", f"Remove {symbol} from watchlist?"):
            if self.portfolio.remove_stock(symbol):
                self.status_label.configure(text=f"Removed {symbol} from watchlist")
                self.refresh_portfolio_display()
            else:
                messagebox.showerror("Error", f"Failed to remove {symbol}")
    
    def show_stock_details(self, symbol, analysis):
        """Show detailed stock analysis."""
        dialog = ctk.CTkToplevel(self.app)
        dialog.title(f"Stock Details - {symbol}")
        dialog.geometry("500x400")
        dialog.transient(self.app)
        
        details_text = ctk.CTkTextbox(dialog, font=ctk.CTkFont(family="Consolas"))
        details_text.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Format details
        details = f"""STOCK ANALYSIS: {symbol}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

💰 PRICE INFORMATION
Current Price: ${analysis.current_price:.2f}
Dip from High: {analysis.dip_from_high:.1f}%
Total Dip: {analysis.dip_percentage:.1f}%

🎯 OPPORTUNITY ANALYSIS
Opportunity Score: {analysis.opportunity_score:.0f}/100
Recommendation: {analysis.recommendation.replace('_', ' ').title()}

📈 TECHNICAL ANALYSIS
Trend: {analysis.trend.title()}
Volume Trend: {analysis.volume_trend.title()}
"""
        
        if analysis.support_level:
            details += f"Support Level: ${analysis.support_level:.2f}\n"
        if analysis.resistance_level:
            details += f"Resistance Level: ${analysis.resistance_level:.2f}\n"
        
        details_text.insert("1.0", details)
        details_text.configure(state="disabled")
    
    def refresh_portfolio(self):
        """Refresh portfolio analysis."""
        if not self.portfolio.watchlist:
            self.refresh_portfolio_display()
            return
        
        self.status_label.configure(text="Refreshing portfolio...")
        
        def refresh_task():
            try:
                symbols = self.portfolio.get_watchlist_symbols()
                stock_data = self.data_fetcher.get_multiple_stocks_data(symbols)
                
                analyses = {}
                for symbol, data in stock_data.items():
                    if data is not None:
                        analysis = self.analyzer.analyze_stock_dip(symbol, data)
                        analyses[symbol] = analysis
                
                self.task_queue.put(("portfolio_refreshed", analyses))
                
            except Exception as e:
                self.task_queue.put(("error", f"Error refreshing portfolio: {str(e)}"))
        
        threading.Thread(target=refresh_task, daemon=True).start()
    
    def analyze_blue_chips(self):
        """Analyze blue chip stocks."""
        category = self.category_var.get()
        
        if category == "Blue Chip Stocks":
            symbols = BlueChipStocks.get_blue_chips_only()[:20]
        elif category == "Popular ETFs":
            symbols = BlueChipStocks.get_etfs_only()[:20]
        else:
            symbols = BlueChipStocks.get_all_suggestions()[:30]
        
        self.status_label.configure(text=f"Analyzing {category.lower()}...")
        
        def analyze_task():
            try:
                stock_data = self.data_fetcher.get_multiple_stocks_data(symbols)
                
                analyses = []
                for symbol, data in stock_data.items():
                    if data is not None:
                        analysis = self.analyzer.analyze_stock_dip(symbol, data)
                        analyses.append(analysis)
                
                self.task_queue.put(("blue_chips_analyzed", analyses))
                
            except Exception as e:
                self.task_queue.put(("error", f"Error analyzing {category}: {str(e)}"))
        
        threading.Thread(target=analyze_task, daemon=True).start()
    
    def refresh_opportunities(self):
        """Refresh opportunities display."""
        self.update_opportunities_display()
    
    def update_opportunities_display(self, *args):
        """Update opportunities display based on filters."""
        if not self.current_analyses:
            # Clear and show message
            for widget in self.opportunities_frame.winfo_children():
                widget.destroy()
            msg_label = ctk.CTkLabel(self.opportunities_frame, text="No portfolio data available.\nPlease refresh your portfolio first.")
            msg_label.pack(pady=50)
            return
        
        try:
            min_dip = float(self.min_dip_var.get())
        except ValueError:
            min_dip = 5.0
        
        # Filter opportunities
        opportunities = []
        for analysis in self.current_analyses.values():
            if analysis.dip_percentage >= min_dip or analysis.opportunity_score > 60:
                opportunities.append(analysis)
        
        # Sort by opportunity score
        opportunities.sort(key=lambda x: x.opportunity_score, reverse=True)
        
        # Clear frame
        for widget in self.opportunities_frame.winfo_children():
            widget.destroy()
        
        if not opportunities:
            msg_label = ctk.CTkLabel(self.opportunities_frame, text="No opportunities found with current filters.")
            msg_label.pack(pady=50)
            return
        
        # Display opportunities
        for i, analysis in enumerate(opportunities, 1):
            opp_frame = ctk.CTkFrame(self.opportunities_frame)
            opp_frame.pack(fill="x", pady=5, padx=10)
            
            # Rank badge
            rank_label = ctk.CTkLabel(opp_frame, text=f"#{i}", 
                                     font=ctk.CTkFont(size=12, weight="bold"),
                                     width=30)
            rank_label.pack(side="left", padx=10, pady=10)
            
            # Stock info
            info_frame = ctk.CTkFrame(opp_frame, fg_color="transparent")
            info_frame.pack(side="left", fill="x", expand=True, padx=10, pady=10)
            
            symbol_label = ctk.CTkLabel(info_frame, text=analysis.symbol,
                                       font=ctk.CTkFont(size=14, weight="bold"))
            symbol_label.pack(anchor="w")
            
            details_text = f"Score: {analysis.opportunity_score:.0f} | Dip: {analysis.dip_percentage:.1f}% | {analysis.recommendation.replace('_', ' ').title()}"
            details_label = ctk.CTkLabel(info_frame, text=details_text,
                                        font=ctk.CTkFont(size=10),
                                        text_color=("gray60", "gray40"))
            details_label.pack(anchor="w")
            
            # Price info
            price_label = ctk.CTkLabel(opp_frame, text=f"${analysis.current_price:.2f}",
                                      font=ctk.CTkFont(size=12, weight="bold"))
            price_label.pack(side="right", padx=10, pady=10)
    
    def update_chart_display(self, *args):
        """Update chart display when chart type changes."""
        # This method is called when chart type selection changes
        pass
    
    def on_chart_timeframe_change(self, *args):
        """Handle timeframe change for charts."""
        # Auto-refresh chart when timeframe changes
        if hasattr(self, 'current_analyses') and self.current_analyses:
            self.generate_selected_chart()
    
    def generate_selected_chart(self):
        """Generate the selected chart type."""
        chart_type = self.chart_type_var.get()
        
        if chart_type == "DipFinder Chart":
            self.show_dipfinder_chart()
        elif chart_type == "Portfolio Overview":
            self.show_portfolio_chart()
        elif chart_type == "Opportunity Scores":
            self.show_opportunity_scores_chart()
    
    def show_dipfinder_chart(self):
        """Show comprehensive DipFinder chart with baseline and color coding."""
        if not self.current_analyses:
            messagebox.showwarning("No Data", "Please refresh your portfolio first.")
            return
        
        # No baseline needed - just showing pure returns
        
        # Get selected timeframe
        timeframe = self.chart_timeframe_var.get()
        
        # Clear chart frame
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        
        # Re-analyze stocks with selected timeframe if different from current
        self.status_label.configure(text=f"Generating DipFinder chart for {timeframe} period...")
        
        def generate_chart_task():
            try:
                # Get fresh data for the selected timeframe
                symbols = self.portfolio.get_watchlist_symbols()
                if not symbols:
                    self.app.after(0, lambda: messagebox.showwarning("No Data", "No stocks in watchlist."))
                    return
                
                # Fetch data with selected timeframe
                stock_data = self.data_fetcher.get_multiple_stocks_data(symbols, period=timeframe)
                
                analyses = {}
                for symbol, data in stock_data.items():
                    if data is not None:
                        # Pass the correct timeframe to analyzer
                        analysis = self.analyzer.analyze_stock_dip(symbol, data, timeframe)
                        analyses[symbol] = analysis
                
                self.app.after(0, lambda: self._render_dipfinder_chart(analyses, timeframe))
                
            except Exception as e:
                self.app.after(0, lambda: [
                    messagebox.showerror("Error", f"Error generating chart: {str(e)}"),
                    self.status_label.configure(text="Error generating chart")
                ])
        
        # Run chart generation in background
        threading.Thread(target=generate_chart_task, daemon=True).start()
    
    def _render_dipfinder_chart(self, analyses, timeframe):
        """Render the DipFinder chart with given analyses."""
        if not analyses:
            messagebox.showwarning("No Data", "No valid data for chart generation.")
            return
        
        # Create matplotlib figure with clean style like Qualtrim
        plt.style.use('default')  # Clean default style
        fig = Figure(figsize=(max(12, len(analyses) * 1.5), 8), dpi=100, facecolor='white')
        
        analyses_list = list(analyses.values())
        
        # Sort by actual return (worst performers first, best last)
        # Since dip_percentage = -return_percentage, higher dip = worse performance
        analyses_list.sort(key=lambda x: x.dip_percentage, reverse=True)
        
        symbols = [a.symbol for a in analyses_list]
        dip_percentages = [a.dip_percentage for a in analyses_list]
        
        # Use actual return percentages (convert from "dip" back to returns)
        # Since dip_percentage = -return_percentage, we flip it back
        actual_returns = [-dip for dip in dip_percentages]
        current_prices = [a.current_price for a in analyses_list]
        
        # Color coding based on performance
        colors = []
        for return_val in actual_returns:
            if return_val >= 5:    # Strong gains (5%+)
                colors.append('#22c55e')  # Green
            elif return_val >= 0:  # Positive gains (0-5%)
                colors.append('#84cc16')  # Light green
            elif return_val >= -5: # Small losses (0 to -5%)
                colors.append('#f59e0b')  # Amber/Orange
            else:                  # Large losses (-5% or more)
                colors.append('#ef4444')  # Red
        
        ax = fig.add_subplot(111, facecolor='white')
        
        # Create vertical bar chart (stocks on X-axis, bars extending upward from bottom)
        bars = ax.bar(range(len(symbols)), actual_returns, color=colors, alpha=0.8, width=0.6)
        ax.set_xticks(range(len(symbols)))
        ax.set_xticklabels(symbols, rotation=45, ha='right')
        
        # Add baseline line (horizontal line at y=0)
        ax.axhline(y=0, color='black', linestyle='-', linewidth=1, alpha=0.3)
        
        # Clean chart formatting
        ax.set_title(f'Stock Returns ({timeframe})', 
                    color='black', fontsize=16, pad=20, weight='bold')
        ax.set_xlabel('', color='black', fontsize=12)
        ax.set_ylabel('', color='black', fontsize=12)
        ax.tick_params(colors='black', labelsize=10)
        
        # Dynamic chart scaling
        if actual_returns and all(not (math.isnan(val) or math.isinf(val)) for val in actual_returns):
            min_return = min(actual_returns)
            max_return = max(actual_returns)
            data_range = max_return - min_return
            
            if data_range < 5:
                data_range = 5
            
            top_padding = max(data_range * 0.20, 2)
            bottom_padding = max(data_range * 0.40, 5)
            
            y_min = min_return - bottom_padding
            y_max = max_return + top_padding
            ax.set_ylim(y_min, y_max)
        else:
            ax.set_ylim(-10, 10)
        
        # Add value labels on bars with stock price
        y_min, y_max = ax.get_ylim()
        chart_range = y_max - y_min
        
        for i, (bar, return_val, price) in enumerate(zip(bars, actual_returns, current_prices)):
            height = bar.get_height()
            
            # Position labels
            if height >= 0:
                label_offset = max(chart_range * 0.02, 0.5)
                label_y = height + label_offset
                va = 'bottom'
            else:
                label_offset = max(chart_range * 0.02, 0.5)
                label_y = height - label_offset
                va = 'top'
            
            # Return percentage
            ax.text(i, label_y, 
                   f'{return_val:+.1f}%',
                   ha='center', va=va, 
                   color='black', fontsize=9, weight='bold')
            
            # Position stock price
            y_min, y_max = ax.get_ylim()
            price_y = y_min + (y_max - y_min) * 0.08
            ax.text(i, price_y, 
                   f'${price:.2f}',
                   ha='center', va='center', 
                   color='#666666', fontsize=8, weight='bold',
                   bbox=dict(boxstyle="round,pad=0.2", facecolor='white', 
                            edgecolor='lightgray', alpha=0.9))
        
        # Ensure proper spacing between bars
        ax.set_xlim(-0.5, len(symbols) - 0.5)
        
        # Clean grid and styling
        ax.grid(True, alpha=0.2, axis='y', linestyle='-', linewidth=0.5, color='gray')
        ax.set_axisbelow(True)
        
        # Add color legend positioned outside the plot area
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor='#22c55e', label='Strong Gains (≥5%)'),
            Patch(facecolor='#84cc16', label='Small Gains (0-5%)'),
            Patch(facecolor='#f59e0b', label='Small Losses (0 to -5%)'),
            Patch(facecolor='#ef4444', label='Large Losses (≤-5%)')
        ]
        ax.legend(handles=legend_elements, 
                 bbox_to_anchor=(1.02, 1), loc='upper left',
                 facecolor='white', edgecolor='lightgray', 
                 fontsize=8, frameon=True)
        
        # Clean chart borders
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('lightgray')
        ax.spines['bottom'].set_color('lightgray')
        
        # Adjust layout for clean appearance with space for legend and price labels
        fig.subplots_adjust(left=0.08, right=0.85, top=0.9, bottom=0.20)
        
        # Add to tkinter with full expansion
        canvas = FigureCanvasTkAgg(fig, self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)
        
        self.status_label.configure(text=f"DipFinder chart generated for {timeframe} period")
    
    def show_initial_chart(self):
        """Show initial chart if portfolio has data."""
        if self.current_analyses and hasattr(self, 'chart_type_var'):
            # Switch to charts tab and show DipFinder chart
            self.tabview.set("Charts")
            self.show_dipfinder_chart()
    
    def show_portfolio_chart(self):
        """Show portfolio overview chart."""
        if not self.current_analyses:
            messagebox.showwarning("No Data", "Please refresh your portfolio first.")
            return
        
        # Clear chart frame
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        
        # Create matplotlib figure with clean theme
        plt.style.use('default')
        fig = Figure(figsize=(10, 6), dpi=100, facecolor='#212121')
        
        analyses = list(self.current_analyses.values())
        symbols = [a.symbol for a in analyses]
        opportunity_scores = [a.opportunity_score for a in analyses]
        
        ax = fig.add_subplot(111, facecolor='#2b2b2b')
        bars = ax.bar(symbols, opportunity_scores, color='#4dabf7', alpha=0.8)
        
        ax.set_title('Portfolio Opportunity Scores', color='white', fontsize=14)
        ax.set_ylabel('Opportunity Score', color='white')
        ax.tick_params(colors='white')
        
        # Rotate x-axis labels
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
        
        fig.tight_layout()
        
        # Add to tkinter
        canvas = FigureCanvasTkAgg(fig, self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
    
    def show_opportunity_scores_chart(self):
        """Show opportunity scores comparison chart."""
        if not self.current_analyses:
            messagebox.showwarning("No Data", "Please refresh your portfolio first.")
            return
        
        # Clear chart frame
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        
        # Create matplotlib figure with clean theme
        plt.style.use('default')
        fig = Figure(figsize=(10, 8), dpi=100, facecolor='#212121')
        
        analyses = list(self.current_analyses.values())
        
        # Sort by opportunity score
        analyses.sort(key=lambda x: x.opportunity_score, reverse=True)
        
        symbols = [a.symbol for a in analyses]
        scores = [a.opportunity_score for a in analyses]
        
        # Color coding based on score ranges
        colors = []
        for score in scores:
            if score >= 80:
                colors.append('#00d4aa')  # Green
            elif score >= 60:
                colors.append('#4dabf7')  # Blue
            elif score >= 40:
                colors.append('#ffd93d')  # Yellow
            else:
                colors.append('#ff6b6b')  # Red
        
        ax = fig.add_subplot(111, facecolor='#2b2b2b')
        bars = ax.barh(symbols, scores, color=colors, alpha=0.8)
        
        # Add score threshold lines
        ax.axvline(x=80, color='#00d4aa', linestyle='--', alpha=0.6, label='Excellent (80+)')
        ax.axvline(x=60, color='#4dabf7', linestyle='--', alpha=0.6, label='Good (60+)')
        ax.axvline(x=40, color='#ffd93d', linestyle='--', alpha=0.6, label='Fair (40+)')
        
        ax.set_title('Opportunity Scores Ranking', color='black', fontsize=16, pad=20)
        ax.set_xlabel('Opportunity Score', color='black', fontsize=12)
        ax.set_ylabel('Stocks', color='black', fontsize=12)
        ax.tick_params(colors='black')
        
        # Add value labels
        for bar, score in zip(bars, scores):
            width = bar.get_width()
            ax.text(width + 1, bar.get_y() + bar.get_height()/2, 
                   f'{score:.0f}',
                   ha='left', va='center', color='black', fontsize=10)
        
        ax.legend(loc='lower right', facecolor='white', edgecolor='black', labelcolor='black')
        ax.invert_yaxis()
        
        fig.tight_layout()
        
        # Add to tkinter
        canvas = FigureCanvasTkAgg(fig, self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
    
    def show_settings(self):
        """Show settings dialog."""
        dialog = ctk.CTkToplevel(self.app)
        dialog.title("Settings")
        dialog.geometry("400x200")
        dialog.transient(self.app)
        dialog.grab_set()
        
        # Settings content here
        settings_label = ctk.CTkLabel(dialog, text="Settings", font=ctk.CTkFont(size=18, weight="bold"))
        settings_label.pack(pady=20)
        
        # Data refresh settings
        refresh_frame = ctk.CTkFrame(dialog)
        refresh_frame.pack(fill="x", padx=20, pady=10)
        
        refresh_label = ctk.CTkLabel(refresh_frame, text="Auto-refresh interval (minutes):")
        refresh_label.pack(pady=10)
        
        refresh_entry = ctk.CTkEntry(refresh_frame, placeholder_text="15")
        refresh_entry.pack(pady=5)
    
    def update_summary(self):
        """Update visual summary display."""
        if not self.current_analyses:
            # Update cards with no data
            for key in self.summary_cards:
                self.summary_cards[key]["value"].configure(text="--")
            return
        
        # Generate summary using reporter
        analyses_list = list(self.current_analyses.values())
        report = self.reporter.generate_summary_report(analyses_list)
        
        # Update metric cards
        self.summary_cards["total_stocks"]["value"].configure(text=str(report['total_stocks']))
        
        avg_return = -report['average_dip_percentage']  # Convert dip to return
        self.summary_cards["avg_return"]["value"].configure(
            text=f"{avg_return:+.1f}%",
            text_color="#28a745" if avg_return >= 0 else "#dc3545"
        )
        
        # Find best and worst performers
        sorted_analyses = sorted(analyses_list, key=lambda x: x.dip_percentage)
        best_performer = sorted_analyses[0]  # Lowest dip = best performer
        worst_performer = sorted_analyses[-1]  # Highest dip = worst performer
        
        self.summary_cards["best_performer"]["value"].configure(
            text=f"{best_performer.symbol} {-best_performer.dip_percentage:+.1f}%",
            text_color="#28a745"
        )
        self.summary_cards["worst_performer"]["value"].configure(
            text=f"{worst_performer.symbol} {-worst_performer.dip_percentage:+.1f}%",
            text_color="#dc3545"
        )
        
        # Update mini chart
        self.update_summary_chart(analyses_list)
        
        # Update opportunities list
        self.update_summary_opportunities(analyses_list)
    
    def update_summary_chart(self, analyses_list):
        """Update the mini chart in summary tab."""
        # Clear existing chart
        for widget in self.summary_chart_frame.winfo_children():
            widget.destroy()
        
        if not analyses_list:
            return
            
        # Create a mini horizontal bar chart
        fig = Figure(figsize=(8, 4), dpi=100, facecolor='white')
        ax = fig.add_subplot(111, facecolor='white')
        
        # Sort and take top 3 best and worst performers
        sorted_by_return = sorted(analyses_list, key=lambda x: -x.dip_percentage)  # Best returns first
        top_performers = sorted_by_return[:3]
        worst_performers = sorted_by_return[-3:]
        
        # Combine and create chart data
        chart_data = top_performers + worst_performers
        symbols = [a.symbol for a in chart_data]
        returns = [-a.dip_percentage for a in chart_data]  # Convert to actual returns
        colors = ['#28a745' if r >= 0 else '#dc3545' for r in returns]
        
        y_pos = range(len(symbols))
        bars = ax.barh(y_pos, returns, color=colors, alpha=0.8)
        
        ax.set_yticks(y_pos)
        ax.set_yticklabels(symbols)
        ax.set_xlabel('Return %', color='black', fontsize=10)
        ax.tick_params(colors='black', labelsize=9)
        ax.axvline(x=0, color='black', linestyle='-', alpha=0.3)
        
        # Add value labels
        for i, (bar, return_val) in enumerate(zip(bars, returns)):
            width = bar.get_width()
            label_x = width + (0.5 if width >= 0 else -0.5)
            ax.text(label_x, bar.get_y() + bar.get_height()/2, 
                   f'{return_val:+.1f}%',
                   ha='left' if width >= 0 else 'right', va='center', 
                   color='black', fontsize=8)
        
        ax.grid(True, alpha=0.2, axis='x')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('lightgray')
        ax.spines['bottom'].set_color('lightgray')
        
        fig.tight_layout()
        
        # Add to frame
        canvas = FigureCanvasTkAgg(fig, self.summary_chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
    
    def update_summary_opportunities(self, analyses_list):
        """Update the opportunities list in summary tab."""
        # Clear existing opportunities
        for widget in self.opportunities_list.winfo_children():
            widget.destroy()
        
        # Find top opportunities
        sorted_opportunities = sorted(analyses_list, key=lambda x: x.opportunity_score, reverse=True)
        top_opportunities = sorted_opportunities[:5]
        
        for i, analysis in enumerate(top_opportunities):
            opp_frame = ctk.CTkFrame(self.opportunities_list, fg_color="transparent")
            opp_frame.pack(fill="x", pady=2)
            opp_frame.grid_columnconfigure(1, weight=1)
            
            # Rank
            rank_label = ctk.CTkLabel(opp_frame, text=f"{i+1}.",
                                     font=ctk.CTkFont(size=12, weight="bold"),
                                     text_color="gray", width=20)
            rank_label.grid(row=0, column=0, padx=(5, 0), sticky="w")
            
            # Symbol
            symbol_label = ctk.CTkLabel(opp_frame, text=analysis.symbol,
                                       font=ctk.CTkFont(size=12, weight="bold"),
                                       text_color="black", width=60)
            symbol_label.grid(row=0, column=1, padx=5, sticky="w")
            
            # Score
            score_label = ctk.CTkLabel(opp_frame, text=f"{analysis.opportunity_score:.0f} pts",
                                      font=ctk.CTkFont(size=11),
                                      text_color="#4a90e2", width=60)
            score_label.grid(row=0, column=2, padx=5, sticky="w")
            
            # Return
            return_val = -analysis.dip_percentage
            return_color = "#28a745" if return_val >= 0 else "#dc3545"
            return_label = ctk.CTkLabel(opp_frame, text=f"{return_val:+.1f}%",
                                       font=ctk.CTkFont(size=11),
                                       text_color=return_color, width=60)
            return_label.grid(row=0, column=3, padx=5, sticky="w")
    
    def process_queue(self):
        """Process task queue for thread-safe GUI updates."""
        try:
            while True:
                task_type, data = self.task_queue.get_nowait()
                
                if task_type == "portfolio_refreshed":
                    self.current_analyses = data
                    self.refresh_portfolio_display()
                    self.update_summary()
                    self.update_opportunities_display()  # Update opportunities when portfolio refreshes
                    # Auto-generate DipFinder chart if it's the selected chart type
                    if hasattr(self, 'chart_type_var') and self.chart_type_var.get() == "DipFinder Chart":
                        self.show_dipfinder_chart()
                    self.status_label.configure(text="Portfolio refreshed")
                    
                elif task_type == "blue_chips_analyzed":
                    # Clear and populate blue chips frame
                    for widget in self.blue_chips_frame.winfo_children():
                        widget.destroy()
                    
                    # Filter and sort opportunities
                    opportunities = [a for a in data if a.dip_percentage > 3 or a.opportunity_score > 60]
                    opportunities = sorted(opportunities, key=lambda x: x.opportunity_score, reverse=True)
                    
                    for analysis in opportunities[:15]:  # Show top 15
                        # Create a simplified stock card for blue chips
                        card_text = f"{analysis.symbol} - Score: {analysis.opportunity_score:.0f}, Dip: {analysis.dip_percentage:.1f}%"
                        label = ctk.CTkLabel(self.blue_chips_frame, text=card_text,
                                           font=ctk.CTkFont(size=12))
                        label.pack(fill="x", pady=2)
                    
                    self.status_label.configure(text="Blue chips analysis complete")
                    
                elif task_type == "error":
                    messagebox.showerror("Error", data)
                    self.status_label.configure(text="Error occurred")
                    
        except queue.Empty:
            pass
        
        # Schedule next check
        self.app.after(100, self.process_queue)
    
    def run(self):
        """Run the modern GUI application."""
        try:
            self.app.mainloop()
        except KeyboardInterrupt:
            pass


def main():
    """Main entry point for modern GUI application."""
    app = ModernDipFinderGUI()
    app.run()


if __name__ == "__main__":
    main()
