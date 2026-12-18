from dataclasses import dataclass

from av import AVRational


@dataclass(frozen=True)
class VideoMetadata:
    """Class for storing video metadata"""
    WIDTH: int
    HEIGHT: int
    AVG_RATE: AVRational | None
    DURATION: int | None
    FRAME_COUNT: int