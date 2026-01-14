-- Multibagger Finder Database Schema
-- SQL Server Database Schema for Indian Stock Market Analysis

-- Create database if it doesn't exist (run this separately if needed)
-- CREATE DATABASE multibagger_finder;
-- GO
-- USE multibagger_finder;
-- GO

-- Stocks metadata table
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[stocks]') AND type in (N'U'))
BEGIN
    CREATE TABLE stocks (
        symbol VARCHAR(20) PRIMARY KEY,
        company_name VARCHAR(255) NOT NULL,
        sector VARCHAR(100),
        industry VARCHAR(100),
        market_cap_category VARCHAR(20), -- 'Large', 'Mid', 'Small'
        exchange VARCHAR(10) DEFAULT 'NSE',
        is_active BIT DEFAULT 1,
        created_at DATETIME DEFAULT GETDATE(),
        updated_at DATETIME DEFAULT GETDATE()
    );
END
GO

-- Daily stock prices table
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[daily_prices]') AND type in (N'U'))
BEGIN
    CREATE TABLE daily_prices (
        id INT IDENTITY(1,1) PRIMARY KEY,
        symbol VARCHAR(20) NOT NULL,
        trade_date DATE NOT NULL,
        open_price DECIMAL(12, 2) NOT NULL,
        high_price DECIMAL(12, 2) NOT NULL,
        low_price DECIMAL(12, 2) NOT NULL,
        close_price DECIMAL(12, 2) NOT NULL,
        adjusted_close DECIMAL(12, 2),
        volume BIGINT NOT NULL,
        created_at DATETIME DEFAULT GETDATE(),
        CONSTRAINT UQ_daily_prices_symbol_date UNIQUE(symbol, trade_date),
        CONSTRAINT FK_daily_prices_symbol FOREIGN KEY (symbol) REFERENCES stocks(symbol) ON DELETE CASCADE
    );
END
GO

-- Computed metrics table for performance analytics
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[computed_metrics]') AND type in (N'U'))
BEGIN
    CREATE TABLE computed_metrics (
        id INT IDENTITY(1,1) PRIMARY KEY,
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
        multibagger_2x BIT DEFAULT 0,
        multibagger_3x BIT DEFAULT 0,
        multibagger_5x BIT DEFAULT 0,
        multibagger_10x BIT DEFAULT 0,
        multibagger_category VARCHAR(10), -- '2x', '3x', '5x', '10x', NULL
        
        -- Risk-adjusted returns
        sharpe_ratio_3y DECIMAL(8, 4),
        sharpe_ratio_5y DECIMAL(8, 4),
        
        -- Additional metrics
        beta DECIMAL(8, 4), -- Beta vs Nifty 50
        rsi_14 DECIMAL(6, 2), -- Relative Strength Index
        
        created_at DATETIME DEFAULT GETDATE(),
        updated_at DATETIME DEFAULT GETDATE(),
        
        CONSTRAINT UQ_computed_metrics_symbol_date UNIQUE(symbol, calculation_date),
        CONSTRAINT FK_computed_metrics_symbol FOREIGN KEY (symbol) REFERENCES stocks(symbol) ON DELETE CASCADE
    );
END
GO

-- Indexes for performance optimization
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_daily_prices_symbol_date' AND object_id = OBJECT_ID('daily_prices'))
    CREATE INDEX idx_daily_prices_symbol_date ON daily_prices(symbol, trade_date DESC);
GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_daily_prices_date' AND object_id = OBJECT_ID('daily_prices'))
    CREATE INDEX idx_daily_prices_date ON daily_prices(trade_date DESC);
GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_computed_metrics_symbol' AND object_id = OBJECT_ID('computed_metrics'))
    CREATE INDEX idx_computed_metrics_symbol ON computed_metrics(symbol);
GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_computed_metrics_date' AND object_id = OBJECT_ID('computed_metrics'))
    CREATE INDEX idx_computed_metrics_date ON computed_metrics(calculation_date DESC);
GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_computed_metrics_multibagger' AND object_id = OBJECT_ID('computed_metrics'))
    CREATE INDEX idx_computed_metrics_multibagger ON computed_metrics(multibagger_category);
GO

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_computed_metrics_cagr' AND object_id = OBJECT_ID('computed_metrics'))
    CREATE INDEX idx_computed_metrics_cagr ON computed_metrics(cagr_5y DESC);
GO

-- Trigger to update updated_at timestamp for stocks
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_update_stocks_updated_at')
    DROP TRIGGER trg_update_stocks_updated_at;
GO

CREATE TRIGGER trg_update_stocks_updated_at
ON stocks
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE stocks
    SET updated_at = GETDATE()
    FROM stocks s
    INNER JOIN inserted i ON s.symbol = i.symbol;
END;
GO

-- Trigger to update updated_at timestamp for computed_metrics
IF EXISTS (SELECT * FROM sys.triggers WHERE name = 'trg_update_computed_metrics_updated_at')
    DROP TRIGGER trg_update_computed_metrics_updated_at;
GO

CREATE TRIGGER trg_update_computed_metrics_updated_at
ON computed_metrics
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    UPDATE computed_metrics
    SET updated_at = GETDATE()
    FROM computed_metrics cm
    INNER JOIN inserted i ON cm.symbol = i.symbol AND cm.calculation_date = i.calculation_date;
END;
GO

