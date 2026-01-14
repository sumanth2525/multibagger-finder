-- SQL Queries for Multibagger Analysis
-- Production-ready queries for stock screening and analysis

-- ============================================================================
-- 1. FIND PAST MULTIBAGGERS (Historical Performance)
-- ============================================================================

-- Get all multibaggers ranked by CAGR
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
    AND s.is_active = TRUE
ORDER BY cm.cagr_5y DESC;

-- Get 10x multibaggers specifically
SELECT 
    s.symbol,
    s.company_name,
    s.sector,
    cm.cagr_5y,
    cm.return_5y,
    cm.current_price,
    cm.max_drawdown_5y,
    cm.volatility_5y
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
    AND cm.multibagger_10x = TRUE
    AND s.is_active = TRUE
ORDER BY cm.cagr_5y DESC;

-- ============================================================================
-- 2. RANK STOCKS BY CAGR
-- ============================================================================

-- Top stocks by 5-year CAGR
SELECT 
    s.symbol,
    s.company_name,
    s.sector,
    cm.cagr_5y,
    cm.cagr_3y,
    cm.cagr_1y,
    cm.return_5y,
    cm.current_price,
    cm.volatility_5y,
    cm.sharpe_ratio_5y,
    RANK() OVER (ORDER BY cm.cagr_5y DESC) as cagr_rank
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
    AND cm.cagr_5y IS NOT NULL
    AND s.is_active = TRUE
ORDER BY cm.cagr_5y DESC
LIMIT 100;

-- CAGR by sector
SELECT 
    s.sector,
    COUNT(*) as stock_count,
    AVG(cm.cagr_5y) as avg_cagr_5y,
    MAX(cm.cagr_5y) as max_cagr_5y,
    MIN(cm.cagr_5y) as min_cagr_5y
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
    AND cm.cagr_5y IS NOT NULL
    AND s.is_active = TRUE
    AND s.sector IS NOT NULL
GROUP BY s.sector
ORDER BY avg_cagr_5y DESC;

-- ============================================================================
-- 3. SCREEN POTENTIAL FUTURE MULTIBAGGERS
-- ============================================================================

-- Screen stocks with quantitative filters
-- Criteria: High growth, reasonable volatility, good liquidity, low drawdown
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
    cm.price_from_52w_low_pct
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
    AND s.is_active = TRUE
    -- Growth filters
    AND cm.cagr_3y > 15.0  -- Minimum 15% CAGR over 3 years
    AND cm.cagr_1y > 10.0  -- Positive recent momentum
    -- Risk filters
    AND cm.volatility_3y < 50.0  -- Reasonable volatility
    AND cm.max_drawdown_3y > -40.0  -- Not too much drawdown
    -- Liquidity filters
    AND cm.avg_volume_30d > 100000  -- Minimum daily volume
    AND cm.volume_trend > -20.0  -- Volume not declining too much
    -- Quality filters
    AND cm.sharpe_ratio_3y > 0.5  -- Positive risk-adjusted returns
    AND cm.price_from_52w_low_pct < 50.0  -- Not too far from 52w low
ORDER BY cm.cagr_3y DESC, cm.sharpe_ratio_3y DESC;

-- Screen for early-stage multibaggers (1-3 year performance)
SELECT 
    s.symbol,
    s.company_name,
    s.sector,
    cm.return_3y,
    cm.cagr_3y,
    cm.return_1y,
    cm.volatility_3y,
    cm.max_drawdown_3y,
    cm.volume_trend,
    cm.current_price
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
    AND s.is_active = TRUE
    AND cm.return_3y > 100.0  -- At least 2x in 3 years
    AND cm.return_3y < 500.0  -- But not already 5x+
    AND cm.cagr_3y > 20.0
    AND cm.volatility_3y < 60.0
ORDER BY cm.cagr_3y DESC;

-- ============================================================================
-- 4. STOCK DETAIL ANALYSIS
-- ============================================================================

-- Get detailed metrics for a specific stock
SELECT 
    s.symbol,
    s.company_name,
    s.sector,
    s.industry,
    s.market_cap_category,
    cm.*
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.symbol = :symbol
    AND cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics WHERE symbol = :symbol);

-- Get historical price data for a stock
SELECT 
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price,
    volume
FROM daily_prices
WHERE symbol = :symbol
ORDER BY trade_date DESC
LIMIT 252;  -- Last 1 year of trading days

-- Get price performance over different periods
SELECT 
    symbol,
    MAX(CASE WHEN trade_date >= CURRENT_DATE - INTERVAL '1 year' THEN close_price END) as price_1y_ago,
    MAX(CASE WHEN trade_date >= CURRENT_DATE - INTERVAL '3 years' THEN close_price END) as price_3y_ago,
    MAX(CASE WHEN trade_date >= CURRENT_DATE - INTERVAL '5 years' THEN close_price END) as price_5y_ago,
    (SELECT close_price FROM daily_prices 
     WHERE symbol = :symbol 
     ORDER BY trade_date DESC LIMIT 1) as current_price
FROM daily_prices
WHERE symbol = :symbol
GROUP BY symbol;

-- ============================================================================
-- 5. COMPARISON QUERIES
-- ============================================================================

-- Compare multiple stocks side by side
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
    cm.current_price
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
    AND cm.symbol = ANY(:symbols)  -- Array of symbols
    AND s.is_active = TRUE
ORDER BY cm.cagr_5y DESC;

-- Sector comparison
SELECT 
    s.sector,
    COUNT(DISTINCT s.symbol) as total_stocks,
    AVG(cm.cagr_5y) as avg_cagr_5y,
    AVG(cm.volatility_5y) as avg_volatility_5y,
    AVG(cm.sharpe_ratio_5y) as avg_sharpe_5y,
    COUNT(CASE WHEN cm.multibagger_5x = TRUE THEN 1 END) as multibagger_5x_count,
    COUNT(CASE WHEN cm.multibagger_10x = TRUE THEN 1 END) as multibagger_10x_count
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
    AND s.is_active = TRUE
    AND s.sector IS NOT NULL
GROUP BY s.sector
HAVING COUNT(DISTINCT s.symbol) >= 5  -- At least 5 stocks in sector
ORDER BY avg_cagr_5y DESC;

-- ============================================================================
-- 6. ANALYTICS AND INSIGHTS
-- ============================================================================

-- Stocks near 52-week low (potential entry points)
SELECT 
    s.symbol,
    s.company_name,
    s.sector,
    cm.current_price,
    cm.price_52w_low,
    cm.price_from_52w_low_pct,
    cm.cagr_3y,
    cm.volatility_3y
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
    AND s.is_active = TRUE
    AND cm.price_from_52w_low_pct < 10.0  -- Within 10% of 52w low
    AND cm.cagr_3y > 10.0  -- Still showing growth
ORDER BY cm.price_from_52w_low_pct ASC;

-- High momentum stocks (recent strong performance)
SELECT 
    s.symbol,
    s.company_name,
    s.sector,
    cm.return_1y,
    cm.cagr_1y,
    cm.volatility_1y,
    cm.volume_trend,
    cm.current_price
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
    AND s.is_active = TRUE
    AND cm.return_1y > 50.0  -- Strong 1-year return
    AND cm.volume_trend > 0  -- Increasing volume
ORDER BY cm.return_1y DESC
LIMIT 50;

-- Low volatility, high return stocks (quality picks)
SELECT 
    s.symbol,
    s.company_name,
    s.sector,
    cm.cagr_5y,
    cm.volatility_5y,
    cm.sharpe_ratio_5y,
    cm.max_drawdown_5y,
    cm.current_price
FROM computed_metrics cm
JOIN stocks s ON cm.symbol = s.symbol
WHERE cm.calculation_date = (SELECT MAX(calculation_date) FROM computed_metrics)
    AND s.is_active = TRUE
    AND cm.cagr_5y > 20.0  -- High returns
    AND cm.volatility_5y < 30.0  -- Low volatility
    AND cm.sharpe_ratio_5y > 1.0  -- Good risk-adjusted returns
ORDER BY cm.sharpe_ratio_5y DESC;

