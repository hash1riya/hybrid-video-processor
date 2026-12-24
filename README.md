<style>
  .full-width-table table {
    display: table;
    width: 100%;
  }
</style>

# Hybrid Video Processor

## Installation

1. **Prerequisites:** Python 3.10+
2. **Create and activate a virtual environment (recommended):**
  ```bash
    python -m venv .venv
    # Windows (PowerShell)
    .venv\Scripts\Activate.ps1
    # Linux / macOS
    source .venv/bin/activate
  ```
3. Install dependencies:
  ```bash
    python -m pip install -r requirements.txt
  ```

---

## Usage

### Example Commands

**Apply a single filter with 4 worker processes:**
```bash
python main.py -i input.mp4 -o output.mp4 -f grayscale -w 4
```

**Chain multiple filters sequentially (applied in the order given):**
```bash
python main.py -i input.mp4 -o output.mp4 -f gaussian sobel -w 4 -b 16
```

**Run with custom log output:**
```bash
python main.py -i input.mp4 -o output.mp4 -f sepia sharpen -w 4 -b 8 -l run.log
```

### Common CLI Options

<div class="full-width-table">

| Flag                  | Description                                               |
| :-                    | :-                                                        |
| `-i`, `--input`       | Path to the source video file                             |
| `-o`, `--output`      | Path for the processed output video file                  |
| `-f`, `--filters`     | One or more filter names to apply in sequence             |
| `-w`, `--workers`     | Number of worker processes in `ProcessPoolExecutor`       |
| `-b`, `--buffer-size` | Number of pre-allocated frame slots in `SharedMemoryPool` |
| `-l`, `--log`         | Path to the output log file                               |
| `-h`, `--help`        | Help message with all available flags                     |

</div>

---

## Available Filters

<div class="full-width-table">

| Filter Name | Type                 | Description |
| :-          | :-                   | :-          |
| `grayscale` | Point                | Converts RGB frames to 3-channel luminance (`0.2989 R + 0.5870 G + 0.1140 B`). |
| `sepia`     | Point                | Applies a $3 \times 3$ warm sepia color transformation matrix. |
| `sharpen`   | Spatial (Kernel)     | Enhances local contrast using a $3 \times 3$ sharpening kernel. |
| `box_blur`  | Spatial (Kernel)     | Averages neighboring pixels equally with a uniform kernel. |
| `emboss`    | Spatial (Kernel)     | Applies a directional $3 \times 3$ emboss kernel. |
| `gaussian`  | Spatial (Separable)  | Fast two-pass 1D vertical + 1D horizontal Gaussian blur. |
| `sobel`     | Spatial (Multi-pass) | Computes horizontal ($G_x$) and vertical ($G_y$) luminance gradients and combines them via $\sqrt{G_x^2 + G_y^2}$. |
| `median`    | Spatial (Non-linear) | Removes salt-and-pepper impulse noise using `sliding_window_view` and per-channel median filtering. |

</div>

---

## How the Pipeline Works

1. **Producer (Main Thread):** Streams decoded RGB frames from `VideoDecoder`, acquires a free slot index from `SharedMemoryPool`, copies the frame into shared RAM in-place, and submits the integer `slot_idx` to `ProcessPoolExecutor`.
2. **Workers (`ProcessPoolExecutor`):** Each worker attaches to the shared memory block and instantiates the requested filters **once** at startup (`init_worker`). For each frame, it runs `apply_filter_chain` and writes the result back into the same slot.
3. **Consumer (`VideoWriter` Thread):** Pulls `Future` objects from a bounded FIFO queue in submission order, waits for each frame to finish, encodes it directly from shared RAM via `VideoEncoder`, and returns `slot_idx` to the pool.

---

## Running Tests

Run the full `pytest` suite from the project root:

```bash
pytest -v
```

This verifies:
* Every registered filter's `(H, W, 3)` `uint8` output contract and edge cases.
* Mathematical equivalence between separable 1D Gaussian blur and full 2D convolution.
* End-to-end multi-worker video processing with strict FIFO frame ordering.