"""
Quick test script to verify database connection and populate initial data
"""

import sys
from src.db_adapter import get_database_adapter

def test_connection():
    """Test database connection"""
    print("Testing database connection...")
    try:
        db = get_database_adapter()
        db.connect()
        print("✅ Database connection successful!")
        
        # Test query
        result = db.execute_query("SELECT COUNT(*) as count FROM stocks")
        if result:
            count = result[0]['count'] if isinstance(result[0], dict) else result[0][0]
            print(f"✅ Current stocks in database: {count}")
        else:
            print("⚠️  No stocks table found or empty")
        
        db.close()
        return True
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("\nTroubleshooting:")
        print("1. Check your .env file has correct database settings")
        print("2. For SQL Server: Verify server name and database exists")
        print("3. For PostgreSQL: Verify database exists and credentials are correct")
        return False

if __name__ == "__main__":
    if test_connection():
        print("\n✅ Connection test passed!")
        print("You can now run: python run_pipeline.py")
    else:
        sys.exit(1)

