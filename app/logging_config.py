"""Logging setup: messages go to the console AND to a rotating file."""
import logging
import os
from logging.handlers import RotatingFileHandler

from app.config import LOG_DIR


def setup_logging():
    logger = logging.getLogger("monitor")
    if logger.handlers:          # already set up, don't add handlers twice
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    os.makedirs(LOG_DIR, exist_ok=True)
    # File is capped at ~1 MB and we keep 3 old files, so logs never fill the disk
    file_handler = RotatingFileHandler(
        os.path.join(LOG_DIR, "monitor.log"), maxBytes=1_000_000, backupCount=3
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return logger
