"""
Data Ingestion Pipeline for Indian Stock Market Data
Production-ready with robust error handling and retry logic
"""

import yfinance as yf
from datetime import datetime, timedelta
import logging
from typing import List, Optional, Dict
import time
import os
from src.config import get_db_config, DEFAULT_NSE_STOCKS, YAHOO_FINANCE_RATE_LIMIT
from src.db_adapter import get_database_adapter, DatabaseAdapter
from src.data_sources import get_data_fetcher, MultiSourceDataFetcher

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StockDataIngestion:
    """Handles ingestion of stock data from multiple sources to database"""
    
    def __init__(self, db_adapter: Optional[DatabaseAdapter] = None, 
                 data_fetcher: Optional[MultiSourceDataFetcher] = None):
        """
        Initialize with database adapter and data fetcher
        
        Args:
            db_adapter: DatabaseAdapter instance. If None, creates one from config.
            data_fetcher: MultiSourceDataFetcher instance. If None, creates one with default sources.
        """
        self.db_adapter = db_adapter or get_database_adapter()
        
        # Get data sources from environment or use defaults
        sources_env = os.getenv('DATA_SOURCES', '').split(',')
        sources_env = [s.strip() for s in sources_env if s.strip()]
        try:
            self.data_fetcher = data_fetcher or get_data_fetcher(sources_env if sources_env else None)
            logger.info(f"Using data sources: {', '.join(self.data_fetcher.get_available_sources())}")
        except Exception as e:
            logger.error(f"Failed to initialize data fetcher: {e}")
            raise
    
    def connect(self):
        """Establish database connection"""
        try:
            self.db_adapter.connect()
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise
    
    def close(self):
        """Close database connection"""
        try:
            self.db_adapter.close()
        except Exception as e:
            logger.error(f"Error closing database: {e}")
    
    def get_nse_symbols(self) -> List[str]:
        """Get list of popular NSE stock symbols"""
        return DEFAULT_NSE_STOCKS
    
    def insert_stock_metadata(self, symbol: str, company_name: str, 
                              sector: Optional[str] = None, 
                              industry: Optional[str] = None):
        """Insert or update stock metadata with retry logic"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                db_type = os.getenv('DB_TYPE', 'postgresql').lower()
                param_placeholder = '?' if db_type in ['sqlserver', 'mssql'] else '%s'
                
                if db_type == 'sqlserver' or db_type == 'mssql':
                    query = f"""
                        MERGE stocks AS target
                        USING (SELECT {param_placeholder} AS symbol, {param_placeholder} AS company_name, 
                                      {param_placeholder} AS sector, {param_placeholder} AS industry) AS source
                        ON target.symbol = source.symbol
                        WHEN MATCHED THEN
                            UPDATE SET 
                                company_name = source.company_name,
                                sector = COALESCE(source.sector, target.sector),
                                industry = COALESCE(source.industry, target.industry),
                                updated_at = GETDATE()
                        WHEN NOT MATCHED THEN
                            INSERT (symbol, company_name, sector, industry)
                            VALUES (source.symbol, source.company_name, source.sector, source.industry);
                    """
                else:
                    query = f"""
                        INSERT INTO stocks (symbol, company_name, sector, industry)
                        VALUES ({param_placeholder}, {param_placeholder}, {param_placeholder}, {param_placeholder})
                        ON CONFLICT (symbol) 
                        DO UPDATE SET 
                            company_name = EXCLUDED.company_name,
                            sector = COALESCE(EXCLUDED.sector, stocks.sector),
                            industry = COALESCE(EXCLUDED.industry, stocks.industry),
                            updated_at = CURRENT_TIMESTAMP
                    """
                
                self.db_adapter.execute_query(query, (symbol, company_name, sector, industry))
                return
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Retry {attempt + 1}/{max_retries} for {symbol} metadata")
                    time.sleep(1)
                else:
                    logger.error(f"Error inserting stock metadata for {symbol}: {e}")
                    raise
    
    def fetch_stock_data(self, symbol: str, period: str = "5y") -> Optional[Dict]:
        """Fetch stock data from multiple sources with fallback"""
        if not symbol or not isinstance(symbol, str):
            logger.error(f"Invalid symbol: {symbol}")
            return None
        
        symbol = symbol.strip().upper()
        if not symbol.endswith('.NS') and not symbol.endswith('.BO'):
            symbol = f"{symbol}.NS"
        
        try:
            info = self.data_fetcher.fetch_stock_info(symbol)
            
            if not info:
                logger.warning(f"Could not fetch info for {symbol} from any source")
                return None
            
            company_name = info.get('company_name', symbol.replace('.NS', '').replace('.BO', ''))
            sector = info.get('sector')
            industry = info.get('industry')
            
            # Insert metadata
            self.insert_stock_metadata(symbol, company_name, sector, industry)
            
            return {
                'info': info,
                'symbol': symbol
            }
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {e}")
            return None
    
    def insert_price_data(self, symbol: str, price_data):
        """Insert daily price data into database with batch processing"""
        if price_data is None or price_data.empty:
            logger.warning(f"No price data for {symbol}")
            return
        
        try:
            records = []
            for date, row in price_data.iterrows():
                try:
                    records.append((
                        symbol,
                        date.date() if hasattr(date, 'date') else date,
                        float(row.get('Open', 0)),
                        float(row.get('High', 0)),
                        float(row.get('Low', 0)),
                        float(row.get('Close', 0)),
                        float(row.get('Close', 0)),  # Adjusted close
                        int(row.get('Volume', 0)) if 'Volume' in row else 0
                    ))
                except (ValueError, TypeError) as e:
                    logger.warning(f"Skipping invalid row for {symbol} on {date}: {e}")
                    continue
            
            if not records:
                logger.warning(f"No valid records to insert for {symbol}")
                return
            
            db_type = os.getenv('DB_TYPE', 'postgresql').lower()
            param_placeholder = '?' if db_type in ['sqlserver', 'mssql'] else '%s'
            
            if db_type == 'sqlserver' or db_type == 'mssql':
                # SQL Server MERGE statement
                query = f"""
                    MERGE daily_prices AS target
                    USING (SELECT {param_placeholder} AS symbol, {param_placeholder} AS trade_date, 
                                  {param_placeholder} AS open_price, {param_placeholder} AS high_price, 
                                  {param_placeholder} AS low_price, {param_placeholder} AS close_price, 
                                  {param_placeholder} AS adjusted_close, {param_placeholder} AS volume) AS source
                    ON target.symbol = source.symbol AND target.trade_date = source.trade_date
                    WHEN MATCHED THEN
                        UPDATE SET
                            open_price = source.open_price,
                            high_price = source.high_price,
                            low_price = source.low_price,
                            close_price = source.close_price,
                            adjusted_close = source.adjusted_close,
                            volume = source.volume
                    WHEN NOT MATCHED THEN
                        INSERT (symbol, trade_date, open_price, high_price, low_price, close_price, adjusted_close, volume)
                        VALUES (source.symbol, source.trade_date, source.open_price, source.high_price, 
                                source.low_price, source.close_price, source.adjusted_close, source.volume);
                """
                # Execute for each record
                inserted = 0
                for record in records:
                    try:
                        self.db_adapter.execute_query(query, record)
                        inserted += 1
                    except Exception as e:
                        logger.warning(f"Failed to insert record for {symbol}: {e}")
                        continue
            else:
                # PostgreSQL bulk insert
                from psycopg2.extras import execute_values
                cursor = self.db_adapter.get_cursor()
                try:
                    execute_values(
                        cursor,
                        f"""
                        INSERT INTO daily_prices 
                        (symbol, trade_date, open_price, high_price, low_price, close_price, adjusted_close, volume)
                        VALUES %s
                        ON CONFLICT (symbol, trade_date) 
                        DO UPDATE SET
                            open_price = EXCLUDED.open_price,
                            high_price = EXCLUDED.high_price,
                            low_price = EXCLUDED.low_price,
                            close_price = EXCLUDED.close_price,
                            adjusted_close = EXCLUDED.adjusted_close,
                            volume = EXCLUDED.volume
                        """,
                        records
                    )
                    self.db_adapter.connection.commit()
                    inserted = len(records)
                finally:
                    cursor.close()
            
            logger.info(f"Inserted {inserted}/{len(records)} price records for {symbol}")
            
        except Exception as e:
            logger.error(f"Error inserting price data for {symbol}: {e}")
            raise
    
    def ingest_stock(self, symbol: str, period: str = "5y", max_retries: int = 3):
        """Complete ingestion process for a single stock with retry logic"""
        if not symbol:
            logger.error("Empty symbol provided")
            return
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Ingesting data for {symbol} (attempt {attempt + 1}/{max_retries})")
                
                stock_data = self.fetch_stock_data(symbol, period)
                if stock_data is None:
                    if attempt < max_retries - 1:
                        time.sleep(2)
                        continue
                    return
                
                # Fetch historical data
                hist = self.data_fetcher.fetch_historical_data(symbol, period)
                if hist is not None and not hist.empty:
                    self.insert_price_data(symbol, hist)
                    logger.info(f"✅ Successfully ingested {symbol}")
                    return
                else:
                    logger.warning(f"No historical data available for {symbol}")
                    if attempt < max_retries - 1:
                        time.sleep(2)
                        continue
                    
            except Exception as e:
                logger.error(f"Error ingesting {symbol} (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error(f"Failed to ingest {symbol} after {max_retries} attempts")
    
    def ingest_multiple_stocks(self, symbols: List[str], period: str = "5y", 
                              delay: float = 0.5, max_workers: int = 1):
        """
        Ingest data for multiple stocks with rate limiting
        
        Args:
            symbols: List of stock symbols
            period: Historical data period
            delay: Delay between requests (seconds)
            max_workers: Number of parallel workers (1 for sequential)
        """
        total = len(symbols)
        successful = 0
        failed = 0
        
        logger.info(f"Starting ingestion for {total} stocks")
        
        for i, symbol in enumerate(symbols, 1):
            try:
                logger.info(f"Processing {i}/{total}: {symbol}")
                self.ingest_stock(symbol, period)
                successful += 1
                time.sleep(delay or YAHOO_FINANCE_RATE_LIMIT)
            except Exception as e:
                logger.error(f"Failed to process {symbol}: {e}")
                failed += 1
                continue
        
        logger.info(f"Ingestion complete: {successful} successful, {failed} failed out of {total}")
    
    def update_latest_prices(self):
        """Update latest prices for all active stocks"""
        try:
            db_type = os.getenv('DB_TYPE', 'postgresql').lower()
            true_value = '1' if db_type in ['sqlserver', 'mssql'] else 'TRUE'
            query = f"SELECT DISTINCT symbol FROM stocks WHERE is_active = {true_value}"
            
            results = self.db_adapter.execute_query(query)
            symbols = [row['symbol'] if isinstance(row, dict) else row[0] for row in results] if results else []
            
            logger.info(f"Updating latest prices for {len(symbols)} stocks")
            self.ingest_multiple_stocks(symbols, period="1mo", delay=0.3)
        except Exception as e:
            logger.error(f"Error updating latest prices: {e}")
            raise


def main():
    """Main function for data ingestion"""
    ingestion = StockDataIngestion()
    
    try:
        ingestion.connect()
        
        symbols = ingestion.get_nse_symbols()
        logger.info(f"Starting ingestion for {len(symbols)} stocks")
        ingestion.ingest_multiple_stocks(symbols, period="5y", delay=0.5)
        
        logger.info("Data ingestion completed successfully")
        
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        raise
    finally:
        ingestion.close()


if __name__ == "__main__":
    main()
