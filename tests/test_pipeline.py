from fractions import Fraction
import numpy as np

from processor.models import AppConfig, VideoMetadata
from processor.pipeline import run_pipeline
from processor.video_io import VideoDecoder, VideoEncoder


def test_end_to_end_pipeline_preserves_strict_frame_order(tmp_path):
    """Generates a synthetic video, processes across 4 workers, verifies FIFO order."""
    src_path = tmp_path / "input.mp4"
    dst_path = tmp_path / "output.mp4"
    log_path = tmp_path / "run.log"

    num_frames = 16
    width, height = 64, 64  # Even dimensions required by H.264 / yuv420p

    meta = VideoMetadata(
        WIDTH=width,
        HEIGHT=height,
        AVG_RATE=Fraction(30, 1),
        DURATION=num_frames / 30.0,
        FRAME_COUNT=num_frames,
    )

    # Frame i has uniform brightness (i * 15): 0, 15, 30, ..., 225
    with VideoEncoder(src_path, meta) as encoder:
        for i in range(num_frames):
            frame = np.full((height, width, 3), i * 15, dtype=np.uint8)
            encoder.write_frame(frame)

    cfg = AppConfig(
        SOURCE_PATH=src_path,
        DESTINATION_PATH=dst_path,
        LOG_PATH=log_path,
        FILTERS=["grayscale", "gaussian"],
        BUFFER_SIZE=4,
        WORKERS=4,
        STUDENT_NAME="Test",
        STUDENT_ID="0000",
    )

    stats = run_pipeline(cfg)

    assert stats.frames_processed == num_frames
    assert dst_path.exists()

    # Read output back and verify brightness strictly increases frame by frame
    with VideoDecoder(dst_path) as decoder:
        output_means = [float(frame.mean()) for frame in decoder]

    assert len(output_means) == num_frames
    # Compare averages (not exact pixels) because H.264 compression is lossy
    for prev_val, next_val in zip(output_means, output_means[1:]):
        assert next_val > prev_val + 5.0