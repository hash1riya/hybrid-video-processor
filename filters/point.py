import numpy as np

from filters.base import BaseFilter

class Grayscale(BaseFilter):
    def _transform(self, frame: np.ndarray) -> np.ndarray:
        return frame[..., :3] @ np.array([0.2989, 0.5870, 0.1140], dtype=np.float32)

class Sepia(BaseFilter):
    def _transform(self, frame: np.ndarray) -> np.ndarray:
        return frame[..., :3] @ np.array([
            [.393, .769, .189],
            [.349, .686, .168],
            [.272, .534, .131]
        ])