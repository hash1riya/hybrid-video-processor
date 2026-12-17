from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class AppConfig:
    """App configuration class"""
    STUDENT_NAME: str
    STUDENT_ID: int
    SOURCE_PATH: Path
    DESTINATION_PATH: Path
    LOG_PATH: Path
    FILTERS: list
    BUFFER_SIZE: int
    WORKERS: int