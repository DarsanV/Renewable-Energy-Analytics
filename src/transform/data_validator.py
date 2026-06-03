"""
Data Validator Module
Validates data quality and business rules
"""

import pandas as pd
from pathlib import Path
from typing import Tuple, List, Dict

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.utils.logger import logger, log_success, log_failure
from config import (
    VALID_ENERGY_SOURCES,
    VALID_INCOME_LEVELS,
    VALID_URBAN_RURAL,
    VALID_SUBSIDY,
    VALID_REGIONS,
    YEAR_RANGE,
    HOUSEHOLD_SIZE_RANGE,
)


class DataValidator:
    """Validates data quality and business rules for energy data"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.validation_results = []
        self.is_valid = True
        logger.info(f"DataValidator initialized with {len(df)} records")
    
    def validate_all(self) -> Tuple[bool, List[Dict]]:
        """Run all validation checks"""
        logger.info("Starting data validation...")
        
        self._validate_required_columns()
        self._validate_household_id()
        self._validate_energy_source()
        self._validate_region()
        self._validate_income_level()
        self._validate_urban_rural()
        self._validate_subsidy_received()
        self._validate_year()
        self._validate_adoption_year()
        self._validate_household_size()
        self._validate_monthly_usage()
        self._validate_cost_savings()
        self._validate_adoption_before_usage()
        
        self._print_summary()
        return self.is_valid, self.validation_results
    
    def _add_result(self, check_name: str, passed: bool, message: str, invalid_count: int = 0):
        """Add a validation result"""
        result = {
            'check': check_name,
            'passed': passed,
            'message': message,
            'invalid_count': invalid_count
        }
        self.validation_results.append(result)
        
        if not passed:
            self.is_valid = False
            logger.warning(f"FAIL {check_name}: {message}")
        else:
            logger.debug(f"PASS {check_name}: {message}")
    
    def _validate_required_columns(self):
        """Check that all required columns exist"""
        required_columns = [
            'Household_ID', 'Region', 'Country', 'Energy_Source',
            'Monthly_Usage_kWh', 'Year', 'Household_Size', 'Income_Level',
            'Urban_Rural', 'Adoption_Year', 'Subsidy_Received', 'Cost_Savings_USD'
        ]
        
        missing = [col for col in required_columns if col not in self.df.columns]
        
        if missing:
            self._add_result('Required Columns', False, f"Missing: {missing}", len(missing))
        else:
            self._add_result('Required Columns', True, f"All {len(required_columns)} columns present")
    
    def _validate_household_id(self):
        """Validate Household_ID is unique and not null"""
        null_count = self.df['Household_ID'].isnull().sum()
        duplicate_count = self.df['Household_ID'].duplicated().sum()
        
        if null_count > 0 or duplicate_count > 0:
            self._add_result('Household_ID', False, f"Null: {null_count}, Duplicates: {duplicate_count}", null_count + duplicate_count)
        else:
            self._add_result('Household_ID', True, "All IDs unique and non-null")
    
    def _validate_energy_source(self):
        """Validate Energy_Source values"""
        invalid = self.df[~self.df['Energy_Source'].isin(VALID_ENERGY_SOURCES)]
        
        if len(invalid) > 0:
            invalid_values = invalid['Energy_Source'].unique().tolist()
            self._add_result('Energy_Source', False, f"Invalid values: {invalid_values}", len(invalid))
        else:
            self._add_result('Energy_Source', True, "All values valid")
    
    def _validate_region(self):
        """Validate Region values"""
        invalid = self.df[~self.df['Region'].isin(VALID_REGIONS)]
        
        if len(invalid) > 0:
            invalid_values = invalid['Region'].unique().tolist()
            self._add_result('Region', False, f"Invalid values: {invalid_values}", len(invalid))
        else:
            self._add_result('Region', True, "All values valid")
    
    def _validate_income_level(self):
        """Validate Income_Level values"""
        invalid = self.df[~self.df['Income_Level'].isin(VALID_INCOME_LEVELS)]
        
        if len(invalid) > 0:
            invalid_values = invalid['Income_Level'].unique().tolist()
            self._add_result('Income_Level', False, f"Invalid values: {invalid_values}", len(invalid))
        else:
            self._add_result('Income_Level', True, "All values valid")
    
    def _validate_urban_rural(self):
        """Validate Urban_Rural values"""
        invalid = self.df[~self.df['Urban_Rural'].isin(VALID_URBAN_RURAL)]
        
        if len(invalid) > 0:
            invalid_values = invalid['Urban_Rural'].unique().tolist()
            self._add_result('Urban_Rural', False, f"Invalid values: {invalid_values}", len(invalid))
        else:
            self._add_result('Urban_Rural', True, "All values valid")
    
    def _validate_subsidy_received(self):
        """Validate Subsidy_Received values"""
        invalid = self.df[~self.df['Subsidy_Received'].isin(VALID_SUBSIDY)]
        
        if len(invalid) > 0:
            invalid_values = invalid['Subsidy_Received'].unique().tolist()
            self._add_result('Subsidy_Received', False, f"Invalid values: {invalid_values}", len(invalid))
        else:
            self._add_result('Subsidy_Received', True, "All values valid")
    
    def _validate_year(self):
        """Validate Year is within expected range"""
        min_year, max_year = YEAR_RANGE
        invalid = self.df[(self.df['Year'] < min_year) | (self.df['Year'] > max_year)]
        
        if len(invalid) > 0:
            self._add_result('Year', False, f"Values outside {YEAR_RANGE}: {len(invalid)} records", len(invalid))
        else:
            self._add_result('Year', True, f"All values within {YEAR_RANGE}")
    
    def _validate_adoption_year(self):
        """Validate Adoption_Year is reasonable"""
        invalid = self.df[(self.df['Adoption_Year'] < 2000) | (self.df['Adoption_Year'] > 2025)]
        
        if len(invalid) > 0:
            self._add_result('Adoption_Year', False, f"Values outside 2000-2025: {len(invalid)} records", len(invalid))
        else:
            self._add_result('Adoption_Year', True, "All values within 2000-2025")
    
    def _validate_household_size(self):
        """Validate Household_Size is within expected range"""
        min_size, max_size = HOUSEHOLD_SIZE_RANGE
        invalid = self.df[(self.df['Household_Size'] < min_size) | (self.df['Household_Size'] > max_size)]
        
        if len(invalid) > 0:
            self._add_result('Household_Size', False, f"Values outside {HOUSEHOLD_SIZE_RANGE}: {len(invalid)} records", len(invalid))
        else:
            self._add_result('Household_Size', True, f"All values within {HOUSEHOLD_SIZE_RANGE}")
    
    def _validate_monthly_usage(self):
        """Validate Monthly_Usage_kWh is positive"""
        invalid = self.df[self.df['Monthly_Usage_kWh'] <= 0]
        
        if len(invalid) > 0:
            self._add_result('Monthly_Usage_kWh', False, f"Non-positive values: {len(invalid)} records", len(invalid))
        else:
            self._add_result('Monthly_Usage_kWh', True, "All values positive")
    
    def _validate_cost_savings(self):
        """Validate Cost_Savings_USD is non-negative"""
        invalid = self.df[self.df['Cost_Savings_USD'] < 0]
        
        if len(invalid) > 0:
            self._add_result('Cost_Savings_USD', False, f"Negative values: {len(invalid)} records", len(invalid))
        else:
            self._add_result('Cost_Savings_USD', True, "All values non-negative")
    
    def _validate_adoption_before_usage(self):
        """Validate Adoption_Year <= Year"""
        invalid = self.df[self.df['Adoption_Year'] > self.df['Year']]
        
        if len(invalid) > 0:
            self._add_result('Adoption <= Year', False, f"Adoption after usage: {len(invalid)} records", len(invalid))
        else:
            self._add_result('Adoption <= Year', True, "All adoption years valid")
    
    def _print_summary(self):
        """Print validation summary"""
        passed = sum(1 for r in self.validation_results if r['passed'])
        failed = sum(1 for r in self.validation_results if not r['passed'])
        total = len(self.validation_results)
        
        logger.info("=" * 50)
        logger.info("VALIDATION SUMMARY")
        logger.info("=" * 50)
        logger.info(f"  Total Checks: {total}")
        logger.info(f"  Passed: {passed}")
        logger.info(f"  Failed: {failed}")
        logger.info("=" * 50)
        
        if self.is_valid:
            log_success("All validation checks passed!")
        else:
            log_failure("Some validation checks failed.")
    
    def get_report(self) -> List[Dict]:
        return self.validation_results


def validate_data(df: pd.DataFrame) -> Tuple[bool, List[Dict]]:
    """Validate dataframe using DataValidator class"""
    validator = DataValidator(df)
    return validator.validate_all()


if __name__ == "__main__":
    from config import RAW_DATA_DIR, RAW_FILE_NAME
    
    filepath = RAW_DATA_DIR / RAW_FILE_NAME
    
    if filepath.exists():
        logger.info(f"Loading data from {filepath}")
        df = pd.read_csv(filepath)
        
        validator = DataValidator(df)
        is_valid, results = validator.validate_all()
    else:
        logger.warning(f"File not found: {filepath}")
        logger.info("Please place your CSV file in data/raw/ folder")