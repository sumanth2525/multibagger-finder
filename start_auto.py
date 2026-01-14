"""
Automated Web Dashboard Startup
Checks prerequisites, starts servers, and opens browser
"""

import sys
import subprocess
import os
from pathlib import Path

def check_python():
    """Check if Python is available"""
    try:
        result = subprocess.run([sys.executable, "--version"], 
                              capture_output=True, text=True)
        print(f"✅ Python: {result.stdout.strip()}")
        return True
    except Exception as e:
        print(f"❌ Python not found: {e}")
        return False

def check_dependencies():
    """Check and install dependencies"""
    try:
        import fastapi
        import uvicorn
        print("✅ Dependencies: OK")
        return True
    except ImportError:
        print("⚠️  Installing dependencies...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
            print("✅ Dependencies installed")
            return True
        except Exception as e:
            print(f"❌ Failed to install dependencies: {e}")
            return False

def check_database():
    """Check database connection"""
    try:
        from src.db_adapter import get_database_adapter
        db = get_database_adapter()
        db.connect()
        
        # Check if data exists
        result = db.execute_query("SELECT COUNT(*) as count FROM stocks")
        count = result[0]['count'] if result and isinstance(result[0], dict) else (result[0][0] if result else 0)
        
        db.close()
        
        if count > 0:
            print(f"✅ Database: Connected ({count} stocks found)")
            return True
        else:
            print("⚠️  Database: Connected but empty")
            response = input("   Populate data now? (y/n): ").lower()
            if response == 'y':
                print("   Running data pipeline...")
                subprocess.run([sys.executable, "run_pipeline.py"])
            return True
    except Exception as e:
        print(f"⚠️  Database: Connection failed ({str(e)})")
        print("   Make sure:")
        print("   1. SQL Server is running")
        print("   2. .env file has correct settings")
        print("   3. Database exists")
        response = input("   Continue anyway? (y/n): ").lower()
        return response == 'y'

def main():
    """Main automated startup"""
    print("=" * 60)
    print("Multibagger Finder - Automated Web Startup")
    print("=" * 60)
    print()
    
    # Step 1: Check Python
    if not check_python():
        print("\n❌ Python check failed. Exiting.")
        sys.exit(1)
    
    # Step 2: Check dependencies
    if not check_dependencies():
        print("\n❌ Dependencies check failed. Exiting.")
        sys.exit(1)
    
    # Step 3: Check database
    if not check_database():
        print("\n⚠️  Database check failed, but continuing...")
    
    print()
    print("=" * 60)
    print("Starting Web Dashboard...")
    print("=" * 60)
    print()
    
    # Step 4: Start web dashboard
    try:
        from run_web import main as run_web_main
        run_web_main()
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down...")
    except Exception as e:
        print(f"\n❌ Error starting web dashboard: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

