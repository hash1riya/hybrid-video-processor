import logging
import sys
from pathlib import Path

def setup_logger(log_path: Path):
    """Logger setup"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(log_path, mode="w", encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ]
    )

def logmsg(msg: str):
    log = logging.getLogger(__name__)
    log.info(msg)