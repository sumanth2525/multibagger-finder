"""
Configuration module for Multibagger Finder
Centralized configuration management
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def get_db_config():
    """
    Get database configuration from environment variables or defaults
    Supports both PostgreSQL and SQL Server
    
    Returns:
        dict: Database configuration dictionary
    """
    db_type = os.getenv('DB_TYPE', 'postgresql').lower()
    
    if db_type == 'sqlserver' or db_type == 'mssql':
        # SQL Server configuration
        return {
            'server': os.getenv('DB_SERVER', os.getenv('DB_HOST', 'localhost\\SQLEXPRESS')),
            'database': os.getenv('DB_NAME', 'multibagger_finder'),
            'user': os.getenv('DB_USER'),  # Optional for Windows Auth
            'password': os.getenv('DB_PASSWORD'),  # Optional for Windows Auth
            'trusted_connection': os.getenv('DB_TRUSTED_CONNECTION', 'true').lower() == 'true'
        }
    else:
        # PostgreSQL configuration
        return {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', 5432)),
            'database': os.getenv('DB_NAME', 'multibagger_finder'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', 'postgres')
        }


def get_api_config():
    """
    Get API configuration
    
    Returns:
        dict: API configuration dictionary
    """
    return {
        'host': os.getenv('API_HOST', '0.0.0.0'),
        'port': int(os.getenv('API_PORT', 8000))
    }


# Default stock symbols for NSE (can be extended)
DEFAULT_NSE_STOCKS = [
    'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'INFY.NS', 'HINDUNILVR.NS',
    'ICICIBANK.NS', 'BHARTIARTL.NS', 'SBIN.NS', 'BAJFINANCE.NS', 'LICI.NS',
    'ITC.NS', 'KOTAKBANK.NS', 'LT.NS', 'HCLTECH.NS', 'AXISBANK.NS',
    'ASIANPAINT.NS', 'MARUTI.NS', 'TITAN.NS', 'ULTRACEMCO.NS', 'SUNPHARMA.NS',
    'NESTLEIND.NS', 'WIPRO.NS', 'ONGC.NS', 'POWERGRID.NS', 'NTPC.NS',
    'M&M.NS', 'TECHM.NS', 'ADANIENT.NS', 'JSWSTEEL.NS', 'TATASTEEL.NS',
    'ADANIPORTS.NS', 'TATAMOTORS.NS', 'DIVISLAB.NS', 'BAJAJFINSV.NS', 'HINDALCO.NS',
    'GRASIM.NS', 'COALINDIA.NS', 'BPCL.NS', 'HEROMOTOCO.NS', 'EICHERMOT.NS',
    'DRREDDY.NS', 'CIPLA.NS', 'BRITANNIA.NS', 'INDUSINDBK.NS', 'APOLLOHOSP.NS',
    'VEDL.NS', 'SBILIFE.NS', 'HDFCLIFE.NS', 'GODREJCP.NS', 'DABUR.NS'
]

# Risk-free rate for Sharpe ratio calculation (India)
RISK_FREE_RATE = 6.0  # Approximate 10-year government bond yield

# Data ingestion settings
YAHOO_FINANCE_RATE_LIMIT = float(os.getenv('YAHOO_FINANCE_RATE_LIMIT', '0.5'))  # seconds

