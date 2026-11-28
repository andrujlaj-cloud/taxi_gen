from __future__ import annotations
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

@dataclass(frozen=True, slots=True)
class Driver: #Справочник водители
    driver_id: int
    full_name: str
    phone: str
    license_number: str
    rating: float
    experience_years: int
    hired_at: date
    car_model: str
    plate_number: str
    car_class: str
    city: str

@dataclass(frozen=True, slots=True)
class Tariff:
    tariff_id: int
    name: str
    price_per_km: float
    base_fare: float         # цена посадки
    min_fare: float          # минимальная стоимость поездки
    demand_coefficient: float
    city: str

@dataclass(frozen=True, slots=True)
class Trip:
    trip_id: UUID
    driver_id: int           # связь со справочником водителей
    tariff_id: int           # связь со справочником тарифов
    pickup: str              # откуда
    dropoff: str             # куда
    distance_km: float
    duration_min: float
    ordered_at: datetime     # когда заказали
    finished_at: datetime    # когда завершили (или отменили)
    price: float
    passenger_rating: int | None   # оценка пассажира; у отменённых поездок None
    payment_method: str
    status: str
    city: str
    # Завершена / Отменена_пассажиром / Отменена_водителем
