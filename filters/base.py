import logging
from abc import ABC, abstractmethod

import numpy as np

class BaseFilter(ABC):
    """Base class for all filters"""

    def apply(self, frame: np.ndarray, pos: int) -> np.ndarray:
        """Apply the filter and reshape back to 3D array if needed"""
        frame = self._transform(frame).astype(np.uint8)
        log = logging.getLogger(__name__)
        log.info(f"-=> {self.__class__.__name__} filter applied to a frame #{pos}")
        return frame if frame.ndim == 3 else np.stack([frame] * 3, axis=-1)

    @abstractmethod
    def _transform(self, frame: np.ndarray) -> np.ndarray:
        """Method to transform image"""
        pass