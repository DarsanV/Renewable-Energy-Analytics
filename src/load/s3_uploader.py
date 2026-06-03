"""
S3 Uploader Module
Handles uploading data to AWS S3
"""

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
import pandas as pd
from pathlib import Path
from typing import Optional
import io

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.utils.logger import logger, log_success, log_failure
from config import AWS_CONFIG, S3_BUCKET, S3_PATHS


class S3Uploader:
    """Handles uploading files and data to AWS S3"""
    
    def __init__(self, bucket_name: str = None):
        """
        Initialize S3 client
        
        Args:
            bucket_name: S3 bucket name (uses config default if not provided)
        """
        self.bucket_name = bucket_name or S3_BUCKET
        self.client = None
        self._connect()
    
    def _connect(self):
        """Establish connection to S3"""
        try:
            self.client = boto3.client(
                's3',
                aws_access_key_id=AWS_CONFIG['aws_access_key_id'],
                aws_secret_access_key=AWS_CONFIG['aws_secret_access_key'],
                region_name=AWS_CONFIG['region_name']
            )
            logger.info(f"Connected to S3 (Region: {AWS_CONFIG['region_name']})")
        except NoCredentialsError:
            log_failure("AWS credentials not found. Check your .env file.")
            raise
        except Exception as e:
            log_failure(f"Failed to connect to S3: {str(e)}")
            raise
    
    def create_bucket(self) -> bool:
        """
        Create S3 bucket if it doesn't exist
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Check if bucket exists
            self.client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"Bucket already exists: {self.bucket_name}")
            return True
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                # Bucket doesn't exist, create it
                try:
                    if AWS_CONFIG['region_name'] == 'us-east-1':
                        self.client.create_bucket(Bucket=self.bucket_name)
                    else:
                        self.client.create_bucket(
                            Bucket=self.bucket_name,
                            CreateBucketConfiguration={
                                'LocationConstraint': AWS_CONFIG['region_name']
                            }
                        )
                    log_success(f"Created bucket: {self.bucket_name}")
                    return True
                except ClientError as create_error:
                    log_failure(f"Failed to create bucket: {str(create_error)}")
                    return False
            else:
                log_failure(f"Error checking bucket: {str(e)}")
                return False
    
    def create_folder_structure(self) -> bool:
        """
        Create folder structure in S3 bucket
        
        Returns:
            True if successful
        """
        folders = ['raw/', 'processed/', 'archive/']
        
        try:
            for folder in folders:
                self.client.put_object(
                    Bucket=self.bucket_name,
                    Key=folder,
                    Body=''
                )
                logger.debug(f"Created folder: {folder}")
            
            log_success("S3 folder structure created")
            return True
        except ClientError as e:
            log_failure(f"Failed to create folders: {str(e)}")
            return False
    
    def upload_file(self, local_path: Path, s3_key: str) -> bool:
        """
        Upload a local file to S3
        
        Args:
            local_path: Path to local file
            s3_key: S3 object key (path in bucket)
            
        Returns:
            True if successful
        """
        try:
            logger.info(f"Uploading {local_path} to s3://{self.bucket_name}/{s3_key}")
            
            self.client.upload_file(
                str(local_path),
                self.bucket_name,
                s3_key
            )
            
            log_success(f"Uploaded: {s3_key}")
            return True
        except FileNotFoundError:
            log_failure(f"File not found: {local_path}")
            return False
        except ClientError as e:
            log_failure(f"Upload failed: {str(e)}")
            return False
    
    def upload_dataframe(self, df: pd.DataFrame, s3_key: str, file_format: str = 'csv') -> bool:
        """
        Upload pandas DataFrame directly to S3
        
        Args:
            df: Pandas DataFrame
            s3_key: S3 object key
            file_format: 'csv' or 'parquet'
            
        Returns:
            True if successful
        """
        try:
            logger.info(f"Uploading DataFrame ({len(df)} rows) to s3://{self.bucket_name}/{s3_key}")
            
            buffer = io.BytesIO()
            
            if file_format == 'csv':
                df.to_csv(buffer, index=False)
            elif file_format == 'parquet':
                df.to_parquet(buffer, index=False)
            else:
                log_failure(f"Unsupported format: {file_format}")
                return False
            
            buffer.seek(0)
            
            self.client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=buffer.getvalue()
            )
            
            log_success(f"Uploaded DataFrame: {s3_key}")
            return True
        except ClientError as e:
            log_failure(f"Upload failed: {str(e)}")
            return False
    
    def list_files(self, prefix: str = '') -> list:
        """
        List files in S3 bucket
        
        Args:
            prefix: Filter by prefix (folder)
            
        Returns:
            List of file keys
        """
        try:
            response = self.client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )
            
            files = []
            if 'Contents' in response:
                files = [obj['Key'] for obj in response['Contents']]
            
            logger.info(f"Found {len(files)} files with prefix '{prefix}'")
            return files
        except ClientError as e:
            log_failure(f"Failed to list files: {str(e)}")
            return []
    
    def file_exists(self, s3_key: str) -> bool:
        """Check if file exists in S3"""
        try:
            self.client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError:
            return False
    
    def get_file_info(self, s3_key: str) -> Optional[dict]:
        """Get metadata about an S3 object"""
        try:
            response = self.client.head_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            return {
                'key': s3_key,
                'size_bytes': response['ContentLength'],
                'size_mb': round(response['ContentLength'] / (1024 * 1024), 2),
                'last_modified': response['LastModified'],
                'content_type': response.get('ContentType', 'unknown')
            }
        except ClientError:
            return None


def upload_to_s3(df: pd.DataFrame, s3_key: str) -> bool:
    """Convenience function to upload DataFrame to S3"""
    uploader = S3Uploader()
    return uploader.upload_dataframe(df, s3_key)


if __name__ == "__main__":
    print("=" * 50)
    print("S3 UPLOADER TEST")
    print("=" * 50)
    
    # Test connection and bucket setup
    try:
        uploader = S3Uploader()
        
        # Create bucket
        print("\n1. Creating bucket...")
        uploader.create_bucket()
        
        # Create folder structure
        print("\n2. Creating folder structure...")
        uploader.create_folder_structure()
        
        # List contents
        print("\n3. Listing bucket contents...")
        files = uploader.list_files()
        for f in files:
            print(f"   - {f}")
        
        print("\n" + "=" * 50)
        log_success("S3 setup complete!")
        print("=" * 50)
        
    except Exception as e:
        log_failure(f"S3 test failed: {str(e)}")
        print("\nMake sure your AWS credentials are set in .env file")