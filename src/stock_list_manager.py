"""
Stock List Manager - Handles comprehensive NSE/BSE stock lists
Supports fetching and managing 4382+ stocks
"""

import logging
import csv
import os
from typing import List, Optional
from src.config import DEFAULT_NSE_STOCKS

logger = logging.getLogger(__name__)


class StockListManager:
    """Manages comprehensive stock lists for data ingestion"""
    
    def __init__(self, stock_list_file: Optional[str] = None):
        """
        Initialize stock list manager
        
        Args:
            stock_list_file: Path to CSV file with stock symbols. If None, uses default list.
        """
        self.stock_list_file = stock_list_file or 'data/nse_stocks.csv'
        self._stock_list = None
    
    def get_all_stocks(self) -> List[str]:
        """
        Get comprehensive list of all NSE stocks
        
        Returns:
            List of stock symbols with .NS suffix
        """
        if self._stock_list is not None:
            return self._stock_list
        
        # Try to load from file first
        if os.path.exists(self.stock_list_file):
            try:
                stocks = self._load_from_file()
                if stocks:
                    self._stock_list = stocks
                    logger.info(f"Loaded {len(stocks)} stocks from {self.stock_list_file}")
                    return stocks
            except Exception as e:
                logger.warning(f"Error loading stock list from file: {e}")
        
        # Fallback to default list
        logger.info("Using default stock list")
        self._stock_list = DEFAULT_NSE_STOCKS
        return self._stock_list
    
    def _load_from_file(self) -> List[str]:
        """Load stock list from CSV file"""
        stocks = []
        try:
            with open(self.stock_list_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    symbol = row.get('symbol', '').strip()
                    if symbol:
                        # Ensure .NS suffix
                        if not symbol.endswith('.NS') and not symbol.endswith('.BO'):
                            symbol = f"{symbol}.NS"
                        stocks.append(symbol)
            return stocks
        except Exception as e:
            logger.error(f"Error reading stock list file: {e}")
            return []
    
    def save_stock_list(self, stocks: List[str], filepath: Optional[str] = None):
        """
        Save stock list to CSV file
        
        Args:
            stocks: List of stock symbols
            filepath: Path to save file. If None, uses default.
        """
        filepath = filepath or self.stock_list_file
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(filepath) if os.path.dirname(filepath) else '.', exist_ok=True)
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['symbol', 'exchange'])
                for stock in stocks:
                    exchange = 'NSE' if '.NS' in stock else 'BSE' if '.BO' in stock else 'NSE'
                    writer.writerow([stock, exchange])
            logger.info(f"Saved {len(stocks)} stocks to {filepath}")
        except Exception as e:
            logger.error(f"Error saving stock list: {e}")
            raise
    
    def fetch_nse_stocks_from_api(self) -> List[str]:
        """
        Fetch comprehensive NSE stock list from API
        This would integrate with NSE API or other sources to get all 4382 stocks
        
        Returns:
            List of all NSE stock symbols
        """
        stocks = []
        
        # Method 1: Try NSE official API
        try:
            import requests
            # NSE equity list endpoint (example - may need adjustment)
            url = "https://www.nseindia.com/api/equity-stockIndices?index=SECURITIES%20IN%20F%26O"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            if response.status_code == 200:
                data = response.json()
                for item in data.get('data', []):
                    symbol = item.get('symbol', '')
                    if symbol:
                        stocks.append(f"{symbol}.NS")
                logger.info(f"Fetched {len(stocks)} stocks from NSE API")
        except Exception as e:
            logger.warning(f"Could not fetch from NSE API: {e}")
        
        # Method 2: If NSE API fails, use a comprehensive static list
        if not stocks:
            # You can expand this list or load from a file
            # For now, return default list
            stocks = DEFAULT_NSE_STOCKS
            logger.info("Using default stock list as fallback")
        
        return stocks
    
    def get_stock_count(self) -> int:
        """Get total number of stocks in the list"""
        return len(self.get_all_stocks())


def get_comprehensive_stock_list(target_count: int = 4382) -> List[str]:
    """
    Get comprehensive stock list, attempting to reach target count
    
    Args:
        target_count: Target number of stocks (default 4382)
    
    Returns:
        List of stock symbols
    """
    manager = StockListManager()
    
    # Try to fetch from API first
    stocks = manager.fetch_nse_stocks_from_api()
    
    # If we don't have enough, try to load from file
    if len(stocks) < target_count:
        file_stocks = manager.get_all_stocks()
        # Merge and deduplicate
        all_stocks = list(set(stocks + file_stocks))
        if len(all_stocks) > len(stocks):
            stocks = all_stocks
    
    logger.info(f"Total stocks available: {len(stocks)} (target: {target_count})")
    return stocks

