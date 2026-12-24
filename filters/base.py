import logging
from abc import ABC, abstractmethod

import numpy as np

class BaseFilter(ABC):
    """Base class for all filters"""

    def apply(self, frame: np.ndarray) -> np.ndarray:
        """Apply the filter and reshape back to 3D array if needed"""
        frame = frame.astype(np.float32)

        res = self._transform(frame)
        res = np.clip(res, 0, 255).astype(np.uint8)

        return res if res.ndim == 3 else np.stack([res] * 3, axis=-1)

    @abstractmethod
    def _transform(self, frame: np.ndarray) -> np.ndarray:
        """Method to transform image"""
        pass