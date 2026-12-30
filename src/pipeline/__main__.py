import logging


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    logger.info("Pipeline started")


if __name__ == "__main__":
    logger = logging.getLogger(__name__)
    main()
