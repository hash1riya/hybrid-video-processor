from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    """App configuration class."""
    STUDENT_NAME: str
    STUDENT_ID: int
    SOURCE_PATH: Path
    DESTINATION_PATH: Path
    LOG_PATH: Path
    FILTERS: list
    BUFFER_SIZE: int
    WORKERS: int

@dataclass(frozen=True)
class VideoMetadata:
    """Class for storing video metadata."""
    WIDTH: int
    HEIGHT: int
    AVG_RATE: Fraction | float | None
    DURATION: float | None
    FRAME_COUNT: int

    @property
    def frame_shape(self) -> tuple[int, int, int]:
        return self.WIDTH, self.HEIGHT, 3

@dataclass(frozen=True)
class PipelineStats:
    """Class for tracking and storing pipeline statistics."""
    frames_processed: int
    elapsed_seconds: float

    @property
    def fps(self) -> float:
        return self.frames_processed / self.elapsed_seconds if self.elapsed_seconds > 0 else 0.0