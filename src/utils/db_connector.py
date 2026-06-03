"""
Database Connector Module
Handles Snowflake database connections
"""

import snowflake.connector
from pathlib import Path
from typing import Optional, List, Dict, Any

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.utils.logger import logger, log_success, log_failure
from config import SNOWFLAKE_CONFIG


class SnowflakeConnector:
    """Handles Snowflake database connections and operations"""
    
    def __init__(self):
        self.connection = None
        self.cursor = None
        logger.info("SnowflakeConnector initialized")
    
    def connect(self) -> bool:
        """Establish connection to Snowflake"""
        try:
            logger.info(f"Connecting to Snowflake account: {SNOWFLAKE_CONFIG['account']}")
            
            self.connection = snowflake.connector.connect(
                account=SNOWFLAKE_CONFIG['account'],
                user=SNOWFLAKE_CONFIG['user'],
                password=SNOWFLAKE_CONFIG['password'],
                warehouse=SNOWFLAKE_CONFIG['warehouse'],
                database=SNOWFLAKE_CONFIG['database'],
                schema=SNOWFLAKE_CONFIG['schema'],
                role=SNOWFLAKE_CONFIG['role']
            )
            
            self.cursor = self.connection.cursor()
            log_success("Connected to Snowflake")
            return True
            
        except Exception as e:
            log_failure(f"Failed to connect to Snowflake: {str(e)}")
            return False
    
    def disconnect(self):
        """Close Snowflake connection"""
        try:
            if self.cursor:
                self.cursor.close()
            if self.connection:
                self.connection.close()
            logger.info("Disconnected from Snowflake")
        except Exception as e:
            logger.warning(f"Error during disconnect: {str(e)}")
    
    def execute_query(self, query: str, params: tuple = None) -> bool:
        """Execute a single query"""
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            return True
        except Exception as e:
            log_failure(f"Query failed: {str(e)}")
            logger.debug(f"Query: {query[:200]}...")
            return False
    
    def execute_script(self, script: str) -> bool:
        """Execute multiple SQL statements from a script"""
        try:
            # Split script into individual statements
            statements = [s.strip() for s in script.split(';') if s.strip()]
            
            for i, stmt in enumerate(statements):
                if stmt and not stmt.startswith('--'):
                    logger.debug(f"Executing statement {i+1}/{len(statements)}")
                    self.cursor.execute(stmt)
            
            log_success(f"Executed {len(statements)} statements")
            return True
            
        except Exception as e:
            log_failure(f"Script execution failed: {str(e)}")
            return False
    
    def execute_file(self, filepath: Path) -> bool:
        """Execute SQL from a file"""
        try:
            logger.info(f"Executing SQL file: {filepath}")
            
            with open(filepath, 'r') as f:
                script = f.read()
            
            return self.execute_script(script)
            
        except FileNotFoundError:
            log_failure(f"SQL file not found: {filepath}")
            return False
        except Exception as e:
            log_failure(f"Failed to execute file: {str(e)}")
            return False
    
    def fetch_all(self, query: str) -> List[Dict[str, Any]]:
        """Execute query and fetch all results as list of dicts"""
        try:
            self.cursor.execute(query)
            columns = [desc[0] for desc in self.cursor.description]
            rows = self.cursor.fetchall()
            
            results = [dict(zip(columns, row)) for row in rows]
            logger.debug(f"Fetched {len(results)} rows")
            return results
            
        except Exception as e:
            log_failure(f"Fetch failed: {str(e)}")
            return []
    
    def fetch_one(self, query: str) -> Optional[Dict[str, Any]]:
        """Execute query and fetch one result"""
        try:
            self.cursor.execute(query)
            columns = [desc[0] for desc in self.cursor.description]
            row = self.cursor.fetchone()
            
            if row:
                return dict(zip(columns, row))
            return None
            
        except Exception as e:
            log_failure(f"Fetch failed: {str(e)}")
            return None
    
    def table_exists(self, table_name: str, schema: str = None) -> bool:
        """Check if a table exists"""
        schema = schema or SNOWFLAKE_CONFIG['schema']
        query = f"""
            SELECT COUNT(*) 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_SCHEMA = '{schema}' 
            AND TABLE_NAME = '{table_name.upper()}'
        """
        result = self.fetch_one(query)
        return result and result.get('COUNT(*)', 0) > 0
    
    def get_row_count(self, table_name: str) -> int:
        """Get row count for a table"""
        try:
            result = self.fetch_one(f"SELECT COUNT(*) as cnt FROM {table_name}")
            return result.get('CNT', 0) if result else 0
        except:
            return 0
    
    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()


def get_snowflake_connection() -> SnowflakeConnector:
    """Get a new Snowflake connector instance"""
    connector = SnowflakeConnector()
    connector.connect()
    return connector


if __name__ == "__main__":
    print("=" * 50)
    print("SNOWFLAKE CONNECTION TEST")
    print("=" * 50)
    
    connector = SnowflakeConnector()
    
    if connector.connect():
        # Test query
        result = connector.fetch_one("SELECT CURRENT_USER() as user, CURRENT_ROLE() as role")
        if result:
            print(f"\nConnected as: {result['USER']}")
            print(f"Role: {result['ROLE']}")
        
        connector.disconnect()
        print("\n" + "=" * 50)
        log_success("Snowflake connection test passed!")
        print("=" * 50)
    else:
        print("\nCheck your .env file for correct Snowflake credentials")