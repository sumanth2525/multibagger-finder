"""
FastAPI Backend for Multibagger Finder Dashboard
Production-ready API with robust error handling and validation
"""

from fastapi import FastAPI, HTTPException, Query, Path, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List, Optional, Dict, Any
from datetime import date, datetime
import os
import logging
from pydantic import BaseModel, Field, validator
from contextlib import contextmanager
from src.db_adapter import get_database_adapter, DatabaseAdapter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Multibagger Finder API",
    description="Production API for analyzing Indian stock market data and identifying multibagger stocks",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global database adapter
_db_adapter: Optional[DatabaseAdapter] = None

def get_db_adapter() -> DatabaseAdapter:
    """Get database adapter singleton"""
    global _db_adapter
    if _db_adapter is None:
        _db_adapter = get_database_adapter()
    return _db_adapter

@contextmanager
def db_connection():
    """Context manager for database connections"""
    adapter = get_db_adapter()
    try:
        if not adapter._connection:
            adapter.connect()
        yield adapter
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        raise HTTPException(status_code=503, detail=f"Database unavailable: {str(e)}")
    # Note: We keep connection open for performance, close only on app shutdown

def get_db_type() -> str:
    """Get database type from environment"""
    return os.getenv('DB_TYPE', 'postgresql').lower()

def get_param_placeholder() -> str:
    """Get parameter placeholder based on database type"""
    return '?' if get_db_type() in ['sqlserver', 'mssql'] else '%s'

def get_boolean_value(value: bool) -> str:
    """Get boolean value for SQL based on database type"""
    db_type = get_db_type()
    if db_type in ['sqlserver', 'mssql']:
        return '1' if value else '0'
    return 'TRUE' if value else 'FALSE'

def sanitize_symbol(symbol: str) -> str:
    """Sanitize stock symbol input"""
    if not symbol or not isinstance(symbol, str):
        raise ValueError("Invalid symbol")
    symbol = symbol.strip().upper()
    if not symbol or len(symbol) > 20:
        raise ValueError("Symbol must be 1-20 characters")
    return symbol

# Pydantic Models
class StockResponse(BaseModel):
    symbol: str
    company_name: Optional[str] = None
    sector: Optional[str] = None
    cagr_5y: Optional[float] = None
    cagr_3y: Optional[float] = None
    return_5y: Optional[float] = None
    volatility_5y: Optional[float] = None
    sharpe_ratio_5y: Optional[float] = None
    current_price: Optional[float] = None
    multibagger_category: Optional[str] = None

class PriceDataResponse(BaseModel):
    trade_date: date
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: int

class ScreenerResponse(BaseModel):
    stocks: List[Dict[str, Any]]
    count: int

@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "service": "Multibagger Finder API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "/api/screener": "Stock screener with filters",
            "/api/multibaggers": "Get multibagger stocks",
            "/api/stocks/{symbol}": "Get stock details",
            "/api/stocks/{symbol}/prices": "Get price history",
            "/api/compare": "Compare multiple stocks",
            "/api/sectors": "Sector analysis",
            "/api/rankings": "Top ranked stocks"
        }
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    try:
        adapter = get_db_adapter()
        if not adapter._connection:
            adapter.connect()
        result = adapter.execute_query("SELECT 1 as health")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}

@app.get("/api/screener", response_model=ScreenerResponse)
async def screener(
    min_cagr_3y: Optional[float] = Query(None, ge=0, le=1000, description="Minimum 3-year CAGR (%)"),
    max_volatility: Optional[float] = Query(None, ge=0, le=500, description="Maximum volatility (%)"),
    min_sharpe: Optional[float] = Query(None, ge=-10, le=10, description="Minimum Sharpe ratio"),
    min_volume: Optional[int] = Query(None, ge=0, description="Minimum average volume"),
    max_drawdown: Optional[float] = Query(None, ge=-100, le=0, description="Maximum drawdown (%)"),
    sector: Optional[str] = Query(None, max_length=100, description="Filter by sector"),
    limit: int = Query(100, ge=1, le=500, description="Maximum results")
):
    """Stock screener with quantitative filters"""
    try:
        with db_connection() as db:
            param_placeholder = get_param_placeholder()
            true_value = get_boolean_value(True)
            
            query = f"""
                SELECT 
                    s.symbol,
                    s.company_name,
                    s.sector,
                    cm.cagr_3y,
                    cm.cagr_1y,
                    cm.volatility_3y,
                    cm.max_drawdown_3y,
                    cm.volume_trend,
                    cm.avg_volume_30d,
                    cm.sharpe_ratio_3y,
                    cm.current_price,
                    cm.price_from_52w_low_pct,
                    cm.multibagger_category
                FROM computed_metrics cm
                JOIN stocks s ON cm.symbol = s.symbol
                WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
                    AND s.is_active = {true_value}
            """
            
            conditions = []
            params = []
            
            if min_cagr_3y is not None:
                conditions.append(f"cm.cagr_3y >= {param_placeholder}")
                params.append(min_cagr_3y)
            
            if max_volatility is not None:
                conditions.append(f"cm.volatility_3y <= {param_placeholder}")
                params.append(max_volatility)
            
            if min_sharpe is not None:
                conditions.append(f"cm.sharpe_ratio_3y >= {param_placeholder}")
                params.append(min_sharpe)
            
            if min_volume is not None:
                conditions.append(f"cm.avg_volume_30d >= {param_placeholder}")
                params.append(min_volume)
            
            if max_drawdown is not None:
                conditions.append(f"cm.max_drawdown_3y >= {param_placeholder}")
                params.append(max_drawdown)
            
            if sector:
                sector_clean = sector.strip()[:100]
                conditions.append(f"s.sector = {param_placeholder}")
                params.append(sector_clean)
            
            if conditions:
                query += " AND " + " AND ".join(conditions)
            
            query += f" ORDER BY cm.cagr_3y DESC"
            db_type = get_db_type()
            if db_type in ['sqlserver', 'mssql']:
                query += f" OFFSET 0 ROWS FETCH NEXT {limit} ROWS ONLY"
            else:
                query += f" LIMIT {param_placeholder}"
                params.append(limit)
            
            results = db.execute_query(query, tuple(params) if params else None)
            
            return ScreenerResponse(
                stocks=results if results else [],
                count=len(results) if results else 0
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Screener error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/api/multibaggers")
async def get_multibaggers(
    category: Optional[str] = Query(None, regex="^(2x|3x|5x|10x)$", description="Multibagger category"),
    min_cagr: Optional[float] = Query(None, ge=0, le=1000, description="Minimum CAGR (%)"),
    sector: Optional[str] = Query(None, max_length=100, description="Filter by sector"),
    limit: int = Query(100, ge=1, le=500)
):
    """Get multibagger stocks"""
    try:
        with db_connection() as db:
            param_placeholder = get_param_placeholder()
            true_value = get_boolean_value(True)
            
            query = f"""
                SELECT 
                    s.symbol,
                    s.company_name,
                    s.sector,
                    cm.cagr_5y,
                    cm.return_5y,
                    cm.multibagger_category,
                    cm.current_price,
                    cm.max_drawdown_5y,
                    cm.volatility_5y,
                    cm.sharpe_ratio_5y
                FROM computed_metrics cm
                JOIN stocks s ON cm.symbol = s.symbol
                WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
                    AND cm.multibagger_category IS NOT NULL
                    AND s.is_active = {true_value}
            """
            
            conditions = []
            params = []
            
            if category:
                conditions.append(f"cm.multibagger_category = {param_placeholder}")
                params.append(category)
            
            if min_cagr is not None:
                conditions.append(f"cm.cagr_5y >= {param_placeholder}")
                params.append(min_cagr)
            
            if sector:
                sector_clean = sector.strip()[:100]
                conditions.append(f"s.sector = {param_placeholder}")
                params.append(sector_clean)
            
            if conditions:
                query += " AND " + " AND ".join(conditions)
            
            query += f" ORDER BY cm.cagr_5y DESC"
            db_type = get_db_type()
            if db_type in ['sqlserver', 'mssql']:
                query += f" OFFSET 0 ROWS FETCH NEXT {limit} ROWS ONLY"
            else:
                query += f" LIMIT {param_placeholder}"
                params.append(limit)
            
            results = db.execute_query(query, tuple(params) if params else None)
            
            return {"multibaggers": results if results else [], "count": len(results) if results else 0}
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Multibaggers error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/api/stocks/{symbol}")
async def get_stock_detail(symbol: str = Path(..., description="Stock symbol")):
    """Get detailed information for a specific stock"""
    try:
        symbol = sanitize_symbol(symbol)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    try:
        with db_connection() as db:
            param_placeholder = get_param_placeholder()
            
            query = f"""
                SELECT 
                    s.symbol,
                    s.company_name,
                    s.sector,
                    s.industry,
                    s.market_cap_category,
                    cm.*
                FROM computed_metrics cm
                JOIN stocks s ON cm.symbol = s.symbol
                WHERE cm.symbol = {param_placeholder}
                    AND cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics WHERE symbol = {param_placeholder})
            """
            
            results = db.execute_query(query, (symbol, symbol))
            
            if not results or len(results) == 0:
                raise HTTPException(status_code=404, detail=f"Stock {symbol} not found")
            
            return results[0]
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Stock detail error for {symbol}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/api/stocks/{symbol}/prices")
async def get_stock_prices(
    symbol: str = Path(..., description="Stock symbol"),
    days: int = Query(252, ge=1, le=2000, description="Number of days of price history")
):
    """Get historical price data for a stock"""
    try:
        symbol = sanitize_symbol(symbol)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    try:
        with db_connection() as db:
            param_placeholder = get_param_placeholder()
            db_type = get_db_type()
            
            if db_type in ['sqlserver', 'mssql']:
                query = f"""
                    SELECT TOP ({param_placeholder})
                        trade_date,
                        open_price,
                        high_price,
                        low_price,
                        close_price,
                        volume
                    FROM daily_prices
                    WHERE symbol = {param_placeholder}
                    ORDER BY trade_date DESC
                """
                params = (days, symbol)
            else:
                query = f"""
                    SELECT 
                        trade_date,
                        open_price,
                        high_price,
                        low_price,
                        close_price,
                        volume
                    FROM daily_prices
                    WHERE symbol = {param_placeholder}
                    ORDER BY trade_date DESC
                    LIMIT {param_placeholder}
                """
                params = (symbol, days)
            
            results = db.execute_query(query, params)
            
            if not results:
                raise HTTPException(status_code=404, detail=f"No price data found for {symbol}")
            
            # Reverse to get chronological order
            prices = list(reversed(results))
            
            return {"symbol": symbol, "prices": prices, "count": len(prices)}
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Price data error for {symbol}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/api/compare")
async def compare_stocks(
    symbols: str = Query(..., min_length=1, max_length=500, description="Comma-separated list of stock symbols")
):
    """Compare multiple stocks side by side"""
    try:
        symbol_list = [sanitize_symbol(s.strip()) for s in symbols.split(',')]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid symbol: {str(e)}")
    
    if len(symbol_list) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 stocks can be compared at once")
    
    if len(symbol_list) == 0:
        raise HTTPException(status_code=400, detail="At least one symbol required")
    
    try:
        with db_connection() as db:
            param_placeholder = get_param_placeholder()
            true_value = get_boolean_value(True)
            db_type = get_db_type()
            
            if db_type in ['sqlserver', 'mssql']:
                # SQL Server uses different syntax for IN clause
                placeholders = ','.join([param_placeholder] * len(symbol_list))
                query = f"""
                    SELECT 
                        s.symbol,
                        s.company_name,
                        s.sector,
                        cm.cagr_5y,
                        cm.cagr_3y,
                        cm.return_5y,
                        cm.volatility_5y,
                        cm.max_drawdown_5y,
                        cm.sharpe_ratio_5y,
                        cm.current_price,
                        cm.multibagger_category
                    FROM computed_metrics cm
                    JOIN stocks s ON cm.symbol = s.symbol
                    WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
                        AND cm.symbol IN ({placeholders})
                        AND s.is_active = {true_value}
                    ORDER BY cm.cagr_5y DESC
                """
            else:
                query = f"""
                    SELECT 
                        s.symbol,
                        s.company_name,
                        s.sector,
                        cm.cagr_5y,
                        cm.cagr_3y,
                        cm.return_5y,
                        cm.volatility_5y,
                        cm.max_drawdown_5y,
                        cm.sharpe_ratio_5y,
                        cm.current_price,
                        cm.multibagger_category
                    FROM computed_metrics cm
                    JOIN stocks s ON cm.symbol = s.symbol
                    WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
                        AND cm.symbol = ANY(ARRAY[{','.join([param_placeholder] * len(symbol_list))}])
                        AND s.is_active = {true_value}
                    ORDER BY cm.cagr_5y DESC
                """
            
            results = db.execute_query(query, tuple(symbol_list))
            
            if not results:
                raise HTTPException(status_code=404, detail="No stocks found for comparison")
            
            return {"stocks": results, "count": len(results)}
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Compare error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/api/sectors")
async def get_sector_analysis():
    """Get sector-wise analysis"""
    try:
        with db_connection() as db:
            true_value = get_boolean_value(True)
            true_for_case = '1' if get_db_type() in ['sqlserver', 'mssql'] else 'TRUE'
            
            query = f"""
                SELECT 
                    s.sector,
                    COUNT(DISTINCT s.symbol) as total_stocks,
                    AVG(cm.cagr_5y) as avg_cagr_5y,
                    AVG(cm.volatility_5y) as avg_volatility_5y,
                    AVG(cm.sharpe_ratio_5y) as avg_sharpe_5y,
                    SUM(CASE WHEN cm.multibagger_5x = {true_for_case} THEN 1 ELSE 0 END) as multibagger_5x_count,
                    SUM(CASE WHEN cm.multibagger_10x = {true_for_case} THEN 1 ELSE 0 END) as multibagger_10x_count
                FROM computed_metrics cm
                JOIN stocks s ON cm.symbol = s.symbol
                WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
                    AND s.is_active = {true_value}
                    AND s.sector IS NOT NULL
                GROUP BY s.sector
                HAVING COUNT(DISTINCT s.symbol) >= 3
                ORDER BY avg_cagr_5y DESC
            """
            
            results = db.execute_query(query)
            
            return {"sectors": results if results else [], "count": len(results) if results else 0}
            
    except Exception as e:
        logger.error(f"Sector analysis error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/api/rankings")
async def get_rankings(
    metric: str = Query("cagr_5y", description="Metric to rank by"),
    limit: int = Query(50, ge=1, le=200)
):
    """Get top-ranked stocks by various metrics"""
    valid_metrics = ['cagr_5y', 'cagr_3y', 'sharpe_ratio_5y', 'return_5y', 'volatility_5y']
    
    if metric not in valid_metrics:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid metric '{metric}'. Must be one of: {', '.join(valid_metrics)}"
        )
    
    try:
        with db_connection() as db:
            param_placeholder = get_param_placeholder()
            true_value = get_boolean_value(True)
            db_type = get_db_type()
            
            # Sanitize metric name to prevent SQL injection
            if metric not in valid_metrics:
                raise ValueError("Invalid metric")
            
            sort_order = "DESC" if metric != "volatility_5y" else "ASC"
            
            if db_type in ['sqlserver', 'mssql']:
                query = f"""
                    SELECT 
                        s.symbol,
                        s.company_name,
                        s.sector,
                        cm.cagr_5y,
                        cm.cagr_3y,
                        cm.return_5y,
                        cm.volatility_5y,
                        cm.sharpe_ratio_5y,
                        cm.current_price,
                        cm.multibagger_category,
                        RANK() OVER (ORDER BY cm.{metric} {sort_order}) as rank
                    FROM computed_metrics cm
                    JOIN stocks s ON cm.symbol = s.symbol
                    WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
                        AND cm.{metric} IS NOT NULL
                        AND s.is_active = {true_value}
                    ORDER BY cm.{metric} {sort_order}
                    OFFSET 0 ROWS FETCH NEXT {limit} ROWS ONLY
                """
                params = None
            else:
                query = f"""
                    SELECT 
                        s.symbol,
                        s.company_name,
                        s.sector,
                        cm.cagr_5y,
                        cm.cagr_3y,
                        cm.return_5y,
                        cm.volatility_5y,
                        cm.sharpe_ratio_5y,
                        cm.current_price,
                        cm.multibagger_category,
                        RANK() OVER (ORDER BY cm.{metric} {sort_order} NULLS LAST) as rank
                    FROM computed_metrics cm
                    JOIN stocks s ON cm.symbol = s.symbol
                    WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
                        AND cm.{metric} IS NOT NULL
                        AND s.is_active = {true_value}
                    ORDER BY cm.{metric} {sort_order} NULLS LAST
                    LIMIT {param_placeholder}
                """
                params = (limit,)
            
            results = db.execute_query(query, params)
            
            return {"rankings": results if results else [], "metric": metric, "count": len(results) if results else 0}
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Rankings error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.on_event("shutdown")
async def shutdown_event():
    """Close database connections on shutdown"""
    global _db_adapter
    if _db_adapter:
        try:
            _db_adapter.close()
            logger.info("Database connections closed")
        except Exception as e:
            logger.error(f"Error closing database: {e}")

if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("Multibagger Finder API Server")
    print("=" * 60)
    print("Starting server on http://0.0.0.0:8000")
    print("API Documentation: http://localhost:8000/docs")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
