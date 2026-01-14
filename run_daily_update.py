"""
Daily Data Update Script
Runs once per day to update stock data
Prevents duplicate inserts for the same day
"""

import sys
import logging
from src.daily_updater import DailyUpdater

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Run daily data update"""
    updater = DailyUpdater()
    
    try:
        updater.connect()
        
        # Check command line arguments
        force = '--force' in sys.argv
        full = '--full' in sys.argv
        
        if full:
            logger.info("Running FULL historical update (5 years)...")
            updater.update_full_historical_data()
        else:
            logger.info("Running DAILY update (today's data only)...")
            updater.update_daily_data(force_update=force, use_all_stocks=True)
        
        logger.info("✅ Daily update completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Daily update failed: {e}")
        sys.exit(1)
    finally:
        updater.close()


if __name__ == "__main__":
    main()

