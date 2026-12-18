import numpy as np

from filters.base import BaseFilter
from filters.point import Grayscale, Sepia

FILTER_REGISTRY = {
    "grayscale": Grayscale,
    "sepia": Sepia,
    # "gaussian": Gaussian,
    # "sobel": Sobel,
}

def init_filters(filters: list[str]) -> list[BaseFilter]:
    instances = []
    for f in filters:
        instances.append(FILTER_REGISTRY[f]())
    return instances

def apply_filter_chain(filters: list[BaseFilter], frame: np.ndarray, pos: int) -> np.ndarray:
    for f in filters:
        frame = f.apply(frame, pos)
    return frame