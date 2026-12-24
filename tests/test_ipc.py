from multiprocessing.shared_memory import SharedMemory
import numpy as np

from processor.ipc import SharedMemoryPool
from concurrent.futures import ProcessPoolExecutor

from processor.pipeline import init_worker, process_slot


def test_shared_memory_pool_roundtrip():
    shape = (4, 4, 3)

    with SharedMemoryPool(buffer_size=2, frame_shape=shape) as pool:
        slot_idx = pool.acquire_slot()
        pool.write_slot(slot_idx, np.full(shape, 42, dtype=np.uint8))

        # Simulate a worker attaching to the same OS memory block by name
        worker_shm = SharedMemory(name=pool.name)
        worker_slots = np.ndarray(pool.pool_shape, dtype=np.uint8, buffer=worker_shm.buf)

        assert np.all(worker_slots[slot_idx] == 42)
        worker_slots[slot_idx][:] = 200

        del worker_slots
        worker_shm.close()

        assert np.all(pool.slots[slot_idx] == 200)
        pool.release_slot(slot_idx)

def test_worker_processes_slot_in_place():
    shape = (8, 8, 3)
    red_frame = np.zeros(shape, dtype=np.uint8)
    red_frame[..., 0] = 255  # Pure red

    with (
        SharedMemoryPool(buffer_size=2, frame_shape=shape) as pool,
        ProcessPoolExecutor(
            max_workers=2,
            initializer=init_worker,
            initargs=(pool.name, pool.pool_shape, ["grayscale"]),
        ) as executor,
    ):
        slot_idx = pool.acquire_slot()
        pool.write_slot(slot_idx, red_frame)

        returned_idx = executor.submit(process_slot, slot_idx).result()
        assert returned_idx == slot_idx

        # 255 * 0.2989 ≈ 76 across all 3 grayscale RGB channels
        result = pool.slots[slot_idx]
        assert result.shape == shape
        assert np.all(result == 76)

        pool.release_slot(slot_idx)