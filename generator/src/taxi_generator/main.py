from __future__ import annotations

import logging
import signal
import threading

from taxi_generator.config import Settings
from taxi_generator.models import Trip
from taxi_generator.service import TripFactory, run


def print_sink(batch: list[Trip]) -> None:
    """Временная заглушка: ничего не пишет (в уроке 4 заменим на ClickHouse)."""
    return None


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s")
    settings = Settings.from_env()
    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda signum, frame: stop.set())   # Ctrl+C
    signal.signal(signal.SIGTERM, lambda signum, frame: stop.set())  # docker stop
    run(settings, TripFactory(settings), print_sink, stop)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())