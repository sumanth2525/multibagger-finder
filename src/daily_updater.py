"""
Daily Data Updater - Ensures data is inserted only once per day
"""

import logging
from datetime import date, datetime
from typing import List, Optional
from src.data_ingestion import StockDataIngestion
from src.metrics_calculator import MetricsCalculator
from src.db_adapter import get_database_adapter
from src.stock_list_manager import StockListManager, get_comprehensive_stock_list
import os

logger = logging.getLogger(__name__)


class DailyUpdater:
    """Handles daily data updates with duplicate prevention"""
    
    def __init__(self):
        self.db_adapter = get_database_adapter()
        self.ingestion = StockDataIngestion()
        self.calculator = MetricsCalculator()
        self.today = date.today()
    
    def connect(self):
        """Connect to database"""
        self.db_adapter.connect()
        self.ingestion.connect()
        self.calculator.connect()
    
    def close(self):
        """Close database connections"""
        self.ingestion.close()
        self.calculator.close()
        self.db_adapter.close()
    
    def is_data_updated_today(self, symbol: Optional[str] = None) -> bool:
        """
        Check if data has been updated today
        
        Args:
            symbol: Specific stock symbol to check. If None, checks if any stock was updated today.
        
        Returns:
            True if data exists for today, False otherwise
        """
        try:
            import os
            db_type = os.getenv('DB_TYPE', 'postgresql').lower()
            
            if symbol:
                # Check specific stock
                if db_type in ['sqlserver', 'mssql']:
                    query = """
                        SELECT COUNT(*) as count
                        FROM daily_prices
                        WHERE symbol = ? AND trade_date = CAST(GETDATE() AS DATE)
                    """
                else:
                    query = """
                        SELECT COUNT(*) as count
                        FROM daily_prices
                        WHERE symbol = ? AND trade_date = CURRENT_DATE
                    """
                result = self.db_adapter.execute_query(query, (symbol,))
            else:
                # Check if any stock was updated today
                if db_type in ['sqlserver', 'mssql']:
                    query = """
                        SELECT COUNT(*) as count
                        FROM daily_prices
                        WHERE trade_date = CAST(GETDATE() AS DATE)
                    """
                else:
                    query = """
                        SELECT COUNT(*) as count
                        FROM daily_prices
                        WHERE trade_date = CURRENT_DATE
                    """
                result = self.db_adapter.execute_query(query)
            
            if result:
                count = result[0]['count'] if isinstance(result[0], dict) else result[0][0]
                return count > 0
            return False
        except Exception as e:
            logger.error(f"Error checking today's data: {e}")
            return False
    
    def get_stocks_needing_update(self, all_stocks: List[str]) -> List[str]:
        """
        Get list of stocks that need data update for today
        
        Args:
            all_stocks: List of all stock symbols
        
        Returns:
            List of stocks that don't have today's data
        """
        stocks_needing_update = []
        
        logger.info(f"Checking which of {len(all_stocks)} stocks need update...")
        
        for i, symbol in enumerate(all_stocks, 1):
            if i % 100 == 0:
                logger.info(f"Checked {i}/{len(all_stocks)} stocks...")
            
            if not self.is_data_updated_today(symbol):
                stocks_needing_update.append(symbol)
        
        logger.info(f"Found {len(stocks_needing_update)} stocks needing update (out of {len(all_stocks)})")
        return stocks_needing_update
    
    def update_daily_data(self, stocks: Optional[List[str]] = None, 
                          force_update: bool = False,
                          use_all_stocks: bool = True):
        """
        Update daily data for stocks
        
        Args:
            stocks: List of stock symbols to update. If None, uses all stocks.
            force_update: If True, updates even if data exists for today
            use_all_stocks: If True, attempts to get comprehensive stock list (4382 stocks)
        """
        logger.info("=" * 60)
        logger.info(f"Daily Data Update - {self.today}")
        logger.info("=" * 60)
        
        # Check if already updated today
        if not force_update and self.is_data_updated_today():
            logger.info("✅ Data already updated today. Use force_update=True to override.")
            return
        
        # Get stock list
        if stocks is None:
            if use_all_stocks:
                logger.info("Fetching comprehensive stock list (4382 stocks)...")
                stocks = get_comprehensive_stock_list(target_count=4382)
            else:
                stocks = self.ingestion.get_nse_symbols()
        
        logger.info(f"Total stocks to process: {len(stocks)}")
        
        # Get stocks needing update
        if not force_update:
            stocks = self.get_stocks_needing_update(stocks)
            if not stocks:
                logger.info("✅ All stocks already have today's data!")
                return
        
        # Update data
        logger.info(f"Updating data for {len(stocks)} stocks...")
        
        # Step 1: Ingest price data
        logger.info("\n[Step 1/2] Ingesting daily price data...")
        self.ingestion.ingest_multiple_stocks(stocks, period="1d", delay=0.3)
        
        # Step 2: Calculate metrics
        logger.info("\n[Step 2/2] Calculating metrics...")
        self.calculator.calculate_all_stocks()
        
        logger.info("\n" + "=" * 60)
        logger.info("✅ Daily update completed successfully!")
        logger.info("=" * 60)
    
    def update_full_historical_data(self, stocks: Optional[List[str]] = None):
        """
        Update full historical data (5 years) for stocks
        Use this for initial setup or periodic full refresh
        
        Args:
            stocks: List of stock symbols. If None, uses all stocks.
        """
        logger.info("=" * 60)
        logger.info("Full Historical Data Update (5 years)")
        logger.info("=" * 60)
        
        if stocks is None:
            stocks = get_comprehensive_stock_list(target_count=4382)
        
        logger.info(f"Updating full historical data for {len(stocks)} stocks...")
        
        # Ingest 5 years of data
        self.ingestion.ingest_multiple_stocks(stocks, period="5y", delay=0.5)
        
        # Calculate metrics
        self.calculator.calculate_all_stocks()
        
        logger.info("✅ Full historical update completed!")


def main():
    """Main function for daily update"""
    import sys
    
    updater = DailyUpdater()
    
    try:
        updater.connect()
        
        # Check command line arguments
        force = '--force' in sys.argv
        full = '--full' in sys.argv
        
        if full:
            # Full historical update
            updater.update_full_historical_data()
        else:
            # Daily update
            updater.update_daily_data(force_update=force)
        
    except Exception as e:
        logger.error(f"Daily update failed: {e}")
        sys.exit(1)
    finally:
        updater.close()


if __name__ == "__main__":
    main()

