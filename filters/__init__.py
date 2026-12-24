from functools import partial
from typing import Callable

import numpy as np

from filters.base import BaseFilter
from filters.point import Grayscale, Sepia
from filters.spatial import KernelFilter, Gaussian, Sobel, Median

FILTER_REGISTRY: dict[str, Callable[[], BaseFilter]] = {
    "grayscale": Grayscale,
    "sepia": Sepia,

    "sharpen": KernelFilter.sharpen,
    "box_blur": KernelFilter.box_blur,
    "emboss": KernelFilter.emboss,
    "gaussian": partial(Gaussian, size=9, sigma=2),
    "sobel": Sobel,
    "median": Median,
}

def build_filters(names: list[str]) -> list[BaseFilter]:
    """Instantiate a list of filters passed from program arguments"""
    return [FILTER_REGISTRY[name]() for name in names]

def apply_filter_chain(filters: list[BaseFilter], frame: np.ndarray, pos: int) -> np.ndarray:
    """Apply filters to a frame and return the filtered image"""
    for f in filters:
        frame = f.apply(frame)
    return frame