"""Главный цикл: сначала бэкфилл (история), потом realtime (живой поток)."""
from __future__ import annotations

import logging
import random
import threading
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from taxi_generator.anomalies import AnomalyCalendar
from taxi_generator.catalog import CITY_NAMES, build_tariffs, generate_drivers
from taxi_generator.config import Settings
from taxi_generator.intensity import iter_orders
from taxi_generator.models import Trip
from taxi_generator.trip import generate_trip, index_tariffs

log = logging.getLogger(__name__)

# Приёмник батча: любая функция, которая принимает список поездок.
Sink = Callable[[list[Trip]], None]

BACKFILL_CHUNK = timedelta(days=1)  # один батч истории = час


def utc_now() -> datetime:
    """Текущее время UTC без микросекунд и без tzinfo (как во всём проекте)."""
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


class TripFactory:
    """Знает, как создать все поездки за промежуток времени."""

    def __init__(self, settings: Settings) -> None:
        self._rate = settings.base_rate
        self._rng = random.Random(settings.seed)
        self.drivers = generate_drivers(settings.drivers_count, self._rng)
        self.tariffs = build_tariffs()
        self._tariff_index = index_tariffs(self.tariffs)
        self._calendar = AnomalyCalendar(settings.seed)
        self._by_city = {c: [d for d in self.drivers if d.city == c] for c in CITY_NAMES}
        empty = [c for c, drivers in self._by_city.items() if not drivers]
        if empty:
            raise ValueError(f"Нет водителей в городах {empty}: увеличь GENERATOR_DRIVERS_COUNT")

    def trips_between(self, start: datetime, end: datetime) -> list[Trip]:
        """Все поездки, заказанные в промежутке [start, end)."""
        return [
            generate_trip(self._rng, moment, self._by_city[city], self._tariff_index, self._calendar)
            for moment, city in iter_orders(self._rng, start, end, self._rate, self._calendar)
        ]


def run(
    settings: Settings,
    factory: TripFactory,
    sink: Sink,
    stop: threading.Event,
    now: Callable[[], datetime] = utc_now,
) -> None:
    # --- Фаза 1: бэкфилл. Идём от (сейчас - N дней) до «сейчас» кусочками по часу ---

    backfill_end = now()
    cursor = settings.backfill_start
    log.info("Бэкфилл: %s -> %s", cursor, backfill_end)
    total = 0
    while cursor < backfill_end and not stop.is_set():
        chunk_end = min(cursor + BACKFILL_CHUNK, backfill_end)
        batch = factory.trips_between(cursor, chunk_end)
        sink(batch)
        total += len(batch)
        cursor = chunk_end
        if cursor.day == 1 or cursor >= backfill_end:  # лог раз в месяц
            log.info("Бэкфилл: дошли до %s (всего %d поездок)", cursor, total)
    log.info("Бэкфилл закончен: %d поездок", total)

    # --- Фаза 2: realtime. Каждые interval секунд генерируем то, что «набежало» ---
    last = cursor
    while not stop.is_set():
        current = now()
        batch = factory.trips_between(last, current)
        if batch:
            sink(batch)
            log.info("Realtime: +%d поездок (до %s)", len(batch), current)
        last = current
        stop.wait(settings.interval_seconds)  # спит, но просыпается сразу при stop.set()
    log.info("Остановлено по сигналу, до свидания.")