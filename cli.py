import argparse
from os import cpu_count
from pathlib import Path

from config import AppConfig

def parse_args() -> AppConfig:
    """Parses command line arguments and return AppConfig"""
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
        default="./output.mp4",
        help="Destination path"
    )
    parser.add_argument(
        "-l", "--log",
        type=str,
        default="./logs.txt",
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

    source_path = Path(args.source)

    if not source_path.exists():
        raise ValueError("Source path does not exist")
    elif source_path.is_dir():
        raise ValueError("Source path is a directory")

    destination_path = Path(args.destination)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    log_path = Path(args.log)

    return AppConfig(
        source_path=source_path,
        destination_path=destination_path,
        log_path=log_path,
        filters=args.filters,
        buffer_size=args.buffer_size,
        workers=args.workers
    )