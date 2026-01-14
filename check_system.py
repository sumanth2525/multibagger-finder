"""
System Diagnostic Script
Checks all prerequisites and identifies issues before running web dashboard
"""

import sys
import os
from pathlib import Path

def check_python():
    """Check Python version"""
    print("=" * 60)
    print("SYSTEM DIAGNOSTICS")
    print("=" * 60)
    print()
    
    print("1. Checking Python...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"   [OK] Python {version.major}.{version.minor}.{version.micro}")
    else:
        print(f"   [ERROR] Python {version.major}.{version.minor}.{version.micro} (Need 3.8+)")
        return False
    return True

def check_dependencies():
    """Check required dependencies"""
    print("\n2. Checking dependencies...")
    missing = []
    
    required = {
        'fastapi': 'FastAPI',
        'uvicorn': 'Uvicorn',
        'pandas': 'Pandas',
        'numpy': 'NumPy',
        'yfinance': 'yfinance',
        'psycopg2': 'psycopg2-binary',
        'pyodbc': 'pyodbc (optional for SQL Server)',
        'requests': 'requests'
    }
    
    for module, name in required.items():
        try:
            __import__(module)
            print(f"   [OK] {name}")
        except ImportError:
            print(f"   [ERROR] {name} - MISSING")
            missing.append(module)
    
    if missing:
        print(f"\n   Install missing: pip install {' '.join(missing)}")
        return False
    return True

def check_files():
    """Check required files exist"""
    print("\n3. Checking project files...")
    files_ok = True
    
    required_files = [
        'src/api/main.py',
        'frontend/index.html',
        'src/data_ingestion.py',
        'src/metrics_calculator.py',
        'src/db_adapter.py',
        'src/config.py',
        '.env'
    ]
    
    for file_path in required_files:
        path = Path(file_path)
        if path.exists():
            print(f"   [OK] {file_path}")
        else:
            print(f"   [ERROR] {file_path} - NOT FOUND")
            files_ok = False
    
    return files_ok

def check_database():
    """Check database connection"""
    print("\n4. Checking database connection...")
    try:
        from src.db_adapter import get_database_adapter
        db = get_database_adapter()
        db.connect()
        
        # Test query
        result = db.execute_query("SELECT 1 as test")
        if result:
            print("   [OK] Database connection successful")
            
            # Check if tables exist
            db_type = os.getenv('DB_TYPE', 'postgresql').lower()
            if db_type in ['sqlserver', 'mssql']:
                query = """
                    SELECT COUNT(*) as count 
                    FROM INFORMATION_SCHEMA.TABLES 
                    WHERE TABLE_NAME IN ('stocks', 'daily_prices', 'computed_metrics')
                """
            else:
                query = """
                    SELECT COUNT(*) as count 
                    FROM information_schema.tables 
                    WHERE table_name IN ('stocks', 'daily_prices', 'computed_metrics')
                """
            
            result = db.execute_query(query)
            table_count = result[0]['count'] if result and isinstance(result[0], dict) else (result[0][0] if result else 0)
            
            if table_count == 3:
                print("   [OK] All tables exist")
            else:
                print(f"   [WARNING] Only {table_count}/3 tables found")
            
            # Check data
            result = db.execute_query("SELECT COUNT(*) as count FROM stocks")
            stock_count = result[0]['count'] if result and isinstance(result[0], dict) else (result[0][0] if result else 0)
            
            if stock_count > 0:
                print(f"   [OK] Database has {stock_count} stocks")
            else:
                print("   [WARNING] Database is empty - run: python run_pipeline.py")
            
            db.close()
            return True
        else:
            print("   [ERROR] Database connection failed")
            return False
    except Exception as e:
        print(f"   [ERROR] Database error: {str(e)[:100]}")
        print("   Check .env file and SQL Server connection")
        return False

def check_ports():
    """Check if ports are available"""
    print("\n5. Checking ports...")
    import socket
    
    ports = {8000: 'API Server', 8080: 'Web Server'}
    ports_ok = True
    
    for port, name in ports.items():
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('localhost', port))
        sock.close()
        
        if result == 0:
            print(f"   [WARNING] Port {port} ({name}) is already in use")
            print(f"      Kill process or change port")
            ports_ok = False
        else:
            print(f"   [OK] Port {port} ({name}) is available")
    
    return ports_ok

def check_env():
    """Check environment configuration"""
    print("\n6. Checking environment configuration...")
    from dotenv import load_dotenv
    load_dotenv()
    
    db_type = os.getenv('DB_TYPE', 'postgresql')
    print(f"   Database Type: {db_type}")
    
    if db_type.lower() in ['sqlserver', 'mssql']:
        server = os.getenv('DB_SERVER', 'Not set')
        database = os.getenv('DB_NAME', 'Not set')
        print(f"   Server: {server}")
        print(f"   Database: {database}")
        trusted = os.getenv('DB_TRUSTED_CONNECTION', 'Not set')
        print(f"   Trusted Connection: {trusted}")
    else:
        host = os.getenv('DB_HOST', 'Not set')
        database = os.getenv('DB_NAME', 'Not set')
        print(f"   Host: {host}")
        print(f"   Database: {database}")
    
    return True

def main():
    """Run all diagnostics"""
    all_ok = True
    
    if not check_python():
        all_ok = False
    
    if not check_dependencies():
        all_ok = False
    
    if not check_files():
        all_ok = False
    
    if not check_env():
        all_ok = False
    
    if not check_database():
        all_ok = False
    
    if not check_ports():
        all_ok = False
    
    print("\n" + "=" * 60)
    if all_ok:
        print("[SUCCESS] ALL CHECKS PASSED - Ready to run web dashboard!")
        print("\nRun: start.bat or python run_web.py")
    else:
        print("[ERROR] SOME ISSUES FOUND - Fix them before running")
        print("\nRun: python check_system.py for details")
    print("=" * 60)

if __name__ == "__main__":
    main()

