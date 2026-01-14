"""
Multiple Data Source Adapters for Stock Data
Supports Yahoo Finance, Alpha Vantage, and other APIs with fallback mechanism
"""

import logging
from abc import ABC, abstractmethod
from typing import Optional, Dict, List
from datetime import datetime, timedelta
import time

logger = logging.getLogger(__name__)


class DataSourceAdapter(ABC):
    """Abstract base class for data source adapters"""
    
    @abstractmethod
    def fetch_stock_info(self, symbol: str) -> Optional[Dict]:
        """Fetch stock metadata (company name, sector, etc.)"""
        pass
    
    @abstractmethod
    def fetch_historical_data(self, symbol: str, period: str = "5y") -> Optional:
        """Fetch historical price data"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if this data source is available"""
        pass


class YahooFinanceAdapter(DataSourceAdapter):
    """Yahoo Finance data source (free, no API key required)"""
    
    def __init__(self):
        self.name = "Yahoo Finance"
        self.requires_api_key = False
        self.rate_limit = 0.5  # seconds between requests
    
    def is_available(self) -> bool:
        """Check if yfinance is available"""
        try:
            import yfinance as yf
            return True
        except ImportError:
            return False
    
    def fetch_stock_info(self, symbol: str) -> Optional[Dict]:
        """Fetch stock metadata from Yahoo Finance"""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            return {
                'company_name': info.get('longName', symbol.replace('.NS', '')),
                'sector': info.get('sector'),
                'industry': info.get('industry'),
                'market_cap': info.get('marketCap'),
                'source': self.name
            }
        except Exception as e:
            logger.error(f"Yahoo Finance error for {symbol}: {e}")
            return None
    
    def fetch_historical_data(self, symbol: str, period: str = "5y"):
        """Fetch historical price data from Yahoo Finance"""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period)
            return hist if not hist.empty else None
        except Exception as e:
            logger.error(f"Yahoo Finance historical data error for {symbol}: {e}")
            return None


class AlphaVantageAdapter(DataSourceAdapter):
    """Alpha Vantage API adapter (requires API key)"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.name = "Alpha Vantage"
        self.requires_api_key = True
        self.api_key = api_key or self._get_api_key()
        self.rate_limit = 12.0  # Alpha Vantage free tier: 5 calls/minute
    
    def _get_api_key(self) -> Optional[str]:
        """Get API key from environment"""
        import os
        return os.getenv('ALPHA_VANTAGE_API_KEY')
    
    def is_available(self) -> bool:
        """Check if Alpha Vantage is available and configured"""
        if not self.api_key:
            return False
        try:
            import requests
            return True
        except ImportError:
            return False
    
    def fetch_stock_info(self, symbol: str) -> Optional[Dict]:
        """Fetch stock metadata from Alpha Vantage"""
        if not self.api_key:
            return None
        
        try:
            import requests
            # Note: Alpha Vantage doesn't have NSE directly, would need symbol conversion
            # This is a placeholder structure
            url = f"https://www.alphavantage.co/query"
            params = {
                'function': 'OVERVIEW',
                'symbol': symbol.replace('.NS', ''),  # Remove .NS for Alpha Vantage
                'apikey': self.api_key
            }
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if 'Error Message' in data or 'Note' in data:
                return None
            
            return {
                'company_name': data.get('Name', ''),
                'sector': data.get('Sector', ''),
                'industry': data.get('Industry', ''),
                'market_cap': data.get('MarketCapitalization'),
                'source': self.name
            }
        except Exception as e:
            logger.error(f"Alpha Vantage error for {symbol}: {e}")
            return None
    
    def fetch_historical_data(self, symbol: str, period: str = "5y"):
        """Fetch historical data from Alpha Vantage"""
        if not self.api_key:
            return None
        
        try:
            import requests
            import pandas as pd
            
            # Map period to Alpha Vantage output size
            output_size = 'full' if period in ['5y', 'max'] else 'compact'
            
            url = f"https://www.alphavantage.co/query"
            params = {
                'function': 'TIME_SERIES_DAILY',
                'symbol': symbol.replace('.NS', ''),
                'outputsize': output_size,
                'apikey': self.api_key
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if 'Error Message' in data or 'Note' in data:
                return None
            
            # Convert to DataFrame format similar to yfinance
            time_series = data.get('Time Series (Daily)', {})
            if not time_series:
                return None
            
            df_data = []
            for date, values in time_series.items():
                df_data.append({
                    'Date': pd.to_datetime(date),
                    'Open': float(values['1. open']),
                    'High': float(values['2. high']),
                    'Low': float(values['3. low']),
                    'Close': float(values['4. close']),
                    'Volume': int(values['5. volume'])
                })
            
            df = pd.DataFrame(df_data)
            df.set_index('Date', inplace=True)
            df.columns = ['Open', 'High', 'Low', 'Close', 'Volume']
            
            return df
        except Exception as e:
            logger.error(f"Alpha Vantage historical data error for {symbol}: {e}")
            return None


class GrowwAPIAdapter(DataSourceAdapter):
    """Groww API adapter for live and historical data (requires API key)"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.name = "Groww API"
        self.requires_api_key = True
        self.api_key = api_key or self._get_api_key()
        self.base_url = "https://api.groww.in/v1"
        self.rate_limit = 1.0  # Be respectful to Groww API
    
    def _get_api_key(self) -> Optional[str]:
        """Get API key from environment"""
        import os
        return os.getenv('GROWW_API_KEY') or os.getenv('GROWW_ACCESS_TOKEN')
    
    def is_available(self) -> bool:
        """Check if Groww API is available and configured"""
        if not self.api_key:
            return False
        try:
            import requests
            return True
        except ImportError:
            return False
    
    def fetch_stock_info(self, symbol: str) -> Optional[Dict]:
        """Fetch stock metadata from Groww API"""
        if not self.api_key:
            return None
        
        try:
            import requests
            
            # Convert symbol format: RELIANCE.NS -> NSE_RELIANCE
            symbol_clean = symbol.replace('.NS', '').replace('.BO', '')
            exchange = 'NSE' if '.NS' in symbol else 'BSE'
            exchange_symbol = f"{exchange}_{symbol_clean}"
            
            url = f"{self.base_url}/live-data/quote"
            params = {
                'exchange': exchange,
                'segment': 'CASH',
                'trading_symbol': symbol_clean
            }
            
            headers = {
                'Accept': 'application/json',
                'Authorization': f'Bearer {self.api_key}',
                'X-API-VERSION': '1.0'
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'SUCCESS':
                    payload = data.get('payload', {})
                    return {
                        'company_name': symbol_clean,  # Groww doesn't provide company name in quote
                        'sector': None,  # Would need separate API call
                        'industry': None,
                        'market_cap': payload.get('market_cap'),
                        'current_price': payload.get('last_price'),
                        'source': self.name
                    }
            return None
        except Exception as e:
            logger.error(f"Groww API error for {symbol}: {e}")
            return None
    
    def fetch_historical_data(self, symbol: str, period: str = "5y"):
        """Fetch historical data from Groww API"""
        # Note: Groww API documentation shows live data endpoints
        # Historical data would need to be fetched from their historical data API
        # This is a placeholder - you may need to adjust based on actual Groww historical API
        if not self.api_key:
            return None
        
        try:
            import requests
            import pandas as pd
            from datetime import datetime, timedelta
            
            # Convert symbol format
            symbol_clean = symbol.replace('.NS', '').replace('.BO', '')
            exchange = 'NSE' if '.NS' in symbol else 'BSE'
            
            # Calculate date range based on period
            end_date = datetime.now()
            if period == '1y':
                start_date = end_date - timedelta(days=365)
            elif period == '3y':
                start_date = end_date - timedelta(days=1095)
            elif period == '5y':
                start_date = end_date - timedelta(days=1825)
            else:
                start_date = end_date - timedelta(days=1825)  # Default 5 years
            
            # Groww historical data API endpoint (adjust based on actual API)
            url = f"{self.base_url}/historical-data/ohlc"
            params = {
                'exchange': exchange,
                'segment': 'CASH',
                'trading_symbol': symbol_clean,
                'from_date': start_date.strftime('%Y-%m-%d'),
                'to_date': end_date.strftime('%Y-%m-%d'),
                'interval': '1d'  # Daily data
            }
            
            headers = {
                'Accept': 'application/json',
                'Authorization': f'Bearer {self.api_key}',
                'X-API-VERSION': '1.0'
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'SUCCESS':
                    payload = data.get('payload', {})
                    # Convert to DataFrame format
                    # Adjust based on actual Groww API response structure
                    df_data = []
                    for record in payload.get('data', []):
                        df_data.append({
                            'Date': pd.to_datetime(record.get('date')),
                            'Open': float(record.get('open', 0)),
                            'High': float(record.get('high', 0)),
                            'Low': float(record.get('low', 0)),
                            'Close': float(record.get('close', 0)),
                            'Volume': int(record.get('volume', 0))
                        })
                    
                    if df_data:
                        df = pd.DataFrame(df_data)
                        df.set_index('Date', inplace=True)
                        df.columns = ['Open', 'High', 'Low', 'Close', 'Volume']
                        return df
            return None
        except Exception as e:
            logger.error(f"Groww API historical data error for {symbol}: {e}")
            return None


class NSEIndiaAdapter(DataSourceAdapter):
    """NSE India official API adapter (free, no API key)"""
    
    def __init__(self):
        self.name = "NSE India"
        self.requires_api_key = False
        self.rate_limit = 1.0  # Be respectful to NSE servers
    
    def is_available(self) -> bool:
        """Check if requests library is available"""
        try:
            import requests
            return True
        except ImportError:
            return False
    
    def fetch_stock_info(self, symbol: str) -> Optional[Dict]:
        """Fetch stock metadata from NSE India"""
        try:
            import requests
            
            # NSE API endpoint (example - may need adjustment)
            symbol_clean = symbol.replace('.NS', '')
            url = f"https://www.nseindia.com/api/quote-equity?symbol={symbol_clean}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                info = data.get('info', {})
                
                return {
                    'company_name': info.get('companyName', ''),
                    'sector': info.get('industry', ''),
                    'industry': info.get('industry', ''),
                    'market_cap': info.get('marketCap', {}).get('value'),
                    'source': self.name
                }
            return None
        except Exception as e:
            logger.error(f"NSE India error for {symbol}: {e}")
            return None
    
    def fetch_historical_data(self, symbol: str, period: str = "5y"):
        """Fetch historical data from NSE India"""
        # NSE historical data API would go here
        # This is a placeholder - NSE API structure may vary
        return None


class MultiSourceDataFetcher:
    """
    Multi-source data fetcher with fallback mechanism
    Tries multiple APIs in order until one succeeds
    """
    
    def __init__(self, sources: Optional[List[DataSourceAdapter]] = None):
        """
        Initialize with data sources
        
        Args:
            sources: List of data source adapters. If None, uses default sources.
        """
        if sources is None:
            sources = self._get_default_sources()
        
        # Filter to only available sources
        self.sources = [s for s in sources if s.is_available()]
        
        if not self.sources:
            raise ValueError("No available data sources found!")
        
        logger.info(f"Initialized with {len(self.sources)} data source(s): {[s.name for s in self.sources]}")
    
    def _get_default_sources(self) -> List[DataSourceAdapter]:
        """Get default list of data sources in priority order"""
        sources = []
        
        # Yahoo Finance (primary - free, no API key)
        yahoo = YahooFinanceAdapter()
        if yahoo.is_available():
            sources.append(yahoo)
        
        # Alpha Vantage (secondary - requires API key)
        alpha = AlphaVantageAdapter()
        if alpha.is_available():
            sources.append(alpha)
        
        # NSE India (tertiary - free, official)
        nse = NSEIndiaAdapter()
        if nse.is_available():
            sources.append(nse)
        
        return sources
    
    def fetch_stock_info(self, symbol: str) -> Optional[Dict]:
        """
        Fetch stock info from multiple sources with fallback
        
        Args:
            symbol: Stock symbol
        
        Returns:
            Stock info dict or None if all sources fail
        """
        for source in self.sources:
            try:
                logger.debug(f"Trying {source.name} for {symbol} info...")
                info = source.fetch_stock_info(symbol)
                if info:
                    logger.info(f"✅ Successfully fetched info from {source.name} for {symbol}")
                    return info
            except Exception as e:
                logger.warning(f"❌ {source.name} failed for {symbol}: {e}")
                continue
        
        logger.error(f"❌ All data sources failed for {symbol} info")
        return None
    
    def fetch_historical_data(self, symbol: str, period: str = "5y"):
        """
        Fetch historical data from multiple sources with fallback
        
        Args:
            symbol: Stock symbol
            period: Data period (1y, 2y, 5y, max)
        
        Returns:
            DataFrame with historical data or None if all sources fail
        """
        for source in self.sources:
            try:
                logger.debug(f"Trying {source.name} for {symbol} historical data...")
                data = source.fetch_historical_data(symbol, period)
                if data is not None and not data.empty:
                    logger.info(f"✅ Successfully fetched historical data from {source.name} for {symbol}")
                    # Respect rate limiting
                    time.sleep(source.rate_limit)
                    return data
            except Exception as e:
                logger.warning(f"❌ {source.name} failed for {symbol}: {e}")
                continue
        
        logger.error(f"❌ All data sources failed for {symbol} historical data")
        return None
    
    def get_available_sources(self) -> List[str]:
        """Get list of available source names"""
        return [s.name for s in self.sources]


# Convenience function
def get_data_fetcher(sources: Optional[List[str]] = None) -> MultiSourceDataFetcher:
    """
    Get a multi-source data fetcher
    
    Args:
        sources: List of source names to use ('yahoo', 'alphavantage', 'nse')
                 If None, uses all available sources
    
    Returns:
        MultiSourceDataFetcher instance
    """
    source_map = {
        'groww': GrowwAPIAdapter,
        'yahoo': YahooFinanceAdapter,
        'alphavantage': AlphaVantageAdapter,
        'nse': NSEIndiaAdapter
    }
    
    if sources:
        adapters = []
        for source_name in sources:
            if source_name.lower() in source_map:
                adapter_class = source_map[source_name.lower()]
                adapter = adapter_class()
                if adapter.is_available():
                    adapters.append(adapter)
        return MultiSourceDataFetcher(adapters)
    else:
        return MultiSourceDataFetcher()

