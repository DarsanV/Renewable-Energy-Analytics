-- ============================================================
-- RENEWABLE ENERGY ANALYTICS - SNOWFLAKE DDL
-- Star Schema Design
-- ============================================================

-- Step 1: Create Database
CREATE DATABASE IF NOT EXISTS RENEWABLE_ENERGY_DB;
USE DATABASE RENEWABLE_ENERGY_DB;

-- Step 2: Create Schemas
CREATE SCHEMA IF NOT EXISTS STAGING;    -- For raw data loading
CREATE SCHEMA IF NOT EXISTS ANALYTICS;  -- For star schema tables

-- Step 3: Create Warehouse (if not exists)
CREATE WAREHOUSE IF NOT EXISTS COMPUTE_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE;

USE WAREHOUSE COMPUTE_WH;
USE SCHEMA ANALYTICS;

-- ============================================================
-- DIMENSION TABLES
-- ============================================================

-- Dimension: Location
CREATE OR REPLACE TABLE dim_location (
    location_key INT AUTOINCREMENT PRIMARY KEY,
    region VARCHAR(50) NOT NULL,
    country VARCHAR(50) NOT NULL,
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    UNIQUE (region, country)
);

-- Dimension: Energy Source
CREATE OR REPLACE TABLE dim_energy_source (
    energy_key INT AUTOINCREMENT PRIMARY KEY,
    energy_source VARCHAR(50) NOT NULL UNIQUE,
    energy_category VARCHAR(50),
    is_renewable BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Dimension: Household
CREATE OR REPLACE TABLE dim_household (
    household_key INT AUTOINCREMENT PRIMARY KEY,
    household_id VARCHAR(20) NOT NULL UNIQUE,
    household_size INT,
    income_level VARCHAR(20),
    urban_rural VARCHAR(20),
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Dimension: Date
CREATE OR REPLACE TABLE dim_date (
    date_key INT PRIMARY KEY,
    year INT NOT NULL,
    adoption_year INT,
    years_since_adoption INT,
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ============================================================
-- FACT TABLE
-- ============================================================

CREATE OR REPLACE TABLE fact_energy_usage (
    usage_key INT AUTOINCREMENT PRIMARY KEY,
    
    -- Foreign Keys
    household_key INT NOT NULL,
    location_key INT NOT NULL,
    energy_key INT NOT NULL,
    date_key INT NOT NULL,
    
    -- Measures
    monthly_usage_kwh DECIMAL(10,2),
    cost_savings_usd DECIMAL(10,2),
    subsidy_received VARCHAR(10),
    
    -- Metadata
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    
    -- Foreign Key Constraints
    FOREIGN KEY (household_key) REFERENCES dim_household(household_key),
    FOREIGN KEY (location_key) REFERENCES dim_location(location_key),
    FOREIGN KEY (energy_key) REFERENCES dim_energy_source(energy_key),
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key)
);

-- ============================================================
-- STAGING TABLE (for raw data load)
-- ============================================================

USE SCHEMA STAGING;

CREATE OR REPLACE TABLE stg_energy_usage (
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
);

-- ============================================================
-- VERIFICATION
-- ============================================================

-- Show all tables created
SHOW TABLES IN DATABASE RENEWABLE_ENERGY_DB;

SELECT 'Schema created successfully!' AS status;