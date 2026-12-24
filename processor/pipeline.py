from __future__ import annotations

import atexit
import logging
import queue
import threading
import time
from concurrent.futures import Future, ProcessPoolExecutor
from multiprocessing.shared_memory import SharedMemory

import numpy as np

from filters import apply_filter_chain, build_filters
from filters.base import BaseFilter
from processor.ipc import SharedMemoryPool
from processor.models import AppConfig, PipelineStats
from processor.video_io import VideoDecoder, VideoEncoder

log = logging.getLogger(__name__)

# ----------------------- Worker-Process State & Functions -----------------------

_worker_shm: SharedMemory | None = None
_worker_slots: np.ndarray | None = None
_worker_filters: list[BaseFilter] = []


def _cleanup_worker() -> None:
    """Release NumPy view before closing the worker's SharedMemory handle."""
    global _worker_shm, _worker_slots
    _worker_slots = None
    if _worker_shm is not None:
        _worker_shm.close()
        _worker_shm = None


def init_worker(
    shm_name: str,
    pool_shape: tuple[int, int, int, int],
    filter_names: list[str],
) -> None:
    """Runs once per worker process when ProcessPoolExecutor starts."""

    global _worker_shm, _worker_slots, _worker_filters
    _worker_shm = SharedMemory(name=shm_name)
    _worker_slots = np.ndarray(pool_shape, dtype=np.uint8, buffer=_worker_shm.buf)
    _worker_filters = build_filters(filter_names)
    atexit.register(_cleanup_worker)


def process_slot(slot_idx: int) -> int:
    """Apply the filter chain to one shared-memory slot in-place."""

    if _worker_slots is None:
        raise RuntimeError("Worker shared memory is not initialized")

    frame = _worker_slots[slot_idx]
    processed = apply_filter_chain(_worker_filters, frame)

    if processed is not frame:
        np.copyto(_worker_slots[slot_idx], processed)

    return slot_idx


# ----------------------- Pipeline Orchestration -----------------------

def run_pipeline(config: AppConfig) -> PipelineStats:
    """Stream frames through Decoder -> SharedMemoryPool -> Workers -> Encoder."""
    log.info("-=> Opening source video: %s", config.SOURCE_PATH)

    with VideoDecoder(config.SOURCE_PATH) as decoder:
        meta = decoder.meta
        log.info(
            "\n\t-=> DIMENSIONS: %d x %d"
            "\n\t-=> AVG_RATE: %.3f"
            "\n\t-=> DURATION: %s"
            "\n\t-=> TOTAL FRAME COUNT: %s\n",
            meta.WIDTH,
            meta.HEIGHT,
            float(meta.AVG_RATE),
            meta.DURATION,
            meta.FRAME_COUNT,
        )

        frame_shape = (meta.HEIGHT, meta.WIDTH, 3)

        with (
            VideoEncoder(config.DESTINATION_PATH, meta) as encoder,
            SharedMemoryPool(config.BUFFER_SIZE, frame_shape) as pool,
            ProcessPoolExecutor(
                max_workers=config.WORKERS,
                initializer=init_worker,
                initargs=(pool.name, pool.pool_shape, config.FILTERS),
            ) as executor,
        ):
            pool_mb = pool.total_bytes / (1024 * 1024)
            log.info(
                "-=> SharedMemoryPool ready: name=%s | slots=%d | size=%.2f MB",
                pool.name,
                pool.buffer_size,
                pool_mb,
            )
            log.info(
                "-=> ProcessPoolExecutor started: workers=%d | filters=%s",
                config.WORKERS,
                config.FILTERS,
            )

            in_flight: queue.Queue[Future[int] | None] = queue.Queue(
                maxsize=config.BUFFER_SIZE
            )
            stop_event = threading.Event()
            writer_error: list[BaseException] = []
            frames_read = 0
            frames_written = 0
            total_frames = meta.FRAME_COUNT or 0
            start_time = time.perf_counter()

            def writer_loop() -> None:
                nonlocal frames_written
                log.info("-=> Writer thread started")
                try:
                    while True:
                        future = in_flight.get()
                        if future is None:
                            log.info("-=> Writer received shutdown sentinel")
                            break

                        slot_idx = future.result()
                        try:
                            encoder.write_frame(pool.slots[slot_idx])
                            frames_written += 1

                            if frames_written % 100 == 0:
                                elapsed_so_far = time.perf_counter() - start_time
                                live_fps = frames_written / elapsed_so_far if elapsed_so_far > 0 else 0.0
                                if total_frames > 0:
                                    pct = (frames_written / total_frames) * 100
                                    log.info(
                                        "-=> Progress: %d / %d frames (%.1f%%) | %.2f FPS",
                                        frames_written,
                                        total_frames,
                                        pct,
                                        live_fps,
                                    )
                                else:
                                    log.info(
                                        "-=> Progress: %d frames encoded | %.2f FPS",
                                        frames_written,
                                        live_fps,
                                    )
                        finally:
                            pool.release_slot(slot_idx)
                except BaseException as exc:
                    log.exception("-=> Writer thread aborted due to error: %s", exc)
                    writer_error.append(exc)
                    stop_event.set()
                else:
                    log.info("-=> Writer thread finished (%d frames encoded)", frames_written)

            writer_thread = threading.Thread(
                target=writer_loop,
                name="VideoWriter",
                daemon=True,
            )
            writer_thread.start()

            try:
                for frame in decoder:
                    if stop_event.is_set():
                        log.warning("-=> Producer stopping early due to writer abort")
                        break

                    slot_idx: int | None = None
                    while not stop_event.is_set():
                        try:
                            slot_idx = pool.acquire_slot(timeout=0.2)
                            break
                        except queue.Empty:
                            continue

                    if slot_idx is None:
                        break

                    pool.write_slot(slot_idx, frame)
                    future = executor.submit(process_slot, slot_idx)
                    frames_read += 1

                    while not stop_event.is_set():
                        try:
                            in_flight.put(future, timeout=0.2)
                            break
                        except queue.Full:
                            continue

                log.info("-=> Producer finished decoding (%d frames submitted)", frames_read)
            finally:
                while not stop_event.is_set():
                    try:
                        in_flight.put(None, timeout=0.2)
                        break
                    except queue.Full:
                        continue
                writer_thread.join()

            if writer_error:
                raise writer_error[0]

            elapsed = time.perf_counter() - start_time
            log.info("-=> Releasing workers, shared memory, and video handles")
            return PipelineStats(frames_processed=frames_written, elapsed_seconds=elapsed)