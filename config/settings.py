"""
Application Settings & Configuration
Centralized configuration management for the ETL pipeline
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ======================
# PROJECT PATHS
# ======================
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
STAGING_DATA_DIR = DATA_DIR / "staging"
ARCHIVE_DATA_DIR = DATA_DIR / "archive"
LOGS_DIR = PROJECT_ROOT / "logs"
SQL_DIR = PROJECT_ROOT / "sql"

# ======================
# FILE NAMES
# ======================
RAW_FILE_NAME = "renewable_energy_usage.csv"
CLEANED_FILE_NAME = "renewable_energy_cleaned.csv"

# ======================
# AWS CONFIGURATION
# ======================
AWS_CONFIG = {
    "aws_access_key_id": os.getenv("AWS_ACCESS_KEY_ID"),
    "aws_secret_access_key": os.getenv("AWS_SECRET_ACCESS_KEY"),
    "region_name": os.getenv("AWS_REGION", "us-east-1"),
}

S3_BUCKET = os.getenv("S3_BUCKET_NAME", "renewable-energy-analytics")

S3_PATHS = {
    "raw": "raw/",
    "processed": "processed/",
    "archive": "archive/",
}

# ======================
# SNOWFLAKE CONFIGURATION
# ======================
SNOWFLAKE_CONFIG = {
    "account": os.getenv("SNOWFLAKE_ACCOUNT"),
    "user": os.getenv("SNOWFLAKE_USER"),
    "password": os.getenv("SNOWFLAKE_PASSWORD"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
    "database": os.getenv("SNOWFLAKE_DATABASE", "RENEWABLE_ENERGY_DB"),
    "schema": os.getenv("SNOWFLAKE_SCHEMA", "ANALYTICS"),
    "role": os.getenv("SNOWFLAKE_ROLE", "ACCOUNTADMIN"),
}

# ======================
# DATA VALIDATION RULES
# ======================
VALID_ENERGY_SOURCES = ["Solar", "Wind", "Hydro", "Geothermal", "Biomass"]
VALID_INCOME_LEVELS = ["Low", "Middle", "High"]
VALID_URBAN_RURAL = ["Urban", "Rural"]
VALID_SUBSIDY = ["Yes", "No"]
VALID_REGIONS = ["North America", "South America", "Europe", "Asia", "Africa", "Australia"]

YEAR_RANGE = (2015, 2025)
HOUSEHOLD_SIZE_RANGE = (1, 15)

# ======================
# ENVIRONMENT
# ======================
ENV = os.getenv("ENVIRONMENT", "development")
DEBUG = ENV == "development"


def validate_config():
    """Validate that required configuration is present"""
    errors = []
    
    # Check AWS config (optional for local development)
    if ENV == "production":
        if not AWS_CONFIG["aws_access_key_id"]:
            errors.append("AWS_ACCESS_KEY_ID not set")
        if not AWS_CONFIG["aws_secret_access_key"]:
            errors.append("AWS_SECRET_ACCESS_KEY not set")
    
    # Check Snowflake config
    if not SNOWFLAKE_CONFIG["account"]:
        errors.append("SNOWFLAKE_ACCOUNT not set")
    if not SNOWFLAKE_CONFIG["user"]:
        errors.append("SNOWFLAKE_USER not set")
    if not SNOWFLAKE_CONFIG["password"]:
        errors.append("SNOWFLAKE_PASSWORD not set")
    
    if errors:
        print("⚠️  Configuration Errors:")
        for error in errors:
            print(f"   - {error}")
        return False
    
    return True


if __name__ == "__main__":
    # Test configuration
    print("=== Configuration Test ===")
    print(f"Project Root: {PROJECT_ROOT}")
    print(f"Environment: {ENV}")
    print(f"Debug Mode: {DEBUG}")
    print(f"\nPaths:")
    print(f"  Raw Data: {RAW_DATA_DIR}")
    print(f"  Processed Data: {PROCESSED_DATA_DIR}")
    print(f"\nValidating config...")
    validate_config()