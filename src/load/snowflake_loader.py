"""
Snowflake Loader Module
Handles loading data into Snowflake star schema
"""

import pandas as pd
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.utils.logger import logger, log_success, log_failure
from src.utils.db_connector import SnowflakeConnector
from config import SNOWFLAKE_CONFIG


class SnowflakeLoader:
    """Loads data into Snowflake dimensional model"""
    
    def __init__(self):
        self.connector = SnowflakeConnector()
        self.connected = False
    
    def connect(self) -> bool:
        self.connected = self.connector.connect()
        return self.connected
    
    def disconnect(self):
        self.connector.disconnect()
        self.connected = False
    
    def setup_schema(self) -> bool:
        """Create database, schemas, and tables"""
        logger.info("Setting up Snowflake schema...")
        
        try:
            # Step 1: Create Database
            self.connector.execute_query("CREATE DATABASE IF NOT EXISTS RENEWABLE_ENERGY_DB")
            self.connector.execute_query("USE DATABASE RENEWABLE_ENERGY_DB")
            logger.debug("Database created")
            
            # Step 2: Create Schemas
            self.connector.execute_query("CREATE SCHEMA IF NOT EXISTS STAGING")
            self.connector.execute_query("CREATE SCHEMA IF NOT EXISTS ANALYTICS")
            logger.debug("Schemas created")
            
            # Step 3: Create Warehouse
            self.connector.execute_query(f"""
                CREATE WAREHOUSE IF NOT EXISTS {SNOWFLAKE_CONFIG['warehouse']}
                WAREHOUSE_SIZE = 'XSMALL'
                AUTO_SUSPEND = 60
                AUTO_RESUME = TRUE
            """)
            self.connector.execute_query(f"USE WAREHOUSE {SNOWFLAKE_CONFIG['warehouse']}")
            logger.debug("Warehouse ready")
            
            # Step 4: Create Dimension Tables
            self.connector.execute_query("USE SCHEMA ANALYTICS")
            
            # dim_location
            self.connector.execute_query("""
                CREATE TABLE IF NOT EXISTS dim_location (
                    location_key INT AUTOINCREMENT PRIMARY KEY,
                    region VARCHAR(50) NOT NULL,
                    country VARCHAR(50) NOT NULL,
                    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
                )
            """)
            logger.debug("Created dim_location")
            
            # dim_energy_source
            self.connector.execute_query("""
                CREATE TABLE IF NOT EXISTS dim_energy_source (
                    energy_key INT AUTOINCREMENT PRIMARY KEY,
                    energy_source VARCHAR(50) NOT NULL,
                    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
                )
            """)
            logger.debug("Created dim_energy_source")
            
            # dim_household
            self.connector.execute_query("""
                CREATE TABLE IF NOT EXISTS dim_household (
                    household_key INT AUTOINCREMENT PRIMARY KEY,
                    household_id VARCHAR(20) NOT NULL,
                    household_size INT,
                    income_level VARCHAR(20),
                    urban_rural VARCHAR(20),
                    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
                )
            """)
            logger.debug("Created dim_household")
            
            # dim_date
            self.connector.execute_query("""
                CREATE TABLE IF NOT EXISTS dim_date (
                    date_key INT AUTOINCREMENT PRIMARY KEY,
                    year INT NOT NULL,
                    adoption_year INT,
                    years_since_adoption INT,
                    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
                )
            """)
            logger.debug("Created dim_date")
            
            # Step 5: Create Fact Table
            self.connector.execute_query("""
                CREATE TABLE IF NOT EXISTS fact_energy_usage (
                    usage_key INT AUTOINCREMENT PRIMARY KEY,
                    household_key INT,
                    location_key INT,
                    energy_key INT,
                    date_key INT,
                    monthly_usage_kwh DECIMAL(10,2),
                    cost_savings_usd DECIMAL(10,2),
                    subsidy_received VARCHAR(10),
                    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
                )
            """)
            logger.debug("Created fact_energy_usage")
            
            # Step 6: Create Staging Table
            self.connector.execute_query("USE SCHEMA STAGING")
            self.connector.execute_query("""
                CREATE TABLE IF NOT EXISTS stg_energy_usage (
                    household_id VARCHAR(20),
                    region VARCHAR(50),
                    country VARCHAR(50),
                    energy_source VARCHAR(50),
                    monthly_usage_kwh DECIMAL(10,2),
                    year INT,
                    household_size INT,
                    income_level VARCHAR(20),
                    urban_rural VARCHAR(20),
                    adoption_year INT,
                    subsidy_received VARCHAR(10),
                    cost_savings_usd DECIMAL(10,2),
                    loaded_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
                )
            """)
            logger.debug("Created stg_energy_usage")
            
            log_success("Schema created successfully")
            return True
            
        except Exception as e:
            log_failure(f"Failed to create schema: {str(e)}")
            return False
    
    def load_staging(self, df: pd.DataFrame) -> bool:
        """Load data into staging table"""
        logger.info(f"Loading {len(df)} records to staging...")
        
        try:
            self.connector.execute_query("USE DATABASE RENEWABLE_ENERGY_DB")
            self.connector.execute_query("USE SCHEMA STAGING")
            self.connector.execute_query("TRUNCATE TABLE IF EXISTS stg_energy_usage")
            
            # Prepare columns
            columns = ['household_id', 'region', 'country', 'energy_source',
                      'monthly_usage_kwh', 'year', 'household_size', 'income_level',
                      'urban_rural', 'adoption_year', 'subsidy_received', 'cost_savings_usd']
            
            # Rename DataFrame columns to lowercase
            df_load = df.copy()
            df_load.columns = [c.lower() for c in df_load.columns]
            
            # Insert in batches
            batch_size = 100
            total_rows = len(df_load)
            
            for i in range(0, total_rows, batch_size):
                batch = df_load.iloc[i:i+batch_size]
                
                for _, row in batch.iterrows():
                    values = []
                    for col in columns:
                        val = row.get(col)
                        if pd.isna(val):
                            values.append(None)
                        else:
                            values.append(val)
                    
                    placeholders = ', '.join(['%s'] * len(columns))
                    query = f"INSERT INTO stg_energy_usage ({', '.join(columns)}) VALUES ({placeholders})"
                    self.connector.execute_query(query, tuple(values))
                
                logger.debug(f"Loaded {min(i+batch_size, total_rows)}/{total_rows} records")
            
            log_success(f"Loaded {total_rows} records to staging")
            return True
            
        except Exception as e:
            log_failure(f"Failed to load staging: {str(e)}")
            return False
    
    def load_dimensions(self) -> bool:
        """Load dimension tables from staging"""
        logger.info("Loading dimension tables...")
        
        try:
            self.connector.execute_query("USE DATABASE RENEWABLE_ENERGY_DB")
            self.connector.execute_query("USE SCHEMA ANALYTICS")
            
            # Clear existing data
            self.connector.execute_query("TRUNCATE TABLE IF EXISTS dim_location")
            self.connector.execute_query("TRUNCATE TABLE IF EXISTS dim_energy_source")
            self.connector.execute_query("TRUNCATE TABLE IF EXISTS dim_household")
            self.connector.execute_query("TRUNCATE TABLE IF EXISTS dim_date")
            
            # Load dim_location
            self.connector.execute_query("""
                INSERT INTO dim_location (region, country)
                SELECT DISTINCT region, country
                FROM STAGING.stg_energy_usage
            """)
            logger.debug("Loaded dim_location")
            
            # Load dim_energy_source
            self.connector.execute_query("""
                INSERT INTO dim_energy_source (energy_source)
                SELECT DISTINCT energy_source
                FROM STAGING.stg_energy_usage
            """)
            logger.debug("Loaded dim_energy_source")
            
            # Load dim_household
            self.connector.execute_query("""
                INSERT INTO dim_household (household_id, household_size, income_level, urban_rural)
                SELECT DISTINCT household_id, household_size, income_level, urban_rural
                FROM STAGING.stg_energy_usage
            """)
            logger.debug("Loaded dim_household")
            
            # Load dim_date
            self.connector.execute_query("""
                INSERT INTO dim_date (year, adoption_year, years_since_adoption)
                SELECT DISTINCT 
                    year, 
                    adoption_year,
                    year - adoption_year as years_since_adoption
                FROM STAGING.stg_energy_usage
            """)
            logger.debug("Loaded dim_date")
            
            log_success("Dimension tables loaded")
            return True
            
        except Exception as e:
            log_failure(f"Failed to load dimensions: {str(e)}")
            return False
    
    def load_fact(self) -> bool:
        """Load fact table from staging and dimensions"""
        logger.info("Loading fact table...")
        
        try:
            self.connector.execute_query("USE DATABASE RENEWABLE_ENERGY_DB")
            self.connector.execute_query("USE SCHEMA ANALYTICS")
            
            # Clear existing data
            self.connector.execute_query("TRUNCATE TABLE IF EXISTS fact_energy_usage")
            
            self.connector.execute_query("""
                INSERT INTO fact_energy_usage (
                    household_key, location_key, energy_key, date_key,
                    monthly_usage_kwh, cost_savings_usd, subsidy_received
                )
                SELECT 
                    h.household_key,
                    l.location_key,
                    e.energy_key,
                    d.date_key,
                    s.monthly_usage_kwh,
                    s.cost_savings_usd,
                    s.subsidy_received
                FROM STAGING.stg_energy_usage s
                JOIN dim_household h ON s.household_id = h.household_id
                JOIN dim_location l ON s.region = l.region AND s.country = l.country
                JOIN dim_energy_source e ON s.energy_source = e.energy_source
                JOIN dim_date d ON s.year = d.year AND s.adoption_year = d.adoption_year
            """)
            
            # Get count
            count = self.connector.get_row_count("fact_energy_usage")
            log_success(f"Fact table loaded with {count} records")
            return True
            
        except Exception as e:
            log_failure(f"Failed to load fact table: {str(e)}")
            return False
    
    def load_all(self, df: pd.DataFrame) -> bool:
        """Run complete load process"""
        logger.info("=" * 50)
        logger.info("SNOWFLAKE LOAD PROCESS")
        logger.info("=" * 50)
        
        if not self.connected:
            if not self.connect():
                return False
        
        if not self.setup_schema():
            return False
        
        if not self.load_staging(df):
            return False
        
        if not self.load_dimensions():
            return False
        
        if not self.load_fact():
            return False
        
        log_success("Snowflake load complete!")
        return True
    
    def get_summary(self) -> dict:
        """Get summary of loaded data"""
        self.connector.execute_query("USE DATABASE RENEWABLE_ENERGY_DB")
        self.connector.execute_query("USE SCHEMA ANALYTICS")
        
        summary = {
            'dim_location': self.connector.get_row_count('dim_location'),
            'dim_energy_source': self.connector.get_row_count('dim_energy_source'),
            'dim_household': self.connector.get_row_count('dim_household'),
            'dim_date': self.connector.get_row_count('dim_date'),
            'fact_energy_usage': self.connector.get_row_count('fact_energy_usage'),
        }
        
        return summary


if __name__ == "__main__":
    from config import PROCESSED_DATA_DIR, CLEANED_FILE_NAME
    
    print("=" * 50)
    print("SNOWFLAKE LOADER TEST")
    print("=" * 50)
    
    filepath = PROCESSED_DATA_DIR / CLEANED_FILE_NAME
    
    if not filepath.exists():
        print(f"File not found: {filepath}")
        print("Run ETL pipeline first: python src/pipelines/etl_main.py --no-s3")
        exit(1)
    
    df = pd.read_csv(filepath)
    print(f"Loaded {len(df)} records from {filepath}")
    
    loader = SnowflakeLoader()
    
    if loader.load_all(df):
        print("\n" + "=" * 50)
        print("LOAD SUMMARY")
        print("=" * 50)
        summary = loader.get_summary()
        for table, count in summary.items():
            print(f"  {table}: {count} rows")
        print("=" * 50)
    
    loader.disconnect()