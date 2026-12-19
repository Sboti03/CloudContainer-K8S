
import os
import signal
import sys
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)


def handle_sigterm(signum, frame):
    logging.info("SIGTERM received, shutting down")
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, handle_sigterm)
    mode = os.getenv("APP_MODE", "server")

    match mode:
        case "server":
            from server import run
            run()

        case "load-generator":
            from load_generator import run
            run()

        case _:
            raise ValueError(f"Unknown APP_MODE: {mode}")
