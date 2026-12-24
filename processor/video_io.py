from fractions import Fraction
from pathlib import Path

import av
import numpy as np

from processor.models import VideoMetadata


class VideoDecoder:
    """Video decoder class for metadata and frames extraction."""

    def __init__(self, src: Path):
        self.src = src
        self.meta = None
        self.container = None

    def __enter__(self):
        self.container = av.open(self.src, mode="r")
        in_stream = self.container.streams.video[0]
        self.meta = VideoMetadata(
            WIDTH=in_stream.width,
            HEIGHT=in_stream.height,
            AVG_RATE=float(in_stream.average_rate),
            DURATION=in_stream.duration,
            FRAME_COUNT=in_stream.frames
        )
        return self

    def __iter__(self):
        for frame in self.container.decode(video=0):
            frame = frame.to_ndarray(format="rgb24")
            yield frame

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.container.close()

class VideoEncoder:
    """Video encoder class for muxing video."""

    def __init__(self, out: Path, meta: VideoMetadata):
        self.out = out
        self.meta = meta
        self.container = None
        self.out_stream = None

    def __enter__(self):
        self.container = av.open(self.out, mode="w")
        self.out_stream = self.container.add_stream("libx264", rate=self.meta.AVG_RATE)

        self.out_stream.width = self.meta.WIDTH
        self.out_stream.height = self.meta.HEIGHT
        self.out_stream.pix_fmt = "yuv420p"

        return self

    def write_frame(self, frame: np.ndarray):
        frame = av.VideoFrame.from_ndarray(frame, format="rgb24")
        for packet in self.out_stream.encode(frame):
            self.container.mux(packet)

    def __exit__(self, exc_type, exc_val, exc_tb):
        for packet in self.out_stream.encode():
            self.container.mux(packet)
        self.container.close()