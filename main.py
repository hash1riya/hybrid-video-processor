import sys

import filters
from processor import logger, cli
from processor.video_io import VideoDecoder, VideoEncoder

if __name__ == "__main__":
    try:
        cfg = cli.parse_args()
        filter_chain = filters.build_filters(cfg.FILTERS)

        logger.setup_logger(cfg.LOG_PATH)
        logger.logmsg(
            f"\n\t-=> STUDENT: {cfg.STUDENT_NAME} / {cfg.STUDENT_ID}"
            f"\n\t-=> SOURCE FILE: {cfg.SOURCE_PATH}"
            f"\n\t-=> DESTINATION FILE: {cfg.DESTINATION_PATH}"
            f"\n\t-=> LOG FILE: {cfg.LOG_PATH}"
            f"\n\t-=> FILTERS: {cfg.FILTERS}"
            f"\n\t-=> BUFFER_SIZE: {cfg.BUFFER_SIZE}"
            f"\n\t-=> WORKERS: {cfg.WORKERS}"
            f"\n"
        )

        with VideoDecoder(cfg.SOURCE_PATH) as decoder:
            logger.logmsg(
                f"\n\t-=> DIMENSIONS: {decoder.meta.WIDTH} x {decoder.meta.HEIGHT}"
                f"\n\t-=> AVG_RATE: {float(decoder.meta.AVG_RATE)}"
                f"\n\t-=> DURATION: {decoder.meta.DURATION}"
                f"\n\t-=> TOTAL FRAME COUNT: {decoder.meta.FRAME_COUNT}"
                f"\n"
            )
            with VideoEncoder(cfg.DESTINATION_PATH, decoder.meta) as encoder:
                for pos, frame in decoder:
                    frame = filters.apply_filter_chain(filter_chain, frame, pos)
                    encoder.write_frame(frame)

    except ValueError | Exception as e:
        print(e)
        sys.exit(1)
