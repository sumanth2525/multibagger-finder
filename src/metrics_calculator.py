"""
Metrics Calculator for Stock Performance Analysis
Production-ready with robust error handling and validation
"""

import pandas as pd
import numpy as np
from datetime import datetime, date
import logging
from typing import Dict, Optional, Tuple
import os
from src.config import RISK_FREE_RATE
from src.db_adapter import get_database_adapter, DatabaseAdapter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MetricsCalculator:
    """Calculates financial metrics for stocks with robust error handling"""
    
    def __init__(self, db_adapter: Optional[DatabaseAdapter] = None):
        """Initialize with database adapter"""
        self.db_adapter = db_adapter or get_database_adapter()
    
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
    
    def get_price_data(self, symbol: str, years: int = 5) -> pd.DataFrame:
        """Fetch price data for a symbol with validation"""
        if not symbol or not isinstance(symbol, str):
            logger.error(f"Invalid symbol: {symbol}")
            return pd.DataFrame()
        
        try:
            db_type = os.getenv('DB_TYPE', 'postgresql').lower()
            param_placeholder = '?' if db_type in ['sqlserver', 'mssql'] else '%s'
            
            if db_type == 'sqlserver' or db_type == 'mssql':
                query = f"""
                    SELECT trade_date, close_price, volume
                    FROM daily_prices
                    WHERE symbol = {param_placeholder}
                        AND trade_date >= DATEADD(YEAR, -{param_placeholder}, GETDATE())
                    ORDER BY trade_date ASC
                """
            else:
                query = f"""
                    SELECT trade_date, close_price, volume
                    FROM daily_prices
                    WHERE symbol = {param_placeholder}
                        AND trade_date >= CURRENT_DATE - INTERVAL '{param_placeholder} years'
                    ORDER BY trade_date ASC
                """
            
            rows = self.db_adapter.execute_query(query, (symbol, years))
            
            if not rows:
                logger.warning(f"No price data found for {symbol}")
                return pd.DataFrame()
            
            df = pd.DataFrame(rows)
            if 'trade_date' not in df.columns or 'close_price' not in df.columns:
                logger.error(f"Invalid data structure for {symbol}")
                return pd.DataFrame()
            
            df['trade_date'] = pd.to_datetime(df['trade_date'], errors='coerce')
            df = df.dropna(subset=['trade_date', 'close_price'])
            
            if df.empty:
                logger.warning(f"No valid price data for {symbol}")
                return pd.DataFrame()
            
            df.set_index('trade_date', inplace=True)
            df = df.sort_index()
            
            return df
            
        except Exception as e:
            logger.error(f"Error fetching price data for {symbol}: {e}")
            return pd.DataFrame()
    
    def calculate_returns(self, prices: pd.Series, years: float) -> Optional[float]:
        """Calculate total return percentage with validation"""
        try:
            if prices is None or len(prices) < 2:
                return None
            
            prices_clean = prices.dropna()
            if len(prices_clean) < 2:
                return None
            
            start_price = float(prices_clean.iloc[0])
            end_price = float(prices_clean.iloc[-1])
            
            if start_price <= 0 or end_price <= 0:
                return None
            
            return ((end_price / start_price) - 1) * 100
        except Exception as e:
            logger.warning(f"Error calculating returns: {e}")
            return None
    
    def calculate_cagr(self, prices: pd.Series, years: float) -> Optional[float]:
        """Calculate CAGR with validation"""
        try:
            if prices is None or len(prices) < 2 or years <= 0:
                return None
            
            prices_clean = prices.dropna()
            if len(prices_clean) < 2:
                return None
            
            start_price = float(prices_clean.iloc[0])
            end_price = float(prices_clean.iloc[-1])
            
            if start_price <= 0 or end_price <= 0:
                return None
            
            cagr = ((end_price / start_price) ** (1 / years) - 1) * 100
            
            # Sanity check
            if abs(cagr) > 10000:  # More than 10000% CAGR is likely an error
                logger.warning(f"Suspicious CAGR value: {cagr}%")
                return None
            
            return cagr
        except Exception as e:
            logger.warning(f"Error calculating CAGR: {e}")
            return None
    
    def calculate_volatility(self, prices: pd.Series, years: float) -> Optional[float]:
        """Calculate annualized volatility with validation"""
        try:
            if prices is None or len(prices) < 2:
                return None
            
            prices_clean = prices.dropna()
            if len(prices_clean) < 2:
                return None
            
            returns = prices_clean.pct_change().dropna()
            
            if len(returns) == 0:
                return None
            
            daily_volatility = returns.std()
            if pd.isna(daily_volatility) or daily_volatility <= 0:
                return None
            
            annualized_volatility = float(daily_volatility * np.sqrt(252) * 100)
            
            # Sanity check
            if annualized_volatility > 1000:  # More than 1000% volatility is likely an error
                logger.warning(f"Suspicious volatility value: {annualized_volatility}%")
                return None
            
            return annualized_volatility
        except Exception as e:
            logger.warning(f"Error calculating volatility: {e}")
            return None
    
    def calculate_max_drawdown(self, prices: pd.Series) -> Optional[float]:
        """Calculate maximum drawdown with validation"""
        try:
            if prices is None or len(prices) < 2:
                return None
            
            prices_clean = prices.dropna()
            if len(prices_clean) < 2:
                return None
            
            running_max = prices_clean.expanding().max()
            drawdown = ((prices_clean / running_max) - 1) * 100
            
            max_dd = float(drawdown.min())
            
            # Sanity check
            if max_dd > 0:  # Drawdown should be negative
                logger.warning(f"Positive drawdown value: {max_dd}%")
                return None
            
            return max_dd
        except Exception as e:
            logger.warning(f"Error calculating max drawdown: {e}")
            return None
    
    def calculate_sharpe_ratio(self, prices: pd.Series, years: float, 
                               risk_free_rate: Optional[float] = None) -> Optional[float]:
        """Calculate Sharpe ratio with validation"""
        if risk_free_rate is None:
            risk_free_rate = RISK_FREE_RATE
        
        try:
            if prices is None or len(prices) < 2 or years <= 0:
                return None
            
            prices_clean = prices.dropna()
            if len(prices_clean) < 2:
                return None
            
            total_return = self.calculate_returns(prices_clean, years)
            if total_return is None:
                return None
            
            annualized_return = ((1 + total_return/100) ** (1/years) - 1) * 100
            volatility = self.calculate_volatility(prices_clean, years)
            
            if volatility is None or volatility == 0:
                return None
            
            sharpe = (annualized_return - risk_free_rate) / volatility
            
            # Sanity check
            if abs(sharpe) > 100:  # Unrealistic Sharpe ratio
                logger.warning(f"Suspicious Sharpe ratio: {sharpe}")
                return None
            
            return sharpe
        except Exception as e:
            logger.warning(f"Error calculating Sharpe ratio: {e}")
            return None
    
    def calculate_volume_metrics(self, df: pd.DataFrame) -> Dict:
        """Calculate volume-related metrics with validation"""
        result = {
            'avg_volume_30d': None,
            'avg_volume_90d': None,
            'volume_trend': None
        }
        
        try:
            if df is None or df.empty or 'volume' not in df.columns:
                return result
            
            volumes = df['volume'].dropna()
            if len(volumes) == 0:
                return result
            
            avg_30d = volumes.tail(30).mean() if len(volumes) >= 30 else volumes.mean()
            avg_90d = volumes.tail(90).mean() if len(volumes) >= 90 else volumes.mean()
            
            result['avg_volume_30d'] = int(avg_30d) if not pd.isna(avg_30d) else None
            result['avg_volume_90d'] = int(avg_90d) if not pd.isna(avg_90d) else None
            
            if avg_90d and avg_90d > 0:
                result['volume_trend'] = float(((avg_30d / avg_90d) - 1) * 100) if not pd.isna(avg_30d) else None
            
            return result
        except Exception as e:
            logger.warning(f"Error calculating volume metrics: {e}")
            return result
    
    def classify_multibagger(self, return_5y: Optional[float]) -> Dict[str, any]:
        """Classify stock as multibagger with validation"""
        result = {
            'multibagger_2x': False,
            'multibagger_3x': False,
            'multibagger_5x': False,
            'multibagger_10x': False,
            'multibagger_category': None
        }
        
        if return_5y is None:
            return result
        
        try:
            return_5y = float(return_5y)
            
            result['multibagger_2x'] = return_5y >= 100.0
            result['multibagger_3x'] = return_5y >= 200.0
            result['multibagger_5x'] = return_5y >= 400.0
            result['multibagger_10x'] = return_5y >= 900.0
            
            if result['multibagger_10x']:
                result['multibagger_category'] = '10x'
            elif result['multibagger_5x']:
                result['multibagger_category'] = '5x'
            elif result['multibagger_3x']:
                result['multibagger_category'] = '3x'
            elif result['multibagger_2x']:
                result['multibagger_category'] = '2x'
            
            return result
        except (ValueError, TypeError) as e:
            logger.warning(f"Error classifying multibagger: {e}")
            return result
    
    def calculate_all_metrics(self, symbol: str) -> Optional[Dict]:
        """Calculate all metrics for a stock with comprehensive error handling"""
        if not symbol:
            logger.error("Empty symbol provided")
            return None
        
        try:
            # Get price data for different periods
            df_5y = self.get_price_data(symbol, years=5)
            df_3y = self.get_price_data(symbol, years=3)
            df_1y = self.get_price_data(symbol, years=1)
            
            if df_5y.empty or 'close_price' not in df_5y.columns:
                logger.warning(f"Insufficient data for {symbol}")
                return None
            
            prices_5y = df_5y['close_price']
            prices_3y = df_3y['close_price'] if not df_3y.empty and 'close_price' in df_3y.columns else prices_5y.tail(252*3) if len(prices_5y) >= 252*3 else prices_5y
            prices_1y = df_1y['close_price'] if not df_1y.empty and 'close_price' in df_1y.columns else prices_5y.tail(252) if len(prices_5y) >= 252 else prices_5y
            
            # Current price
            current_price = float(prices_5y.iloc[-1]) if len(prices_5y) > 0 else None
            if current_price is None or current_price <= 0:
                logger.warning(f"Invalid current price for {symbol}")
                return None
            
            # 52-week high/low
            price_52w_high = float(prices_1y.max()) if len(prices_1y) > 0 else current_price
            price_52w_low = float(prices_1y.min()) if len(prices_1y) > 0 else current_price
            
            # Price from 52w high/low percentages
            price_from_52w_high_pct = ((current_price / price_52w_high) - 1) * 100 if price_52w_high > 0 else None
            price_from_52w_low_pct = ((current_price / price_52w_low) - 1) * 100 if price_52w_low > 0 else None
            
            # Returns
            return_1y = self.calculate_returns(prices_1y, 1.0)
            return_3y = self.calculate_returns(prices_3y, 3.0)
            return_5y = self.calculate_returns(prices_5y, 5.0)
            
            # CAGR
            cagr_1y = self.calculate_cagr(prices_1y, 1.0)
            cagr_3y = self.calculate_cagr(prices_3y, 3.0)
            cagr_5y = self.calculate_cagr(prices_5y, 5.0)
            
            # Volatility
            volatility_1y = self.calculate_volatility(prices_1y, 1.0)
            volatility_3y = self.calculate_volatility(prices_3y, 3.0)
            volatility_5y = self.calculate_volatility(prices_5y, 5.0)
            
            # Maximum drawdown
            max_drawdown_1y = self.calculate_max_drawdown(prices_1y)
            max_drawdown_3y = self.calculate_max_drawdown(prices_3y)
            max_drawdown_5y = self.calculate_max_drawdown(prices_5y)
            
            # Sharpe ratio
            sharpe_ratio_3y = self.calculate_sharpe_ratio(prices_3y, 3.0)
            sharpe_ratio_5y = self.calculate_sharpe_ratio(prices_5y, 5.0)
            
            # Volume metrics
            volume_metrics = self.calculate_volume_metrics(df_5y)
            
            # Multibagger classification
            multibagger = self.classify_multibagger(return_5y)
            
            # Compile all metrics
            metrics = {
                'symbol': symbol,
                'calculation_date': date.today(),
                'current_price': current_price,
                'price_52w_high': price_52w_high,
                'price_52w_low': price_52w_low,
                'price_from_52w_high_pct': price_from_52w_high_pct,
                'price_from_52w_low_pct': price_from_52w_low_pct,
                'return_1y': return_1y,
                'return_3y': return_3y,
                'return_5y': return_5y,
                'cagr_1y': cagr_1y,
                'cagr_3y': cagr_3y,
                'cagr_5y': cagr_5y,
                'volatility_1y': volatility_1y,
                'volatility_3y': volatility_3y,
                'volatility_5y': volatility_5y,
                'max_drawdown_1y': max_drawdown_1y,
                'max_drawdown_3y': max_drawdown_3y,
                'max_drawdown_5y': max_drawdown_5y,
                'sharpe_ratio_3y': sharpe_ratio_3y,
                'sharpe_ratio_5y': sharpe_ratio_5y,
                **volume_metrics,
                **multibagger
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating metrics for {symbol}: {e}", exc_info=True)
            return None
    
    def save_metrics(self, metrics: Dict):
        """Save calculated metrics to database with validation"""
        if not metrics or 'symbol' not in metrics:
            logger.error("Invalid metrics dictionary")
            return
        
        try:
            db_type = os.getenv('DB_TYPE', 'postgresql').lower()
            param_placeholder = '?' if db_type in ['sqlserver', 'mssql'] else '%s'
            
            if db_type == 'sqlserver' or db_type == 'mssql':
                # SQL Server MERGE statement
                query = f"""
                    MERGE computed_metrics AS target
                    USING (SELECT {param_placeholder} AS symbol, {param_placeholder} AS calculation_date, 
                                  {param_placeholder} AS current_price, {param_placeholder} AS price_52w_high, 
                                  {param_placeholder} AS price_52w_low, {param_placeholder} AS price_from_52w_high_pct, 
                                  {param_placeholder} AS price_from_52w_low_pct,
                                  {param_placeholder} AS return_1y, {param_placeholder} AS return_3y, {param_placeholder} AS return_5y,
                                  {param_placeholder} AS cagr_1y, {param_placeholder} AS cagr_3y, {param_placeholder} AS cagr_5y,
                                  {param_placeholder} AS volatility_1y, {param_placeholder} AS volatility_3y, {param_placeholder} AS volatility_5y,
                                  {param_placeholder} AS max_drawdown_1y, {param_placeholder} AS max_drawdown_3y, {param_placeholder} AS max_drawdown_5y,
                                  {param_placeholder} AS avg_volume_30d, {param_placeholder} AS avg_volume_90d, {param_placeholder} AS volume_trend,
                                  {param_placeholder} AS multibagger_2x, {param_placeholder} AS multibagger_3x, {param_placeholder} AS multibagger_5x, {param_placeholder} AS multibagger_10x,
                                  {param_placeholder} AS multibagger_category, {param_placeholder} AS sharpe_ratio_3y, {param_placeholder} AS sharpe_ratio_5y) AS source
                    ON target.symbol = source.symbol AND target.calculation_date = source.calculation_date
                    WHEN MATCHED THEN
                        UPDATE SET
                            current_price = source.current_price,
                            price_52w_high = source.price_52w_high,
                            price_52w_low = source.price_52w_low,
                            price_from_52w_high_pct = source.price_from_52w_high_pct,
                            price_from_52w_low_pct = source.price_from_52w_low_pct,
                            return_1y = source.return_1y,
                            return_3y = source.return_3y,
                            return_5y = source.return_5y,
                            cagr_1y = source.cagr_1y,
                            cagr_3y = source.cagr_3y,
                            cagr_5y = source.cagr_5y,
                            volatility_1y = source.volatility_1y,
                            volatility_3y = source.volatility_3y,
                            volatility_5y = source.volatility_5y,
                            max_drawdown_1y = source.max_drawdown_1y,
                            max_drawdown_3y = source.max_drawdown_3y,
                            max_drawdown_5y = source.max_drawdown_5y,
                            avg_volume_30d = source.avg_volume_30d,
                            avg_volume_90d = source.avg_volume_90d,
                            volume_trend = source.volume_trend,
                            multibagger_2x = source.multibagger_2x,
                            multibagger_3x = source.multibagger_3x,
                            multibagger_5x = source.multibagger_5x,
                            multibagger_10x = source.multibagger_10x,
                            multibagger_category = source.multibagger_category,
                            sharpe_ratio_3y = source.sharpe_ratio_3y,
                            sharpe_ratio_5y = source.sharpe_ratio_5y,
                            updated_at = GETDATE()
                    WHEN NOT MATCHED THEN
                        INSERT (symbol, calculation_date, current_price, price_52w_high, price_52w_low,
                                price_from_52w_high_pct, price_from_52w_low_pct,
                                return_1y, return_3y, return_5y,
                                cagr_1y, cagr_3y, cagr_5y,
                                volatility_1y, volatility_3y, volatility_5y,
                                max_drawdown_1y, max_drawdown_3y, max_drawdown_5y,
                                avg_volume_30d, avg_volume_90d, volume_trend,
                                multibagger_2x, multibagger_3x, multibagger_5x, multibagger_10x,
                                multibagger_category, sharpe_ratio_3y, sharpe_ratio_5y)
                        VALUES (source.symbol, source.calculation_date, source.current_price, source.price_52w_high, source.price_52w_low,
                                source.price_from_52w_high_pct, source.price_from_52w_low_pct,
                                source.return_1y, source.return_3y, source.return_5y,
                                source.cagr_1y, source.cagr_3y, source.cagr_5y,
                                source.volatility_1y, source.volatility_3y, source.volatility_5y,
                                source.max_drawdown_1y, source.max_drawdown_3y, source.max_drawdown_5y,
                                source.avg_volume_30d, source.avg_volume_90d, source.volume_trend,
                                source.multibagger_2x, source.multibagger_3x, source.multibagger_5x, source.multibagger_10x,
                                source.multibagger_category, source.sharpe_ratio_3y, source.sharpe_ratio_5y);
                """
                params = (
                    metrics['symbol'], metrics['calculation_date'], metrics['current_price'], 
                    metrics['price_52w_high'], metrics['price_52w_low'],
                    metrics['price_from_52w_high_pct'], metrics['price_from_52w_low_pct'],
                    metrics['return_1y'], metrics['return_3y'], metrics['return_5y'],
                    metrics['cagr_1y'], metrics['cagr_3y'], metrics['cagr_5y'],
                    metrics['volatility_1y'], metrics['volatility_3y'], metrics['volatility_5y'],
                    metrics['max_drawdown_1y'], metrics['max_drawdown_3y'], metrics['max_drawdown_5y'],
                    metrics['avg_volume_30d'], metrics['avg_volume_90d'], metrics['volume_trend'],
                    metrics['multibagger_2x'], metrics['multibagger_3x'], metrics['multibagger_5x'], metrics['multibagger_10x'],
                    metrics['multibagger_category'], metrics['sharpe_ratio_3y'], metrics['sharpe_ratio_5y']
                )
                self.db_adapter.execute_query(query, params)
            else:
                # PostgreSQL
                from psycopg2.extras import execute_values
                cursor = self.db_adapter.get_cursor()
                try:
                    execute_values(
                        cursor,
                        """
                        INSERT INTO computed_metrics (
                            symbol, calculation_date, current_price, price_52w_high, price_52w_low,
                            price_from_52w_high_pct, price_from_52w_low_pct,
                            return_1y, return_3y, return_5y,
                            cagr_1y, cagr_3y, cagr_5y,
                            volatility_1y, volatility_3y, volatility_5y,
                            max_drawdown_1y, max_drawdown_3y, max_drawdown_5y,
                            avg_volume_30d, avg_volume_90d, volume_trend,
                            multibagger_2x, multibagger_3x, multibagger_5x, multibagger_10x,
                            multibagger_category, sharpe_ratio_3y, sharpe_ratio_5y
                        )
                        VALUES %s
                        ON CONFLICT (symbol, calculation_date)
                        DO UPDATE SET
                            current_price = EXCLUDED.current_price,
                            price_52w_high = EXCLUDED.price_52w_high,
                            price_52w_low = EXCLUDED.price_52w_low,
                            price_from_52w_high_pct = EXCLUDED.price_from_52w_high_pct,
                            price_from_52w_low_pct = EXCLUDED.price_from_52w_low_pct,
                            return_1y = EXCLUDED.return_1y,
                            return_3y = EXCLUDED.return_3y,
                            return_5y = EXCLUDED.return_5y,
                            cagr_1y = EXCLUDED.cagr_1y,
                            cagr_3y = EXCLUDED.cagr_3y,
                            cagr_5y = EXCLUDED.cagr_5y,
                            volatility_1y = EXCLUDED.volatility_1y,
                            volatility_3y = EXCLUDED.volatility_3y,
                            volatility_5y = EXCLUDED.volatility_5y,
                            max_drawdown_1y = EXCLUDED.max_drawdown_1y,
                            max_drawdown_3y = EXCLUDED.max_drawdown_3y,
                            max_drawdown_5y = EXCLUDED.max_drawdown_5y,
                            avg_volume_30d = EXCLUDED.avg_volume_30d,
                            avg_volume_90d = EXCLUDED.avg_volume_90d,
                            volume_trend = EXCLUDED.volume_trend,
                            multibagger_2x = EXCLUDED.multibagger_2x,
                            multibagger_3x = EXCLUDED.multibagger_3x,
                            multibagger_5x = EXCLUDED.multibagger_5x,
                            multibagger_10x = EXCLUDED.multibagger_10x,
                            multibagger_category = EXCLUDED.multibagger_category,
                            sharpe_ratio_3y = EXCLUDED.sharpe_ratio_3y,
                            sharpe_ratio_5y = EXCLUDED.sharpe_ratio_5y,
                            updated_at = CURRENT_TIMESTAMP
                        """,
                        [(tuple(metrics.values()))]
                    )
                    self.db_adapter.connection.commit()
                finally:
                    cursor.close()
            
            logger.info(f"Saved metrics for {metrics['symbol']}")
            
        except Exception as e:
            logger.error(f"Error saving metrics for {metrics.get('symbol')}: {e}", exc_info=True)
            raise
    
    def calculate_all_stocks(self):
        """Calculate and save metrics for all active stocks with progress tracking"""
        try:
            db_type = os.getenv('DB_TYPE', 'postgresql').lower()
            true_value = '1' if db_type in ['sqlserver', 'mssql'] else 'TRUE'
            query = f"SELECT DISTINCT symbol FROM stocks WHERE is_active = {true_value}"
            
            results = self.db_adapter.execute_query(query)
            symbols = [row['symbol'] if isinstance(row, dict) else row[0] for row in results] if results else []
            
            if not symbols:
                logger.warning("No active stocks found")
                return
            
            logger.info(f"Calculating metrics for {len(symbols)} stocks")
            
            successful = 0
            failed = 0
            
            for i, symbol in enumerate(symbols, 1):
                try:
                    if i % 10 == 0:
                        logger.info(f"Progress: {i}/{len(symbols)} stocks processed")
                    
                    metrics = self.calculate_all_metrics(symbol)
                    if metrics:
                        self.save_metrics(metrics)
                        successful += 1
                    else:
                        failed += 1
                        logger.warning(f"Failed to calculate metrics for {symbol}")
                except Exception as e:
                    failed += 1
                    logger.error(f"Error processing {symbol}: {e}")
                    continue
            
            logger.info(f"Metrics calculation completed: {successful} successful, {failed} failed")
            
        except Exception as e:
            logger.error(f"Error calculating metrics: {e}", exc_info=True)
            raise


def main():
    """Main function for metrics calculation"""
    calculator = MetricsCalculator()
    
    try:
        calculator.connect()
        calculator.calculate_all_stocks()
    except Exception as e:
        logger.error(f"Metrics calculation failed: {e}")
        raise
    finally:
        calculator.close()


if __name__ == "__main__":
    main()
