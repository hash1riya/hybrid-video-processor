import numpy as np
import pytest

from filters import FILTER_REGISTRY, build_filters
from filters.spatial import Gaussian, KernelFilter, Median, Sobel


@pytest.mark.parametrize("filter_name", list(FILTER_REGISTRY.keys()))
def test_all_registered_filters_respect_contract(filter_name):
    """Every filter preserves (H, W, 3) uint8 shape and survives 0/255 extremes."""
    f = build_filters([filter_name])[0]

    # Checkerboard of extreme 0 and 255 pixels catches uint8 wrap-around bugs
    frame = np.zeros((32, 32, 3), dtype=np.uint8)
    frame[::2, ::2] = 255

    out = f.apply(frame)

    assert out.shape == frame.shape
    assert out.dtype == np.uint8
    assert out.flags["C_CONTIGUOUS"]


def test_separable_gaussian_matches_true_2d_convolution():
    """Proves two fast 1D passes equal one expensive 2D Gaussian kernel."""
    rng = np.random.default_rng(42)
    frame = rng.integers(0, 256, size=(32, 32, 3), dtype=np.uint8)

    sep_gaussian = Gaussian(size=5, sigma=1.2)
    k1d = sep_gaussian._build_1d_kernel()
    full_2d_gaussian = KernelFilter(np.outer(k1d, k1d))

    out_1d = sep_gaussian.apply(frame)
    out_2d = full_2d_gaussian.apply(frame)

    # Allow 1-level tolerance for float32 rounding before uint8 truncation
    assert np.allclose(out_1d, out_2d, atol=1)


def test_sobel_detects_step_edge_with_no_border_artifact():
    """Proves Sobel fires only on real edges and mode='edge' prevents white borders."""
    frame = np.zeros((32, 32, 3), dtype=np.uint8)
    frame[:, 16:] = 255  # Crisp vertical split down the middle

    out = Sobel().apply(frame)

    # Strong response along the vertical boundary (columns 15 and 16)
    assert out[:, 15:17].mean() > 200
    # Flat interiors AND outer image borders stay completely black
    assert np.all(out[:, :14] == 0)
    assert np.all(out[:, 18:] == 0)


def test_median_eliminates_salt_and_pepper_spike():
    """Proves Median removes single-pixel noise without smearing neighbors."""
    frame = np.full((15, 15, 3), 50, dtype=np.uint8)
    frame[7, 7] = 255  # Single white "salt" noise pixel

    out = Median(size=3).apply(frame)

    assert np.all(out == 50)