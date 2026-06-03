"""
File Reader Module
Handles reading data from local files
"""

import pandas as pd
from pathlib import Path
from typing import Optional

# Add project root to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.utils.logger import logger, log_success, log_failure


class FileReader:
    """
    Reads data files from local filesystem
    """
    
    def __init__(self, filepath: Path):
        """
        Initialize with file path
        
        Args:
            filepath: Path to the data file
        """
        self.filepath = Path(filepath)
        logger.info(f"FileReader initialized for: {self.filepath}")
    
    def read_csv(
        self,
        separator: str = ',',
        encoding: str = 'utf-8',
        **kwargs
    ) -> Optional[pd.DataFrame]:
        """
        Read CSV file into DataFrame
        
        Args:
            separator: Column separator (default: comma)
            encoding: File encoding (default: utf-8)
            **kwargs: Additional arguments for pd.read_csv
            
        Returns:
            DataFrame or None if error
        """
        if not self.filepath.exists():
            log_failure(f"File not found: {self.filepath}")
            return None
        
        try:
            logger.info(f"Reading CSV: {self.filepath}")
            
            df = pd.read_csv(
                self.filepath,
                sep=separator,
                encoding=encoding,
                **kwargs
            )
            
            log_success(f"Loaded {len(df)} records with {len(df.columns)} columns")
            logger.debug(f"Columns: {df.columns.tolist()}")
            
            return df
            
        except Exception as e:
            log_failure(f"Error reading CSV: {str(e)}")
            return None
    
    def detect_separator(self) -> str:
        """
        Auto-detect CSV separator by reading first few lines
        
        Returns:
            Detected separator character
        """
        if not self.filepath.exists():
            return ','
        
        try:
            with open(self.filepath, 'r', encoding='utf-8') as f:
                first_line = f.readline()
            
            # Count potential separators
            separators = {
                ',': first_line.count(','),
                '\t': first_line.count('\t'),
                ';': first_line.count(';'),
                '|': first_line.count('|'),
            }
            
            # Return the most common one
            detected = max(separators, key=separators.get)
            logger.debug(f"Detected separator: '{detected}'")
            return detected
            
        except Exception as e:
            logger.warning(f"Could not detect separator: {e}")
            return ','
    
    def get_file_info(self) -> dict:
        """
        Get file metadata
        
        Returns:
            Dictionary with file information
        """
        if not self.filepath.exists():
            return {'exists': False}
        
        stats = self.filepath.stat()
        
        return {
            'exists': True,
            'name': self.filepath.name,
            'size_bytes': stats.st_size,
            'size_mb': round(stats.st_size / (1024 * 1024), 2),
            'extension': self.filepath.suffix,
        }


def read_csv_file(filepath: Path, auto_detect_sep: bool = True) -> Optional[pd.DataFrame]:
    """
    Convenience function to read CSV file
    
    Args:
        filepath: Path to CSV file
        auto_detect_sep: Whether to auto-detect separator
        
    Returns:
        DataFrame or None
    """
    reader = FileReader(filepath)
    
    if auto_detect_sep:
        sep = reader.detect_separator()
    else:
        sep = ','
    
    return reader.read_csv(separator=sep)


if __name__ == "__main__":
    # Test with sample data
    from config import RAW_DATA_DIR, RAW_FILE_NAME
    
    filepath = RAW_DATA_DIR / RAW_FILE_NAME
    
    reader = FileReader(filepath)
    
    # Get file info
    info = reader.get_file_info()
    print(f"\nFile Info: {info}")
    
    # Read the file
    if info.get('exists'):
        df = reader.read_csv()
        if df is not None:
            print(f"\nFirst 5 rows:")
            print(df.head())
    else:
        print(f"\nPlease place your CSV file at: {filepath}")