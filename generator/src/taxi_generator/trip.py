
from __future__ import annotations

import random
import uuid
from datetime import datetime, timedelta

from taxi_generator.geo import pick_district, route_distance_km
from taxi_generator.models import Driver, Tariff, Trip

PAYMENT_METHODS = ["Карта", "Наличные", "СБП"]
PAYMENT_WEIGHTS = [0.55, 0.30, 0.15]

STATUSES = ["Завершена", "Отменена_пассажиром", "Отменена_водителем"]
STATUS_WEIGHTS = [0.90, 0.07, 0.03]

def index_tariffs(tariffs: list[Tariff]) -> dict[tuple[str, str], Tariff]:
    return {(t.city, t.name): t for t in tariffs}

def calc_price(tariff: Tariff, distance_km: float) -> float:
    price = max(tariff.min_fare, tariff.base_fare + tariff.price_per_km * distance_km) #цена = макс(минимум, посадка+ценазакм*км)
    return float(round(price * tariff.demand_coefficient)) #умножаем на коэф спроса


def calc_duration_min(rng: random.Random, distance_km: float) -> float:
    if distance_km > 20:  # загородная трасса - едем быстро
        speed_kmh = rng.uniform(60, 100)
    else:  # город: пробки, светофоры
        speed_kmh = min(40.0, max(15.0, rng.gauss(26, 5)))
    return round(distance_km / speed_kmh * 60, 1)

def calc_passenger_rating(rng: random.Random, driver: Driver) -> int:
    return int(min(5, max(1, round(rng.gauss(driver.rating, 0.7)))))

def generate_trip(
    rng: random.Random,
    ordered_at: datetime,
    drivers: list[Driver],
    tariff_index: dict[tuple[str, str], Tariff],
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
        duration_min = calc_duration_min(rng, distance_km)
        wait_min = rng.uniform(2, 10)  # подача машины
        finished_at = ordered_at + timedelta(minutes=wait_min + duration_min)
        price = calc_price(tariff, distance_km)
        rating: int | None = calc_passenger_rating(rng, driver)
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