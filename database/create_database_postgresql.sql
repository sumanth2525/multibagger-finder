-- =====================================================
-- Create Database and Tables for Multibagger Finder
-- PostgreSQL Version
-- =====================================================

-- Step 1: Create Database (run this separately if needed)
-- CREATE DATABASE multibagger_finder;
-- \c multibagger_finder;

-- Step 2: Create Stocks table
CREATE TABLE IF NOT EXISTS stocks (
    symbol VARCHAR(20) PRIMARY KEY,
    company_name VARCHAR(255) NOT NULL,
    sector VARCHAR(100),
    industry VARCHAR(100),
    market_cap_category VARCHAR(20), -- 'Large', 'Mid', 'Small'
    exchange VARCHAR(10) DEFAULT 'NSE',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Step 3: Create Daily Prices table
CREATE TABLE IF NOT EXISTS daily_prices (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    trade_date DATE NOT NULL,
    open_price DECIMAL(12, 2) NOT NULL,
    high_price DECIMAL(12, 2) NOT NULL,
    low_price DECIMAL(12, 2) NOT NULL,
    close_price DECIMAL(12, 2) NOT NULL,
    adjusted_close DECIMAL(12, 2),
    volume BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, trade_date),
    FOREIGN KEY (symbol) REFERENCES stocks(symbol) ON DELETE CASCADE
);

-- Step 4: Create Computed Metrics table
CREATE TABLE IF NOT EXISTS computed_metrics (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    calculation_date DATE NOT NULL,
    
    -- Price metrics
    current_price DECIMAL(12, 2),
    price_52w_high DECIMAL(12, 2),
    price_52w_low DECIMAL(12, 2),
    price_from_52w_high_pct DECIMAL(8, 4),
    price_from_52w_low_pct DECIMAL(8, 4),
    
    -- Returns (in percentage)
    return_1y DECIMAL(8, 4),
    return_3y DECIMAL(8, 4),
    return_5y DECIMAL(8, 4),
    
    -- CAGR (Compound Annual Growth Rate)
    cagr_1y DECIMAL(8, 4),
    cagr_3y DECIMAL(8, 4),
    cagr_5y DECIMAL(8, 4),
    
    -- Volatility (annualized standard deviation of returns)
    volatility_1y DECIMAL(8, 4),
    volatility_3y DECIMAL(8, 4),
    volatility_5y DECIMAL(8, 4),
    
    -- Maximum Drawdown
    max_drawdown_1y DECIMAL(8, 4),
    max_drawdown_3y DECIMAL(8, 4),
    max_drawdown_5y DECIMAL(8, 4),
    
    -- Volume metrics
    avg_volume_30d BIGINT,
    avg_volume_90d BIGINT,
    volume_trend DECIMAL(8, 4), -- 30d vs 90d volume change
    
    -- Multibagger classification
    multibagger_2x BOOLEAN DEFAULT FALSE,
    multibagger_3x BOOLEAN DEFAULT FALSE,
    multibagger_5x BOOLEAN DEFAULT FALSE,
    multibagger_10x BOOLEAN DEFAULT FALSE,
    multibagger_category VARCHAR(10), -- '2x', '3x', '5x', '10x', NULL
    
    -- Risk-adjusted returns
    sharpe_ratio_3y DECIMAL(8, 4),
    sharpe_ratio_5y DECIMAL(8, 4),
    
    -- Additional metrics
    beta DECIMAL(8, 4), -- Beta vs Nifty 50
    rsi_14 DECIMAL(6, 2), -- Relative Strength Index
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(symbol, calculation_date),
    FOREIGN KEY (symbol) REFERENCES stocks(symbol) ON DELETE CASCADE
);

-- Step 5: Create Indexes
CREATE INDEX IF NOT EXISTS idx_daily_prices_symbol_date ON daily_prices(symbol, trade_date DESC);
CREATE INDEX IF NOT EXISTS idx_daily_prices_date ON daily_prices(trade_date DESC);
CREATE INDEX IF NOT EXISTS idx_computed_metrics_symbol ON computed_metrics(symbol);
CREATE INDEX IF NOT EXISTS idx_computed_metrics_date ON computed_metrics(calculation_date DESC);
CREATE INDEX IF NOT EXISTS idx_computed_metrics_multibagger ON computed_metrics(multibagger_category);
CREATE INDEX IF NOT EXISTS idx_computed_metrics_cagr ON computed_metrics(cagr_5y DESC);

-- Step 6: Create Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Step 7: Create Triggers for auto-updating updated_at
DROP TRIGGER IF EXISTS update_stocks_updated_at ON stocks;
CREATE TRIGGER update_stocks_updated_at BEFORE UPDATE ON stocks
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

DROP TRIGGER IF EXISTS update_computed_metrics_updated_at ON computed_metrics;
CREATE TRIGGER update_computed_metrics_updated_at BEFORE UPDATE ON computed_metrics
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- Setup Complete!
-- =====================================================
SELECT 'Database and Tables Created Successfully!' AS status;
SELECT 'Tables: stocks, daily_prices, computed_metrics' AS tables_created;

