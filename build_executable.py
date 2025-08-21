"""
Build script to create a standalone executable for DipFinder.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def build_executable():
    """Build standalone executable using PyInstaller."""
    
    print("🔨 Building DipFinder executable...")
    
    # Check if PyInstaller is installed
    try:
        import PyInstaller
    except ImportError:
        print("❌ PyInstaller not found. Installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller>=5.0.0"], check=True)
    
    # Clean previous builds
    if os.path.exists("build"):
        shutil.rmtree("build")
    if os.path.exists("dist"):
        shutil.rmtree("dist")
    
    # PyInstaller command - streamlined for GUI-only
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=DipFinder",
        "--onefile",
        "--windowed",  # No console window on Windows
        "--add-data=requirements.txt;.",
        "--hidden-import=yfinance",
        "--hidden-import=pandas", 
        "--hidden-import=matplotlib",
        "--hidden-import=seaborn",
        "--hidden-import=tkinter",
        "--hidden-import=PIL",
        "--collect-all=yfinance",
        "--collect-all=matplotlib",
        "--exclude-module=plotly",  # Remove unused plotly
        "--exclude-module=click",   # Remove unused click
        "--exclude-module=rich",    # Remove unused rich
        "run_gui.py"
    ]
    
    # Remove empty icon parameter
    cmd = [arg for arg in cmd if arg]
    
    print(f"Running: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ Build completed successfully!")
        
        # Check if executable was created
        exe_name = "DipFinder.exe" if sys.platform == "win32" else "DipFinder"
        exe_path = Path("dist") / exe_name
        
        if exe_path.exists():
            print(f"📦 Executable created: {exe_path}")
            print(f"📁 Size: {exe_path.stat().st_size / (1024*1024):.1f} MB")
            
            # Create a simple README for distribution
            readme_content = f"""# DipFinder - Stock Opportunity Tracker

## Quick Start
1. Double-click {exe_name} to run the application
2. Add stocks to your watchlist (up to 10 stocks)
3. Click "Refresh All" to analyze your portfolio
4. View opportunities in the various tabs

## Features
- Real-time stock data analysis
- Dip detection and opportunity scoring
- Blue chip stock suggestions
- Interactive charts and visualizations
- Portfolio export/import

## System Requirements
- Windows 10 or later / macOS 10.14+ / Linux
- Internet connection for real-time data
- At least 512MB available RAM

## Troubleshooting
- If the app doesn't start, try running as administrator
- Ensure you have an active internet connection
- Check Windows Defender/antivirus isn't blocking the app

For support or updates, visit: https://github.com/yourusername/dipfinder
"""
            
            with open("dist/README.txt", "w") as f:
                f.write(readme_content)
            
            print("\n🎉 Build complete! Check the 'dist' folder for your executable.")
            
        else:
            print("❌ Executable not found in dist folder")
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Build failed: {e}")
        print(f"Output: {e.stdout}")
        print(f"Error: {e.stderr}")
        return False
    
    return True

def create_installer_script():
    """Create a simple installer script."""
    installer_content = """@echo off
echo Installing DipFinder...

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

if errorlevel 1 (
    echo Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo ✅ Installation complete!
echo.
echo To run DipFinder:
echo   GUI Version: python run_gui.py
echo   CLI Version: python dipfinder.py
echo.
pause
"""
    
    with open("install.bat", "w") as f:
        f.write(installer_content)
    
    print("📝 Created install.bat for Windows users")

if __name__ == "__main__":
    print("DipFinder Build Script")
    print("======================")
    
    choice = input("Choose build option:\n1. Create executable\n2. Create installer script\n3. Both\nChoice (1-3): ")
    
    if choice in ["1", "3"]:
        success = build_executable()
        if not success:
            sys.exit(1)
    
    if choice in ["2", "3"]:
        create_installer_script()
    
    print("\n🎯 Build process completed!")
