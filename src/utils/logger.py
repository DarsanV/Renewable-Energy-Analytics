"""
Centralized Logging Configuration
Using loguru for better logging experience
"""

import sys
from pathlib import Path
from loguru import logger

# Import config - handle case where config isn't set up yet
try:
    from config import LOGS_DIR, DEBUG
except ImportError:
    LOGS_DIR = Path(__file__).parent.parent.parent / "logs"
    DEBUG = True

# Ensure logs directory exists
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Remove default handler
logger.remove()

# Console Handler - Pretty formatted output
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
           "<level>{level: <8}</level> | "
           "<cyan>{function}</cyan> - "
           "<level>{message}</level>",
    level="DEBUG" if DEBUG else "INFO",
    colorize=True,
)

# File Handler - Detailed logs for debugging
logger.add(
    LOGS_DIR / "etl_{time:YYYY-MM-DD}.log",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | "
           "{level: <8} | "
           "{name}:{function}:{line} - {message}",
    level="DEBUG",
    rotation="1 day",      # New file each day
    retention="30 days",   # Keep logs for 30 days
    compression="zip",     # Compress old logs
    enqueue=True,          # Thread-safe
)

# Error File Handler - Only errors and above
logger.add(
    LOGS_DIR / "errors_{time:YYYY-MM-DD}.log",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | "
           "{level: <8} | "
           "{name}:{function}:{line} - {message}",
    level="ERROR",
    rotation="1 week",
    retention="90 days",
    compression="zip",
)


def get_logger(name: str = None):
    """
    Get a logger instance with optional context binding
    
    Args:
        name: Optional name to bind to logger for context
        
    Returns:
        Logger instance
    """
    if name:
        return logger.bind(context=name)
    return logger


# Convenience functions
def log_info(message: str, **kwargs):
    """Log info message"""
    logger.info(message, **kwargs)


def log_error(message: str, **kwargs):
    """Log error message"""
    logger.error(message, **kwargs)


def log_warning(message: str, **kwargs):
    """Log warning message"""
    logger.warning(message, **kwargs)


def log_debug(message: str, **kwargs):
    """Log debug message"""
    logger.debug(message, **kwargs)


def log_success(message: str):
    """Log success message with checkmark"""
    logger.info(f"✅ {message}")


def log_failure(message: str):
    """Log failure message with X"""
    logger.error(f"❌ {message}")


# Test logging if run directly
if __name__ == "__main__":
    logger.info("Logger initialized successfully")
    logger.debug("This is a debug message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    log_success("This is a success message")
    log_failure("This is a failure message")