"""Интенсивность заказов: как часто приходят заказы в конкретный момент времени."""

from __future__ import annotations

import random
from collections.abc import Iterator
from datetime import datetime, timedelta

from taxi_generator.anomalies import AnomalyCalendar
from taxi_generator.catalog import CITY_NAMES, CITY_WEIGHTS

# Профиль по часам суток: во сколько раз заказов больше или меньше среднего.
# Два пика: утро (едут на работу) и вечер (возвращаются), ночью затишье.
_RAW_HOURLY = [
    0.35, 0.25, 0.18, 0.15, 0.20, 0.35,  # 00:00 - 05:59
    0.70, 1.30, 1.80, 1.50, 1.10, 1.00,  # 06:00 - 11:59
    1.10, 1.10, 1.00, 1.10, 1.30, 1.70,  # 12:00 - 17:59
    1.90, 1.60, 1.30, 1.10, 0.80, 0.55,  # 18:00 - 23:59
]
# Нормируем: среднее значение профиля становится равным 1.0
HOURLY_PROFILE = [v / (sum(_RAW_HOURLY) / 24) for v in _RAW_HOURLY]

# Дни недели (пн ... вс): в пятницу и субботу ездят больше
_RAW_WEEKDAY = [0.95, 0.95, 1.00, 1.00, 1.15, 1.25, 1.00]
WEEKDAY_FACTORS = [v / (sum(_RAW_WEEKDAY) / 7) for v in _RAW_WEEKDAY]

TREND_START = datetime(2025, 1, 1)  # с этой даты начинаем считать тренд
TREND_PER_YEAR = 0.25  # рост числа заказов: +25% в год


def hourly_factor(moment: datetime) -> float:
    """Множитель по времени суток. Между часами плавно переходим (интерполяция)."""
    hour = moment.hour + moment.minute / 60 + moment.second / 3600
    i = int(hour)
    frac = hour - i
    return HOURLY_PROFILE[i] * (1 - frac) + HOURLY_PROFILE[(i + 1) % 24] * frac


def weekday_factor(moment: datetime) -> float:
    return WEEKDAY_FACTORS[moment.weekday()]  # weekday(): 0 = понедельник


def trend_factor(moment: datetime) -> float:
    """Медленный рост: 1.0 на старте, дальше +TREND_PER_YEAR за каждый год."""
    years = (moment - TREND_START).total_seconds() / (365 * 24 * 3600)
    return 1 + TREND_PER_YEAR * years


def orders_per_minute(moment: datetime, base_rate: float) -> float:
    """Сколько заказов в минуту по всей сети в момент moment.

    base_rate - средняя интенсивность на старте (заказов в минуту).
    """
    return base_rate * hourly_factor(moment) * weekday_factor(moment) * trend_factor(moment)


def next_order_time(rng: random.Random, moment: datetime, base_rate: float) -> datetime:
    """Когда придёт следующий заказ после момента moment."""
    rate = orders_per_minute(moment, base_rate)
    gap_minutes = rng.expovariate(rate)  # случайный промежуток, в среднем 1/rate минут
    return moment + timedelta(minutes=gap_minutes)


def iter_orders(
        rng: random.Random,
        start: datetime,
        end: datetime,
        base_rate: float,
        calendar: AnomalyCalendar | None = None,
) -> Iterator[tuple[datetime, str]]:
    """Выдаёт по одному заказу (время, город) в промежутке [start, end).

    calendar - календарь аномалий; None означает «без аномалий».
    """
    moment = start
    while True:
        # интенсивность каждого города = общая * доля города * множитель аномалии
        total_rate = orders_per_minute(moment, base_rate)
        city_rates = [
            total_rate * weight * (calendar.demand_multiplier(moment, city) if calendar else 1.0)
            for city, weight in zip(CITY_NAMES, CITY_WEIGHTS)
        ]
        moment = moment + timedelta(minutes=rng.expovariate(sum(city_rates)))
        if moment >= end:
            return
        city = rng.choices(CITY_NAMES, weights=city_rates)[0]
        yield moment.replace(microsecond=0), city