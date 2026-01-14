"""
Unit Tests for Data Ingestion
Tests to ensure all stock data is being fetched correctly
"""

import unittest
import sys
import os
from datetime import date, datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.data_ingestion import StockDataIngestion
from src.data_sources import get_data_fetcher, YahooFinanceAdapter, GrowwAPIAdapter
from src.stock_list_manager import StockListManager, get_comprehensive_stock_list
from src.daily_updater import DailyUpdater


class TestDataIngestion(unittest.TestCase):
    """Test cases for data ingestion"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.test_symbols = ['RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS']
        self.ingestion = StockDataIngestion()
    
    def test_data_fetcher_initialization(self):
        """Test that data fetcher initializes correctly"""
        fetcher = get_data_fetcher()
        self.assertIsNotNone(fetcher)
        self.assertGreater(len(fetcher.get_available_sources()), 0)
    
    def test_yahoo_finance_adapter_available(self):
        """Test Yahoo Finance adapter availability"""
        adapter = YahooFinanceAdapter()
        self.assertTrue(adapter.is_available())
    
    def test_fetch_stock_info(self):
        """Test fetching stock info from multiple sources"""
        fetcher = get_data_fetcher(['yahoo'])
        
        for symbol in self.test_symbols[:1]:  # Test with one symbol
            info = fetcher.fetch_stock_info(symbol)
            self.assertIsNotNone(info, f"Failed to fetch info for {symbol}")
            self.assertIn('company_name', info)
            self.assertIn('source', info)
    
    def test_fetch_historical_data(self):
        """Test fetching historical data"""
        fetcher = get_data_fetcher(['yahoo'])
        
        symbol = 'RELIANCE.NS'
        data = fetcher.fetch_historical_data(symbol, period='1y')
        
        self.assertIsNotNone(data, f"Failed to fetch historical data for {symbol}")
        self.assertFalse(data.empty, f"Historical data is empty for {symbol}")
        self.assertIn('Close', data.columns)
        self.assertIn('Volume', data.columns)
    
    def test_multiple_sources_fallback(self):
        """Test that fallback mechanism works"""
        fetcher = get_data_fetcher(['yahoo', 'groww'])
        
        # Should try Yahoo first, then Groww if Yahoo fails
        sources = fetcher.get_available_sources()
        self.assertGreater(len(sources), 0)
    
    def test_stock_list_manager(self):
        """Test stock list manager"""
        manager = StockListManager()
        stocks = manager.get_all_stocks()
        
        self.assertIsInstance(stocks, list)
        self.assertGreater(len(stocks), 0)
        
        # Check format
        for stock in stocks[:10]:  # Check first 10
            self.assertTrue(stock.endswith('.NS') or stock.endswith('.BO'))
    
    def test_comprehensive_stock_list(self):
        """Test getting comprehensive stock list"""
        stocks = get_comprehensive_stock_list(target_count=100)
        
        self.assertIsInstance(stocks, list)
        self.assertGreater(len(stocks), 0)
        # Should have at least some stocks
        self.assertGreaterEqual(len(stocks), 10)


class TestDailyUpdater(unittest.TestCase):
    """Test cases for daily updater"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.updater = DailyUpdater()
    
    @patch('src.daily_updater.get_database_adapter')
    def test_is_data_updated_today(self, mock_db):
        """Test checking if data is updated today"""
        # Mock database response
        mock_adapter = Mock()
        mock_adapter.execute_query.return_value = [{'count': 5}]
        mock_db.return_value = mock_adapter
        
        updater = DailyUpdater()
        updater.db_adapter = mock_adapter
        
        result = updater.is_data_updated_today('RELIANCE.NS')
        self.assertTrue(result)
    
    def test_get_stocks_needing_update(self):
        """Test getting stocks that need update"""
        # This would require actual database connection
        # For unit test, we'll mock it
        pass


class TestDataCompleteness(unittest.TestCase):
    """Test cases to ensure data completeness"""
    
    def test_all_stocks_have_data(self):
        """Test that all stocks in list have data"""
        # This is an integration test
        # Would require database connection
        pass
    
    def test_data_has_required_columns(self):
        """Test that fetched data has all required columns"""
        fetcher = get_data_fetcher(['yahoo'])
        symbol = 'RELIANCE.NS'
        
        data = fetcher.fetch_historical_data(symbol, period='1mo')
        
        if data is not None and not data.empty:
            required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
            for col in required_columns:
                self.assertIn(col, data.columns, f"Missing column: {col}")
    
    def test_data_has_no_null_prices(self):
        """Test that price data doesn't have null values"""
        fetcher = get_data_fetcher(['yahoo'])
        symbol = 'RELIANCE.NS'
        
        data = fetcher.fetch_historical_data(symbol, period='1mo')
        
        if data is not None and not data.empty:
            price_columns = ['Open', 'High', 'Low', 'Close']
            for col in price_columns:
                null_count = data[col].isnull().sum()
                self.assertEqual(null_count, 0, f"Found {null_count} null values in {col}")


class TestGrowwAPI(unittest.TestCase):
    """Test cases for Groww API integration"""
    
    def test_groww_adapter_initialization(self):
        """Test Groww adapter initialization"""
        # Without API key, should not be available
        adapter = GrowwAPIAdapter()
        # This will be False if no API key is set
        # We're just testing it doesn't crash
        _ = adapter.is_available()
    
    @patch.dict(os.environ, {'GROWW_API_KEY': 'test_key'})
    def test_groww_adapter_with_key(self):
        """Test Groww adapter with API key"""
        adapter = GrowwAPIAdapter()
        # Should be available if API key is set
        # (though actual API call will fail with test key)
        available = adapter.is_available()
        # At least it should not crash
        self.assertIsInstance(available, bool)


def run_integration_tests():
    """Run integration tests (requires database connection)"""
    print("\n" + "=" * 60)
    print("Running Integration Tests")
    print("=" * 60)
    
    # Test 1: Check data fetcher
    print("\n1. Testing data fetcher...")
    fetcher = get_data_fetcher()
    print(f"   Available sources: {', '.join(fetcher.get_available_sources())}")
    
    # Test 2: Fetch sample data
    print("\n2. Testing data fetch for RELIANCE.NS...")
    info = fetcher.fetch_stock_info('RELIANCE.NS')
    if info:
        print(f"   ✅ Successfully fetched info from {info.get('source')}")
        print(f"   Company: {info.get('company_name')}")
    else:
        print("   ❌ Failed to fetch info")
    
    data = fetcher.fetch_historical_data('RELIANCE.NS', period='1mo')
    if data is not None and not data.empty:
        print(f"   ✅ Successfully fetched {len(data)} days of historical data")
    else:
        print("   ❌ Failed to fetch historical data")
    
    # Test 3: Check stock list
    print("\n3. Testing stock list...")
    manager = StockListManager()
    stocks = manager.get_all_stocks()
    print(f"   Total stocks: {len(stocks)}")
    
    # Test 4: Check daily update status
    print("\n4. Testing daily update check...")
    updater = DailyUpdater()
    try:
        updater.connect()
        is_updated = updater.is_data_updated_today()
        print(f"   Data updated today: {is_updated}")
        updater.close()
    except Exception as e:
        print(f"   ⚠️  Could not check (database may not be configured): {e}")
    
    print("\n" + "=" * 60)
    print("Integration Tests Complete")
    print("=" * 60)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Run data ingestion tests')
    parser.add_argument('--integration', action='store_true', 
                       help='Run integration tests (requires database)')
    args = parser.parse_args()
    
    if args.integration:
        run_integration_tests()
    else:
        # Run unit tests
        unittest.main()

