"""Аномалии: редкие события, которые нарушают обычную картину данных."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from taxi_generator.catalog import CITY_NAMES

STORM_PROB_PER_CITY_DAY = 0.010      # шанс непогоды в городе в течение суток
OUTAGE_PROB_PER_CITY_DAY = 0.004     # шанс сбоя приложения в городе в течение суток
ROADWORKS_PROB_PER_CITY_DAY = 0.006  # шанс начала ремонта дороги в городе в течение суток

MAX_EVENT_DAYS = 3  # самое длинное событие (ремонт) идёт до 3 суток


@dataclass(frozen=True, slots=True)
class Anomaly:
    """Одно аномальное событие в одном городе."""
    kind: str          # "storm" - непогода, "outage" - сбой, "road_works" - ремонт дороги
    city: str
    start: datetime
    end: datetime
    demand: float      # во сколько раз меняется число заказов
    price: float       # во сколько раз меняется цена
    duration: float    # во сколько раз меняется время в пути (пробки)
    distance: float    # во сколько раз меняется расстояние (объезды)


class AnomalyCalendar:
    """Календарь аномалий. Для одного seed всегда одинаковый, в любом порядке запросов."""

    def __init__(self, seed: int) -> None:
        self._seed = seed
        self._cache: dict[date, list[Anomaly]] = {}

    def _events_of_day(self, day: date) -> list[Anomaly]:
        """События, которые НАЧИНАЮТСЯ в этот день."""
        if day in self._cache:
            return self._cache[day]

        # У каждого дня свой генератор: результат не зависит от порядка вызовов
        rng = random.Random(f"{self._seed}:{day.isoformat()}")
        midnight = datetime.combine(day, time(0, 0))
        events: list[Anomaly] = []

        for city in CITY_NAMES:
            if rng.random() < STORM_PROB_PER_CITY_DAY:
                start = midnight + timedelta(hours=rng.uniform(6, 20))
                end = start + timedelta(hours=rng.uniform(2, 6))
                events.append(
                    Anomaly(
                        kind="storm",
                        city=city,
                        start=start.replace(microsecond=0),
                        end=end.replace(microsecond=0),
                        demand=round(rng.uniform(2.0, 3.0), 2),
                        price=round(rng.uniform(1.3, 1.8), 2),
                        duration=round(rng.uniform(1.3, 1.8), 2),
                        distance=1.0,
                    )
                )
            if rng.random() < OUTAGE_PROB_PER_CITY_DAY:
                start = midnight + timedelta(hours=rng.uniform(0, 22))
                end = start + timedelta(hours=rng.uniform(1, 3))
                events.append(
                    Anomaly(
                        kind="outage",
                        city=city,
                        start=start.replace(microsecond=0),
                        end=end.replace(microsecond=0),
                        demand=0.05,
                        price=1.0,
                        duration=1.0,
                        distance=1.0,
                    )
                )

        # Ремонт дороги - отдельным циклом после остальных, чтобы не менять
        # расписание непогоды и сбоев, которое мы уже получили
        for city in CITY_NAMES:
            if rng.random() < ROADWORKS_PROB_PER_CITY_DAY:
                start = midnight + timedelta(hours=6)
                end = start + timedelta(hours=rng.uniform(24, 72))  # от 1 до 3 суток
                events.append(
                    Anomaly(
                        kind="road_works",
                        city=city,
                        start=start,
                        end=end.replace(microsecond=0),
                        demand=1.0,
                        price=round(rng.uniform(1.1, 1.25), 2),
                        duration=round(rng.uniform(1.2, 1.5), 2),
                        distance=round(rng.uniform(1.2, 1.5), 2),
                    )
                )

        self._cache[day] = events
        return events

    def active(self, moment: datetime, city: str) -> list[Anomaly]:
        """Аномалии, которые действуют в городе в этот момент."""
        # событие могло начаться несколько дней назад (ремонт идёт до 3 суток)
        events: list[Anomaly] = []
        for days_back in range(MAX_EVENT_DAYS + 1):
            events += self._events_of_day(moment.date() - timedelta(days=days_back))
        return [e for e in events if e.city == city and e.start <= moment < e.end]

    def demand_multiplier(self, moment: datetime, city: str) -> float:
        result = 1.0
        for event in self.active(moment, city):
            result *= event.demand
        return result

    def price_multiplier(self, moment: datetime, city: str) -> float:
        result = 1.0
        for event in self.active(moment, city):
            result *= event.price
        return result

    def duration_multiplier(self, moment: datetime, city: str) -> float:
        result = 1.0
        for event in self.active(moment, city):
            result *= event.duration
        return result

    def distance_multiplier(self, moment: datetime, city: str) -> float:
        result = 1.0
        for event in self.active(moment, city):
            result *= event.distance
        return result

    def between(self, start: datetime, end: datetime) -> list[Anomaly]:
        """Все аномалии, начавшиеся в промежутке [start, end). Удобно для проверки."""
        found: list[Anomaly] = []
        day = start.date()
        while day <= end.date():
            found.extend(e for e in self._events_of_day(day) if start <= e.start < end)
            day += timedelta(days=1)
        return sorted(found, key=lambda e: e.start)