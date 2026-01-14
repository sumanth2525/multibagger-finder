"""
Database helper for FastAPI endpoints
Provides unified database access using adapter pattern
"""

from src.db_adapter import get_database_adapter
from typing import Optional, List, Dict, Any
import os

# Global database adapter instance
_db_adapter = None

def get_db():
    """Get database adapter instance (singleton pattern)"""
    global _db_adapter
    if _db_adapter is None:
        _db_adapter = get_database_adapter()
        _db_adapter.connect()
    return _db_adapter

def execute_query(query: str, params: Optional[tuple] = None) -> List[Dict]:
    """
    Execute a query and return results as list of dicts
    
    Args:
        query: SQL query string (use ? for parameters)
        params: Tuple of parameters
    
    Returns:
        List of dictionaries (one per row)
    """
    db = get_db()
    
    # Convert PostgreSQL-style parameters to database-agnostic
    db_type = os.getenv('DB_TYPE', 'postgresql').lower()
    
    if db_type in ['sqlserver', 'mssql']:
        # SQL Server uses ? for parameters, but we need to handle boolean differently
        query = query.replace('TRUE', '1').replace('FALSE', '0')
        query = query.replace('%s', '?')  # Convert PostgreSQL %s to SQL Server ?
    
    try:
        results = db.execute_query(query, params)
        
        # Convert results to list of dicts
        if results:
            if isinstance(results[0], dict):
                return results
            else:
                # Convert tuple results to dicts
                return [dict(zip(range(len(row)), row)) for row in results]
        return []
    except Exception as e:
        raise Exception(f"Database query error: {str(e)}")

