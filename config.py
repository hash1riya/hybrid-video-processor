from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    """App configuration class"""
    source_path: Path
    destination_path: Path
    log_path: Path
    filters: list
    buffer_size: int
    workers: int