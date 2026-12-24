from abc import ABC

import numpy as np
from numpy.lib._stride_tricks_impl import sliding_window_view

from filters.base import BaseFilter

def _convolve(frame: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Reusable 2D convolution for both 2D (H, W) and 3D (H, W, 3) float32 arrays."""
    kernel_h, kernel_w = kernel.shape
    pad_h, pad_w = kernel_h // 2, kernel_w // 2

    if frame.ndim == 2:
        pad_width = ((pad_h, pad_h), (pad_w, pad_w))
    else:
        pad_width = ((pad_h, pad_h), (pad_w, pad_w), (0, 0))

    padded = np.pad(frame, pad_width, mode="edge")
    flipped = kernel[::-1, ::-1].astype(np.float32)

    h, w = frame.shape[:2]
    output = np.zeros_like(frame, np.float32)

    for ky in range(kernel_h):
        for kx in range(kernel_w):
            weight = flipped[ky, kx]
            if weight != 0.0:
                output += padded[ky: ky + h, kx: kx + w] * weight

    return output

class KernelFilter(BaseFilter):
    """Generic single-kernel filter class with @classmethod factory presets"""

    def __init__(self, kernel: np.ndarray):
        self._kernel = kernel.astype(np.float32)

    def _transform(self, frame: np.ndarray) -> np.ndarray:
        return _convolve(frame, self._kernel)

    @classmethod
    def sharpen(cls) -> KernelFilter:
        """Sharpen kernel"""
        kernel = np.array([
            [ 0, -1,  0],
            [-1,  5, -1],
            [ 0, -1,  0]
        ])
        return cls(kernel)

    @classmethod
    def box_blur(cls, size: int = 3) -> KernelFilter:
        """Box blur kernel"""
        if size < 3 or size % 2 == 0:
            raise ValueError("size must be odd an >= 3")

        return cls(np.ones((size, size), dtype=np.float32) / (size * size))

    @classmethod
    def emboss(cls) -> KernelFilter:
        """Emboss kernel"""
        kernel = np.array([
            [-2, -1, 0],
            [-1,  1, 1],
            [ 0,  1, 2],
        ])
        return cls(kernel)

class Gaussian(BaseFilter):
    """Gaussian blur with separable kernel, runs 2 sequential 1D convolution passes"""

    def __init__(self, size: int = 5, sigma: float = 1.0):
        if size < 3 or size % 2 == 0:
            raise ValueError("size must be od and >= 3")
        if sigma <= 0:
            raise ValueError("sigma must be >= 0")

        self.size = size
        self.sigma = sigma

        # Build the 1D bell curve once at startup, then use it as (k, 1) and (1, k)
        kernel = self._build_1d_kernel()
        self.kernel_v = kernel.reshape(size, 1)
        self.kernel_h = kernel.reshape(1, size)

    def _transform(self, frame: np.ndarray) -> np.ndarray:
        intermediate = _convolve(frame, self.kernel_h)
        return _convolve(intermediate, self.kernel_v)

    def _build_1d_kernel(self) -> np.ndarray:
        radius = self.size // 2
        x = np.arange(-radius, radius + 1, dtype=np.float32)
        kernel = np.exp(-(x ** 2) / (2.0 * (self.sigma ** 2)))
        return (kernel / kernel.sum()).astype(np.float32)

class Sobel(BaseFilter):
    """Sobel edge-detection filter, runs several times (Gx, Gy), combines"""

    LUMA_WEIGHTS = np.array([0.299, 0.587, 0.114], dtype=np.float32)
    GX = np.array([
        [-1, 0, 1],
        [-2, 0, 2],
        [-1, 0, 1]
    ], dtype=np.float32)
    GY = np.array([
        [-1, -2, -1],
        [ 0,  0,  0],
        [ 1,  2,  1]
    ], dtype=np.float32)

    def _transform(self, frame: np.ndarray) -> np.ndarray:
        gray = np.dot(frame[..., :3], self.LUMA_WEIGHTS)
        gx = _convolve(gray, self.GX)
        gy = _convolve(gray, self.GY)
        return np.hypot(gx, gy)

class Median(BaseFilter):
    """Median filter: replaces target pixel with its neighbors median"""

    def __init__(self, size: int = 3):
        if size < 3 or size % 2 == 0:
            raise ValueError("size must be odd an >= 3")
        self.size = size

    def _transform(self, frame: np.ndarray) -> np.ndarray:
        pad = self.size // 2
        output = np.empty_like(frame, dtype=np.float32)

        for c in range(frame.shape[2]):
            padded = np.pad(frame[..., c], ((pad, pad), (pad, pad)), mode="edge")
            windows = sliding_window_view(padded, (self.size, self.size))
            output[..., c] = np.median(windows, axis=(-2, -1))

        return output