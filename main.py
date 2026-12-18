import sys
import logging

from filters import apply_filter_chain, init_filters
from processor import logger, cli
from processor.video_io import VideoDecoder, VideoEncoder

if __name__ == "__main__":
    try:
        config = cli.parse_args()
        filters = init_filters(config.FILTERS)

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
            f"\n"
        )

        with VideoDecoder(config.SOURCE_PATH) as decoder:
            log.info(
                f"\n\t-=> DIMENSIONS: {decoder.meta.WIDTH} x {decoder.meta.HEIGHT}"
                f"\n\t-=> AVG_RATE: {decoder.meta.AVG_RATE}"
                f"\n\t-=> DURATION: {decoder.meta.DURATION}"
                f"\n\t-=> TOTAL FRAME COUNT: {decoder.meta.FRAME_COUNT}"
                f"\n"
            )
            with VideoEncoder(config.DESTINATION_PATH, decoder.meta) as encoder:
                for pos, frame in decoder:
                    frame = apply_filter_chain(filters, frame, pos)
                    encoder.write_frame(frame)

    except ValueError | Exception as e:
        print(e)
        sys.exit(1)
