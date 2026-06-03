"""
Data Cleaner Module
Handles cleaning and standardization of raw energy data
"""

import pandas as pd
import numpy as np
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.utils.logger import logger, log_success, log_failure
from config import (
    VALID_ENERGY_SOURCES,
    VALID_INCOME_LEVELS,
    VALID_URBAN_RURAL,
    VALID_SUBSIDY,
)


class DataCleaner:
    """Cleans and standardizes renewable energy usage data"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.original_count = len(df)
        self.cleaning_report = {}
        logger.info(f"DataCleaner initialized with {self.original_count} records")
    
    def clean_all(self) -> pd.DataFrame:
        """Run all cleaning steps in order"""
        logger.info("Starting data cleaning pipeline...")
        
        self._clean_column_names()
        self._strip_whitespace()
        self._fix_household_income_anomaly()
        self._standardize_categorical()
        self._convert_data_types()
        self._handle_missing_values()
        self._remove_duplicates()
        self._generate_report()
        
        log_success(f"Cleaning complete: {len(self.df)} records retained")
        return self.df
    
    def _clean_column_names(self):
        """Standardize column names"""
        logger.debug("Cleaning column names...")
        self.df.columns = self.df.columns.str.strip()
        
        column_mapping = {
            'Household_ID': 'Household_ID',
            'HouseholdID': 'Household_ID',
            'household_id': 'Household_ID',
            'Monthly_Usage_kWh': 'Monthly_Usage_kWh',
            'Monthly_Usage_KWh': 'Monthly_Usage_kWh',
            'monthly_usage_kwh': 'Monthly_Usage_kWh',
            'Cost_Savings_USD': 'Cost_Savings_USD',
            'cost_savings_usd': 'Cost_Savings_USD',
            'Energy_Source': 'Energy_Source',
            'energy_source': 'Energy_Source',
            'Income_Level': 'Income_Level',
            'income_level': 'Income_Level',
            'Urban_Rural': 'Urban_Rural',
            'urban_rural': 'Urban_Rural',
            'Subsidy_Received': 'Subsidy_Received',
            'subsidy_received': 'Subsidy_Received',
            'Adoption_Year': 'Adoption_Year',
            'adoption_year': 'Adoption_Year',
            'Household_Size': 'Household_Size',
            'household_size': 'Household_Size',
        }
        self.df.rename(columns=column_mapping, inplace=True)
        logger.debug(f"Columns: {self.df.columns.tolist()}")
    
    def _strip_whitespace(self):
        """Strip whitespace from all string columns"""
        logger.debug("Stripping whitespace from string columns...")
        for col in self.df.select_dtypes(include=['object']).columns:
            self.df[col] = self.df[col].astype(str).str.strip()
    
    def _fix_household_income_anomaly(self):
        """Fix anomaly where Household_Size contains combined values like '5 ow'"""
        logger.debug("Fixing household size / income level anomalies...")
        fixed_count = 0
        
        def fix_row(row):
            nonlocal fixed_count
            hs = str(row['Household_Size'])
            income = str(row['Income_Level'])
            
            if ' ' in hs:
                parts = hs.split()
                fixed_count += 1
                new_hs = int(parts[0]) if parts[0].isdigit() else np.nan
                
                if len(parts) > 1:
                    partial = parts[1].lower()
                    if 'ow' in partial or 'lo' in partial:
                        new_income = 'Low'
                    elif 'id' in partial or 'mi' in partial:
                        new_income = 'Middle'
                    elif 'ig' in partial or 'hi' in partial:
                        new_income = 'High'
                    else:
                        new_income = income
                else:
                    new_income = income
                return pd.Series([new_hs, new_income])
            return pd.Series([hs, income])
        
        self.df[['Household_Size', 'Income_Level']] = self.df.apply(fix_row, axis=1)
        
        if fixed_count > 0:
            logger.info(f"Fixed {fixed_count} household/income anomalies")
        self.cleaning_report['anomalies_fixed'] = fixed_count
    
    def _standardize_categorical(self):
        """Standardize categorical column values"""
        logger.debug("Standardizing categorical values...")
        
        energy_mapping = {
            'solar': 'Solar', 'SOLAR': 'Solar',
            'wind': 'Wind', 'WIND': 'Wind',
            'hydro': 'Hydro', 'HYDRO': 'Hydro',
            'geothermal': 'Geothermal', 'GEOTHERMAL': 'Geothermal',
            'biomass': 'Biomass', 'BIOMASS': 'Biomass',
        }
        self.df['Energy_Source'] = self.df['Energy_Source'].replace(energy_mapping)
        
        income_mapping = {
            'low': 'Low', 'LOW': 'Low', 'l': 'Low',
            'middle': 'Middle', 'MIDDLE': 'Middle', 'mid': 'Middle', 'Mid': 'Middle',
            'high': 'High', 'HIGH': 'High', 'h': 'High',
        }
        self.df['Income_Level'] = self.df['Income_Level'].replace(income_mapping)
        
        urban_mapping = {
            'urban': 'Urban', 'URBAN': 'Urban', 'U': 'Urban',
            'rural': 'Rural', 'RURAL': 'Rural', 'R': 'Rural',
        }
        self.df['Urban_Rural'] = self.df['Urban_Rural'].replace(urban_mapping)
        
        subsidy_mapping = {
            'yes': 'Yes', 'YES': 'Yes', 'Y': 'Yes', 'y': 'Yes', '1': 'Yes',
            'no': 'No', 'NO': 'No', 'N': 'No', 'n': 'No', '0': 'No',
        }
        self.df['Subsidy_Received'] = self.df['Subsidy_Received'].replace(subsidy_mapping)
    
    def _convert_data_types(self):
        """Convert columns to appropriate data types"""
        logger.debug("Converting data types...")
        
        numeric_cols = {
            'Monthly_Usage_kWh': 'float64',
            'Cost_Savings_USD': 'float64',
            'Year': 'Int64',
            'Adoption_Year': 'Int64',
            'Household_Size': 'Int64',
        }
        
        for col, dtype in numeric_cols.items():
            if col in self.df.columns:
                self.df[col] = pd.to_numeric(self.df[col], errors='coerce')
                if dtype == 'Int64':
                    self.df[col] = self.df[col].astype('Int64')
    
    def _handle_missing_values(self):
        """Handle missing values appropriately"""
        logger.debug("Handling missing values...")
        missing_before = self.df.isnull().sum().sum()
        
        numeric_cols = ['Monthly_Usage_kWh', 'Cost_Savings_USD', 'Household_Size']
        for col in numeric_cols:
            if col in self.df.columns:
                median_val = self.df[col].median()
                self.df[col].fillna(median_val, inplace=True)
        
        categorical_cols = ['Income_Level', 'Urban_Rural', 'Subsidy_Received']
        for col in categorical_cols:
            if col in self.df.columns:
                mode_val = self.df[col].mode()
                if len(mode_val) > 0:
                    self.df[col].fillna(mode_val[0], inplace=True)
                else:
                    self.df[col].fillna('Unknown', inplace=True)
        
        missing_after = self.df.isnull().sum().sum()
        self.cleaning_report['missing_values_filled'] = missing_before - missing_after
        logger.info(f"Filled {missing_before - missing_after} missing values")
    
    def _remove_duplicates(self):
        """Remove duplicate records"""
        logger.debug("Removing duplicates...")
        before_count = len(self.df)
        self.df.drop_duplicates(subset=['Household_ID'], keep='first', inplace=True)
        after_count = len(self.df)
        
        duplicates_removed = before_count - after_count
        self.cleaning_report['duplicates_removed'] = duplicates_removed
        if duplicates_removed > 0:
            logger.info(f"Removed {duplicates_removed} duplicate records")
    
    def _generate_report(self):
        """Generate cleaning summary report"""
        self.cleaning_report['original_records'] = self.original_count
        self.cleaning_report['final_records'] = len(self.df)
        self.cleaning_report['records_removed'] = self.original_count - len(self.df)
        
        logger.info("=" * 50)
        logger.info("CLEANING REPORT")
        logger.info("=" * 50)
        for key, value in self.cleaning_report.items():
            logger.info(f"  {key}: {value}")
        logger.info("=" * 50)
    
    def get_report(self) -> dict:
        return self.cleaning_report


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Clean dataframe using DataCleaner class"""
    cleaner = DataCleaner(df)
    return cleaner.clean_all()


if __name__ == "__main__":
    from config import RAW_DATA_DIR, RAW_FILE_NAME
    
    filepath = RAW_DATA_DIR / RAW_FILE_NAME
    
    if filepath.exists():
        logger.info(f"Loading data from {filepath}")
        df = pd.read_csv(filepath)
        
        cleaner = DataCleaner(df)
        df_cleaned = cleaner.clean_all()
        
        print("\n=== Sample of Cleaned Data ===")
        print(df_cleaned.head())
    else:
        logger.warning(f"File not found: {filepath}")
        logger.info("Please place your CSV file in data/raw/ folder")

