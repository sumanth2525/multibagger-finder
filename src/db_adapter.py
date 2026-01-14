"""
Database Adapter for Multibagger Finder
Supports both PostgreSQL and SQL Server with unified interface
"""

import logging
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod
from src.config import get_db_config

logger = logging.getLogger(__name__)


class DatabaseAdapter(ABC):
    """Abstract base class for database adapters"""
    
    @abstractmethod
    def connect(self):
        """Establish database connection"""
        pass
    
    @abstractmethod
    def close(self):
        """Close database connection"""
        pass
    
    @abstractmethod
    def execute_query(self, query: str, params: tuple = None):
        """Execute a query and return results"""
        pass
    
    @abstractmethod
    def execute_many(self, query: str, data: list):
        """Execute bulk insert/update"""
        pass
    
    @abstractmethod
    def get_cursor(self):
        """Get database cursor"""
        pass


class PostgreSQLAdapter(DatabaseAdapter):
    """PostgreSQL database adapter"""
    
    def __init__(self, db_config: dict):
        self.db_config = db_config
        self._connection = None
    
    def connect(self):
        import psycopg2
        try:
            self._connection = psycopg2.connect(**self.db_config)
            logger.info("PostgreSQL connection established")
        except Exception as e:
            logger.error(f"PostgreSQL connection failed: {e}")
            raise
    
    def close(self):
        if self._connection:
            self._connection.close()
            logger.info("PostgreSQL connection closed")
    
    def execute_query(self, query: str, params: tuple = None):
        cursor = self._connection.cursor()
        try:
            cursor.execute(query, params)
            if cursor.description:
                return cursor.fetchall()
            self._connection.commit()
            return None
        except Exception as e:
            self._connection.rollback()
            raise
        finally:
            cursor.close()
    
    def execute_many(self, query: str, data: list):
        from psycopg2.extras import execute_values
        cursor = self._connection.cursor()
        try:
            execute_values(cursor, query, data)
            self._connection.commit()
        except Exception as e:
            self._connection.rollback()
            raise
        finally:
            cursor.close()
    
    def get_cursor(self):
        return self._connection.cursor()
    
    @property
    def connection(self):
        return self._connection


class SQLServerAdapter(DatabaseAdapter):
    """SQL Server database adapter"""
    
    def __init__(self, db_config: dict):
        self.db_config = db_config
        self._connection = None
    
    def connect(self):
        try:
            # Try pyodbc first (more common)
            import pyodbc
            self.driver = 'pyodbc'
            
            # Build connection string
            server = self.db_config.get('server', self.db_config.get('host', 'localhost'))
            database = self.db_config.get('database', 'multibagger_finder')
            trusted_connection = self.db_config.get('trusted_connection', True)
            
            if trusted_connection:
                conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};Trusted_Connection=yes;"
            else:
                user = self.db_config.get('user', 'sa')
                password = self.db_config.get('password', '')
                conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};UID={user};PWD={password};"
            
            self._connection = pyodbc.connect(conn_str, autocommit=False)
            logger.info("SQL Server connection established (pyodbc)")
            
        except ImportError:
            try:
                # Fallback to pymssql
                import pymssql
                self.driver = 'pymssql'
                
                server = self.db_config.get('server', self.db_config.get('host', 'localhost'))
                database = self.db_config.get('database', 'multibagger_finder')
                user = self.db_config.get('user')
                password = self.db_config.get('password')
                
                if user and password:
                    self._connection = pymssql.connect(
                        server=server,
                        database=database,
                        user=user,
                        password=password
                    )
                else:
                    # Windows Authentication
                    self._connection = pymssql.connect(
                        server=server,
                        database=database
                    )
                
                logger.info("SQL Server connection established (pymssql)")
                
            except ImportError:
                raise ImportError("Neither pyodbc nor pymssql is installed. Install one: pip install pyodbc or pip install pymssql")
        except Exception as e:
            logger.error(f"SQL Server connection failed: {e}")
            raise
    
    def close(self):
        if self._connection:
            self._connection.close()
            logger.info("SQL Server connection closed")
    
    def execute_query(self, query: str, params: tuple = None):
        """Execute a query with robust error handling"""
        if not self._connection:
            raise ConnectionError("Database connection not established")
        
        cursor = self._connection.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            if cursor.description:
                columns = [desc[0] for desc in cursor.description]
                rows = cursor.fetchall()
                return [dict(zip(columns, row)) for row in rows]
            
            self._connection.commit()
            return None
        except Exception as e:
            self._connection.rollback()
            logger.error(f"Query execution failed: {str(e)[:200]}")
            raise
        finally:
            cursor.close()
    
    def execute_many(self, query: str, data: list):
        cursor = self._connection.cursor()
        try:
            cursor.executemany(query, data)
            self._connection.commit()
        except Exception as e:
            self._connection.rollback()
            raise
        finally:
            cursor.close()
    
    def get_cursor(self):
        return self._connection.cursor()
    
    @property
    def connection(self):
        return self._connection


def get_database_adapter(db_type: Optional[str] = None) -> DatabaseAdapter:
    """
    Factory function to get appropriate database adapter
    
    Args:
        db_type: 'postgresql' or 'sqlserver'. If None, reads from DB_TYPE env var
    
    Returns:
        DatabaseAdapter instance
    """
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    db_type = db_type or os.getenv('DB_TYPE', 'postgresql').lower()
    db_config = get_db_config()
    
    if db_type == 'sqlserver' or db_type == 'mssql':
        return SQLServerAdapter(db_config)
    else:
        return PostgreSQLAdapter(db_config)

