import argparse
from os import cpu_count
from pathlib import Path

from processor.models import AppConfig
from filters import FILTER_REGISTRY


def parse_args() -> AppConfig:
    """Command line arguments parser that returns AppConfig."""

    parser = argparse.ArgumentParser("Video processor pipeline")

    parser.add_argument(
        "-s", "--source",
        type=str,
        required=True,
        help="Source path"
    )
    parser.add_argument(
        "-d", "--destination",
        type=str,
        default="./data/output/output.mp4",
        help="Destination path"
    )
    parser.add_argument(
        "-l", "--log",
        type=str,
        default="./data/logs/logs.txt",
        help="Log file path"
    )
    parser.add_argument(
        "-f", "--filters",
        type=str,
        nargs="+",
        required=True,
        help="List of filters that will be applied to the video"
    )
    parser.add_argument(
        "-w", "--workers",
        type=int,
        default=cpu_count(),
        help="Number of worker processes"
    )
    parser.add_argument(
        "-b", "--buffer_size",
        type=int,
        default=50,
        help="Size of the buffer used for video processing"
    )

    args = parser.parse_args()

    if args.workers < 1:
        raise ValueError("Number of worker processes is incorrect")
    elif args.buffer_size < 1:
        raise ValueError("Buffer size is incorrect")
    for f in args.filters:
        if f not in FILTER_REGISTRY.keys():
            raise ValueError(f"{f} is not a valid filter")

    source_path = Path(args.source)

    if not source_path.exists():
        raise ValueError("Source path does not exist")
    elif source_path.is_dir():
        raise ValueError("Source path is a directory")

    destination_path = Path(args.destination)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    log_path = Path(args.log)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    return AppConfig(
        STUDENT_NAME="DANIIL DROK",
        STUDENT_ID=47646,
        SOURCE_PATH=source_path,
        DESTINATION_PATH=destination_path,
        LOG_PATH=log_path,
        FILTERS=args.filters,
        BUFFER_SIZE=args.buffer_size,
        WORKERS=args.workers
    )