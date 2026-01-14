"""
Complete Data Pipeline Runner
Runs both data ingestion and metrics calculation
"""

import sys
import logging
from src.data_ingestion import StockDataIngestion
from src.metrics_calculator import MetricsCalculator

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """Run complete data pipeline"""
    
    logger.info("=" * 60)
    logger.info("Starting Multibagger Finder Data Pipeline")
    logger.info("=" * 60)
    
    # Step 1: Data Ingestion
    logger.info("\n[Step 1/2] Data Ingestion")
    logger.info("-" * 60)
    
    ingestion = StockDataIngestion()
    try:
        ingestion.connect()
        
        # Get symbols to ingest
        symbols = ingestion.get_nse_symbols()
        logger.info(f"Found {len(symbols)} stocks to ingest")
        
        # Ingest historical data
        ingestion.ingest_multiple_stocks(symbols, period="5y", delay=0.5)
        
        logger.info("✅ Data ingestion completed")
        
    except Exception as e:
        logger.error(f"❌ Data ingestion failed: {e}")
        sys.exit(1)
    finally:
        ingestion.close()
    
    # Step 2: Metrics Calculation
    logger.info("\n[Step 2/2] Metrics Calculation")
    logger.info("-" * 60)
    
    calculator = MetricsCalculator()
    try:
        calculator.connect()
        calculator.calculate_all_stocks()
        logger.info("✅ Metrics calculation completed")
        
    except Exception as e:
        logger.error(f"❌ Metrics calculation failed: {e}")
        sys.exit(1)
    finally:
        calculator.close()
    
    logger.info("\n" + "=" * 60)
    logger.info("✅ Pipeline completed successfully!")
    logger.info("=" * 60)
    logger.info("\nNext steps:")
    logger.info("1. Start the API server: cd src/api && python main.py")
    logger.info("2. Open frontend/index.html in your browser")
    logger.info("3. Or serve the frontend: cd frontend && python -m http.server 8080")


if __name__ == "__main__":
    main()

