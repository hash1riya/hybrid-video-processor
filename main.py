import logging
import sys

from processor import cli, logger
from processor.pipeline import run_pipeline


def main() -> None:
    cfg = cli.parse_args()

    logger.setup_logger(cfg.LOG_PATH)
    log = logging.getLogger(__name__)

    log.info(
        f"\n\t-=> STUDENT: {cfg.STUDENT_NAME} / {cfg.STUDENT_ID}"
        f"\n\t-=> SOURCE FILE: {cfg.SOURCE_PATH}"
        f"\n\t-=> DESTINATION FILE: {cfg.DESTINATION_PATH}"
        f"\n\t-=> LOG FILE: {cfg.LOG_PATH}"
        f"\n\t-=> FILTERS: {cfg.FILTERS}"
        f"\n\t-=> BUFFER_SIZE: {cfg.BUFFER_SIZE}"
        f"\n\t-=> WORKERS: {cfg.WORKERS}"
        f"\n"
    )

    stats = run_pipeline(cfg)

    log.info(
        f"\n\t-=> STATUS: COMPLETED"
        f"\n\t-=> FRAMES PROCESSED: {stats.frames_processed}"
        f"\n\t-=> ELAPSED TIME: {stats.elapsed_seconds:.2f} s"
        f"\n\t-=> AVERAGE SPEED: {stats.fps:.2f} FPS"
        f"\n"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        if logging.getLogger().hasHandlers():
            logging.getLogger("main").exception("-=> Pipeline failed: %s", e)
        else:
            print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)