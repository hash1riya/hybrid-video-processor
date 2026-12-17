import sys
import logging

import cli
import logger

if __name__ == "__main__":
    try:
        config = cli.parse_args()
    except ValueError as e:
        print(e)
        sys.exit(1)

    logger.setup_logger(config.LOG_PATH)
    log = logging.getLogger(__name__)
    log.info(
        f"\n\t-=> STUDENT: {config.STUDENT_NAME} / {config.STUDENT_ID}"
        f"\n\t-=> SOURCE FILE: {config.SOURCE_PATH}"
        f"\n\t-=> DESTINATION FILE: {config.DESTINATION_PATH}"
        f"\n\t-=> LOG FILE: {config.LOG_PATH}"
        f"\n\t-=> FILTERS: {config.FILTERS}"
        f"\n\t-=> BUFFER_SIZE: {config.BUFFER_SIZE}"
        f"\n\t-=> WORKERS: {config.WORKERS}"
    )