"""Генерация одной поездки."""

from __future__ import annotations

import random
import uuid
from datetime import datetime, timedelta

from taxi_generator.anomalies import AnomalyCalendar
from taxi_generator.geo import pick_district, route_distance_km
from taxi_generator.models import Driver, Tariff, Trip

PAYMENT_METHODS = ["Карта", "Наличные", "СБП"]
PAYMENT_WEIGHTS = [0.55, 0.30, 0.15]

STATUSES = ["Завершена", "Отменена_пассажиром", "Отменена_водителем"]
STATUS_WEIGHTS = [0.90, 0.07, 0.03]

# Аномалии отдельных поездок
DISHONEST_DRIVER_EVERY = 20       # каждый 20-й водитель (id 20, 40, ...) возит кружным путём
DETOUR_PROB_DISHONEST = 0.20      # такой водитель "ошибается маршрутом" в 20% поездок
DETOUR_PROB_HONEST = 0.003        # остальные - случайно, очень редко
ACCIDENT_PROBABILITY = 0.0007     # шанс аварии во время поездки


def index_tariffs(tariffs: list[Tariff]) -> dict[tuple[str, str], Tariff]:
    """Словарь для быстрого поиска тарифа: (город, название) -> тариф."""
    return {(t.city, t.name): t for t in tariffs}


def calc_price(tariff: Tariff, distance_km: float, surge: float = 1.0) -> float:
    """Цена = max(минимум, посадка + цена_за_км * км) * коэффициент спроса * surge.

    surge - временная надбавка из-за аномалии (1.0 = без надбавки).
    """
    price = max(tariff.min_fare, tariff.base_fare + tariff.price_per_km * distance_km)
    return float(round(price * tariff.demand_coefficient * surge))


def calc_duration_min(rng: random.Random, distance_km: float) -> float:
    """Время в пути: расстояние / скорость."""
    if distance_km > 20:  # загородная трасса - едем быстро
        speed_kmh = rng.uniform(45, 65)
    else:  # город: пробки, светофоры
        speed_kmh = min(40.0, max(15.0, rng.gauss(26, 5)))
    return round(distance_km / speed_kmh * 60, 1)


def calc_passenger_rating(rng: random.Random, driver: Driver) -> int:
    """Оценка пассажира: чаще всего близка к рейтингу водителя."""
    return int(min(5, max(1, round(rng.gauss(driver.rating, 0.7)))))


def generate_trip(
    rng: random.Random,
    ordered_at: datetime,
    drivers: list[Driver],
    tariff_index: dict[tuple[str, str], Tariff],
    calendar: AnomalyCalendar | None = None,
) -> Trip:
    """Создаёт одну поездку, заказанную в момент ordered_at."""
    driver = rng.choice(drivers)
    tariff = tariff_index[(driver.city, driver.car_class)]
    pickup = pick_district(rng, driver.city)
    dropoff = pick_district(rng, driver.city)
    status = rng.choices(STATUSES, weights=STATUS_WEIGHTS)[0]
    payment_method = rng.choices(PAYMENT_METHODS, weights=PAYMENT_WEIGHTS)[0]
    # uuid4() не подходит: он берёт случайность из ОС и ломает воспроизводимость
    trip_id = uuid.UUID(int=rng.getrandbits(128), version=4)

    if status == "Завершена":
        distance_km = route_distance_km(rng, pickup, dropoff)
        surge = 1.0
        traffic = 1.0
        if calendar is not None:  # непогода и ремонт: объезды, пробки, цены выше
            distance_km = round(distance_km * calendar.distance_multiplier(ordered_at, driver.city), 1)
            surge = calendar.price_multiplier(ordered_at, driver.city)
            traffic = calendar.duration_multiplier(ordered_at, driver.city)
        planned_distance_km = distance_km  # по нему считается цена: её фиксируют при заказе

        # Водитель поехал не тем путём: проехали больше и дольше, а цена прежняя
        is_dishonest = driver.driver_id % DISHONEST_DRIVER_EVERY == 0
        detour_prob = DETOUR_PROB_DISHONEST if is_dishonest else DETOUR_PROB_HONEST
        took_detour = rng.random() < detour_prob
        if took_detour:
            distance_km = round(distance_km * rng.uniform(1.4, 2.0), 1)

        duration_min = round(calc_duration_min(rng, distance_km) * traffic, 1)

        # Авария: долго ждали ГИБДД, поездка затянулась (и будет бесплатной)
        had_accident = rng.random() < ACCIDENT_PROBABILITY
        if had_accident:
            duration_min = round(duration_min + rng.uniform(30, 120), 1)

        wait_min = rng.uniform(2, 10)  # подача машины
        finished_at = ordered_at + timedelta(minutes=wait_min + duration_min)
        price = calc_price(tariff, planned_distance_km, surge)
        if had_accident:  # при аварии поездка бесплатная
            price = 0.0

        rating: int | None = calc_passenger_rating(rng, driver)
        if took_detour:  # пассажир заметил кружной путь
            rating = min(rating, rng.randint(1, 3))
        if had_accident:
            rating = rng.randint(1, 2)
    else:  # отменена: поездки не было
        distance_km = 0.0
        duration_min = 0.0
        price = 0.0
        rating = None
        finished_at = ordered_at + timedelta(minutes=rng.uniform(1, 6))

    return Trip(
        trip_id=trip_id,
        driver_id=driver.driver_id,
        tariff_id=tariff.tariff_id,
        pickup=pickup.name,
        dropoff=dropoff.name,
        distance_km=distance_km,
        duration_min=duration_min,
        ordered_at=ordered_at,
        finished_at=finished_at.replace(microsecond=0),
        price=price,
        passenger_rating=rating,
        payment_method=payment_method,
        status=status,
        city=driver.city,
    )