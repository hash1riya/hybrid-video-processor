import math
import queue
from multiprocessing.shared_memory import SharedMemory

import numpy as np


class SharedMemoryPool:
    def __init__(self, buffer_size: int, frame_shape: tuple[int, int, int]):
        if buffer_size <= 0:
            raise ValueError("buffer_size must be at least 1")
        if len(frame_shape) != 3 or any(dim < 1 for dim in frame_shape):
            raise ValueError(f"Expected positive 3D frame_shape, got {frame_shape}")

        self.buffer_size = buffer_size
        self.frame_shape = frame_shape
        self.pool_shape = (buffer_size, *frame_shape)
        self.total_bytes = math.prod(self.pool_shape) * np.dtype(np.uint8).itemsize

        self._shm: SharedMemory | None = None
        self._slots: np.ndarray | None = None
        self._free_slots: queue.Queue[int] | None = None

    def __enter__(self):
        self._shm = SharedMemory(create=True, size=self.total_bytes)
        self._slots = np.ndarray(
            self.pool_shape,
            dtype=np.uint8,
            buffer=self._shm.buf
        )

        self._free_slots = queue.Queue(maxsize=self.buffer_size)
        for idx in range(self.buffer_size):
            self._free_slots.put(idx)

        return self

    @property
    def name(self) -> str:
        if self._shm is None:
            raise RuntimeError("SharedMemoryPool must be entered with a 'with' block")
        return self._shm.name

    @property
    def slots(self) -> np.ndarray:
        if self._slots is None:
            raise RuntimeError("SharedMemoryPool must be entered with a 'with' block")
        return self._slots

    def acquire_slot(self, timeout: float | None = None) -> int:
        """Pop a free slot index. Blocks automatically when all slots are busy."""
        if self._free_slots is None:
            raise RuntimeError("SharedMemoryPool is not active")
        return self._free_slots.get(timeout=timeout)

    def release_slot(self, slot_idx: int) -> None:
        """Return a finished slot index back to the pool for reuse."""
        if self._free_slots is None:
            raise RuntimeError("SharedMemoryPool is not active")
        if not (0 <= slot_idx < self.buffer_size):
            raise ValueError(
                f"slot_idx {slot_idx} out of range [0, {self.buffer_size})"
            )
        self._free_slots.put(slot_idx)

    def write_slot(self, slot_idx: int, frame: np.ndarray) -> None:
        """Copy frame bytes directly into the shared memory slot in-place."""
        np.copyto(self.slots[slot_idx], frame)

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        # 1. Release the NumPy buffer view BEFORE closing SharedMemory
        self._slots = None
        self._free_slots = None

        # 2. Close handle and unlink segment
        if self._shm is not None:
            self._shm.close()
            try:
                self._shm.unlink()
            except FileNotFoundError:
                pass
            self._shm = None

