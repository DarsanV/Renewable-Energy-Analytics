"""
Main ETL Pipeline
Orchestrates the full Extract -> Transform -> Load process
"""

import pandas as pd
from pathlib import Path
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.utils.logger import logger, log_success, log_failure
from src.extract.file_reader import FileReader
from src.transform.data_cleaner import DataCleaner
from src.transform.data_validator import DataValidator
from src.load.s3_uploader import S3Uploader
from config import (
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    RAW_FILE_NAME,
    CLEANED_FILE_NAME,
    S3_PATHS,
)


class ETLPipeline:
    """Main ETL Pipeline for Renewable Energy Data"""
    
    def __init__(self):
        self.df_raw = None
        self.df_cleaned = None
        self.start_time = None
        self.end_time = None
        logger.info("ETL Pipeline initialized")
    
    def run(self, upload_to_s3: bool = True) -> bool:
        """
        Run the complete ETL pipeline
        
        Args:
            upload_to_s3: Whether to upload to S3 (set False for local testing)
            
        Returns:
            True if successful
        """
        self.start_time = datetime.now()
        logger.info("=" * 60)
        logger.info("STARTING ETL PIPELINE")
        logger.info(f"Start Time: {self.start_time}")
        logger.info("=" * 60)
        
        try:
            # Step 1: Extract
            if not self._extract():
                return False
            
            # Step 2: Transform (Clean)
            if not self._transform():
                return False
            
            # Step 3: Validate
            if not self._validate():
                return False
            
            # Step 4: Save locally
            if not self._save_local():
                return False
            
            # Step 5: Load to S3
            if upload_to_s3:
                if not self._load_to_s3():
                    return False
            else:
                logger.info("Skipping S3 upload (upload_to_s3=False)")
            
            self._complete()
            return True
            
        except Exception as e:
            log_failure(f"Pipeline failed: {str(e)}")
            logger.exception(e)
            return False
    
    def _extract(self) -> bool:
        """Extract data from source file"""
        logger.info("-" * 40)
        logger.info("STEP 1: EXTRACT")
        logger.info("-" * 40)
        
        filepath = RAW_DATA_DIR / RAW_FILE_NAME
        
        reader = FileReader(filepath)
        self.df_raw = reader.read_csv()
        
        if self.df_raw is None:
            log_failure("Extraction failed")
            return False
        
        log_success(f"Extracted {len(self.df_raw)} records")
        return True
    
    def _transform(self) -> bool:
        """Transform and clean data"""
        logger.info("-" * 40)
        logger.info("STEP 2: TRANSFORM")
        logger.info("-" * 40)
        
        cleaner = DataCleaner(self.df_raw)
        self.df_cleaned = cleaner.clean_all()
        
        if self.df_cleaned is None or len(self.df_cleaned) == 0:
            log_failure("Transformation failed")
            return False
        
        log_success(f"Transformed {len(self.df_cleaned)} records")
        return True
    
    def _validate(self) -> bool:
        """Validate cleaned data"""
        logger.info("-" * 40)
        logger.info("STEP 3: VALIDATE")
        logger.info("-" * 40)
        
        validator = DataValidator(self.df_cleaned)
        is_valid, results = validator.validate_all()
        
        if not is_valid:
            logger.warning("Validation found issues - continuing with warnings")
        
        return True  # Continue even with warnings
    
    def _save_local(self) -> bool:
        """Save cleaned data locally"""
        logger.info("-" * 40)
        logger.info("STEP 4: SAVE LOCAL")
        logger.info("-" * 40)
        
        try:
            # Ensure directory exists
            PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
            
            output_path = PROCESSED_DATA_DIR / CLEANED_FILE_NAME
            self.df_cleaned.to_csv(output_path, index=False)
            
            log_success(f"Saved to {output_path}")
            return True
        except Exception as e:
            log_failure(f"Failed to save locally: {str(e)}")
            return False
    
    def _load_to_s3(self) -> bool:
        """Load data to AWS S3"""
        logger.info("-" * 40)
        logger.info("STEP 5: LOAD TO S3")
        logger.info("-" * 40)
        
        try:
            uploader = S3Uploader()
            
            # Create bucket and folders
            uploader.create_bucket()
            uploader.create_folder_structure()
            
            # Upload raw data
            raw_s3_key = f"{S3_PATHS['raw']}{RAW_FILE_NAME}"
            raw_path = RAW_DATA_DIR / RAW_FILE_NAME
            if raw_path.exists():
                uploader.upload_file(raw_path, raw_s3_key)
            
            # Upload cleaned data
            cleaned_s3_key = f"{S3_PATHS['processed']}{CLEANED_FILE_NAME}"
            uploader.upload_dataframe(self.df_cleaned, cleaned_s3_key)
            
            # List uploaded files
            logger.info("\nS3 Bucket Contents:")
            files = uploader.list_files()
            for f in files:
                info = uploader.get_file_info(f)
                if info:
                    logger.info(f"  - {f} ({info['size_mb']} MB)")
            
            log_success("S3 upload complete")
            return True
            
        except Exception as e:
            log_failure(f"S3 upload failed: {str(e)}")
            return False
    
    def _complete(self):
        """Log completion summary"""
        self.end_time = datetime.now()
        duration = self.end_time - self.start_time
        
        logger.info("=" * 60)
        logger.info("ETL PIPELINE COMPLETE")
        logger.info("=" * 60)
        logger.info(f"  Start Time: {self.start_time}")
        logger.info(f"  End Time: {self.end_time}")
        logger.info(f"  Duration: {duration}")
        logger.info(f"  Records Processed: {len(self.df_cleaned)}")
        logger.info("=" * 60)
        log_success("Pipeline completed successfully!")


def run_etl(upload_to_s3: bool = True) -> bool:
    """Convenience function to run ETL pipeline"""
    pipeline = ETLPipeline()
    return pipeline.run(upload_to_s3=upload_to_s3)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run ETL Pipeline')
    parser.add_argument(
        '--no-s3',
        action='store_true',
        help='Skip S3 upload (local testing)'
    )
    
    args = parser.parse_args()
    
    # Run pipeline
    success = run_etl(upload_to_s3=not args.no_s3)
    
    # Exit with appropriate code
    exit(0 if success else 1)