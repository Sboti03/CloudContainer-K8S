
import os
import time
import logging
import requests

from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


def run():
    backend_url = os.environ["BACKEND_URL"].rstrip("/")
    interval = float(os.environ["REQUEST_INTERVAL"])
    duration = float(os.environ["COMPUTE_DURATION"])
    concurrency = int(os.environ["CONCURRENT_REQUESTS"])

    if interval < 0 or not 0 <= duration <= 15 or concurrency < 1:
        raise ValueError("Invalid load generator configuration")

    logger.info(
        "Starting load generator: url=%s interval=%s "
        "duration=%s concurrency=%s",
        backend_url,
        interval,
        duration,
        concurrency
    )

    def send_request():
        try:
            response = requests.get(
                f"{backend_url}/api/compute",
                params={"seconds": duration},
                timeout=(3, 60)
            )

            response.raise_for_status()
            logger.info("Response: %s", response.json())

        except (requests.RequestException, ValueError) as error:
            logger.error("Request failed: %s", error)

    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        while True:
            futures = [
                executor.submit(send_request)
                for _ in range(concurrency)
            ]

            for future in futures:
                future.result()

            time.sleep(interval)
