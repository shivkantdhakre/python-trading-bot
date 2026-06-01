import os
import logging
from logging.handlers import RotatingFileHandler

def setup_logging():
    """
    Configures structured logging for the trading bot.
    Logs are written to 'logs/trading_bot.log' with DEBUG level.
    Only WARNING and above level logs are printed to console to keep the CLI clean.
    """
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
        
    log_file = os.path.join(log_dir, "trading_bot.log")
    
    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.DEBUG)
    
    # If the logger already has handlers, do not add more (prevents duplicate logs)
    if not logger.handlers:
        # File handler (detailed logging)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
        )
        file_handler = RotatingFileHandler(
            log_file, 
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=3,
            encoding="utf-8"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        
        # Console handler (only warnings and errors to avoid cluttering CLI)
        console_formatter = logging.Formatter('%(levelname)s: %(message)s')
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        
    return logger

# Expose a default logger instance
logger = setup_logging()
