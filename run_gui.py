#!/usr/bin/env python3
"""
DipFinder - Stock Analysis Application
Professional desktop application for analyzing stock opportunities and portfolio tracking.
"""

import sys
import os
import tkinter as tk
from tkinter import messagebox

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def check_dependencies():
    """Check if all required dependencies are available."""
    missing_deps = []
    
    # Check required dependencies
    required_deps = ['yfinance', 'pandas', 'matplotlib', 'seaborn', 'customtkinter']
    
    for dep in required_deps:
        try:
            __import__(dep)
        except ImportError:
            missing_deps.append(dep)
    
    if missing_deps:
        root = tk.Tk()
        root.withdraw()
        
        error_msg = f"""Missing required dependencies:
{', '.join(missing_deps)}

Please install dependencies by running:
pip install -r requirements.txt

Or install the missing packages:
pip install {' '.join(missing_deps)}

Application Features:
• Professional interface
• Real-time stock data
• Portfolio analysis
• Return charts"""
        
        messagebox.showerror("Missing Dependencies", error_msg)
        return False
    
    return True


def main():
    """Main entry point."""
    print("DipFinder Stock Analysis")
    print("========================")
    
    if not check_dependencies():
        return
    
    try:
        print("Loading application...")
        from dipfinder.modern_gui import ModernDipFinderGUI
        
        print("Features:")
        print("  • Clean professional interface")
        print("  • Real-time stock data")
        print("  • Portfolio tracking")
        print("  • Return analysis charts")
        print("  • Market opportunities")
        print()
        print("Starting DipFinder...")
        
        # Create and run the application
        app = ModernDipFinderGUI()
        app.run()
        
    except ImportError as e:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Import Error", f"Failed to import application:\n{str(e)}\n\nTry: pip install -r requirements.txt")
        
    except Exception as e:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Application Error", f"An error occurred:\n{str(e)}")


if __name__ == "__main__":
    main()