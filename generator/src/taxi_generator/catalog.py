from __future__ import annotations
import random
from datetime import date, timedelta
from taxi_generator.models import Driver, Tariff
REFERENCE_DATE = date(2025, 1, 1)
MALE_FIRST_NAMES = [
    "Алишер", "Рустам", "Бахтиёр", "Жасур", "Улугбек", "Азамат","Марат",
            "Тимур", "Бекзод", "Фарход", "Ильдар", "Рашид", "Фаррух","Мастурбек","Мамутрахал",]
FEMALE_FIRST_NAMES = ["Гульнара", "Динара", "Зарина", "Малика", "Айгуль","Дилара","Айнура",]
MALE_SURNAMES = [
    "Каримов", "Рахимов", "Юсупов", "Исмаилов", "Хасанов", "Абдуллаев",
    "Набиев", "Мирзаев", "Алиев", "Салимов", "Назаров", "Шарипов","Суворов",
]
MALE_PATRONYMICS = [
     "Рустамович", "Бахтиёрович", "Азаматович", "Тимурович",
            "Ильдарович", "Рашидович", "Алишерович", "Фарходович",
]
CAR_MODELS = {
    "Эконом": ["Hyundai Solaris", "Kia Rio", "Skoda Rapid", "Lada Vesta", "Volkswagen Polo", "Toyota Vitz","Honda Vezel"],
    "Комфорт": ["Toyota Camry", "Kia K5", "Skoda Octavia", "Hyundai Sonata", "Mazda 6"],
    "Бизнес": ["Mercedes E-Class", "BMW 5 Series", "Audi A6", "Lexus ES","Belyak IgoR"],
}
CLASS_NAMES = ["Эконом", "Комфорт", "Бизнес"]
CLASS_WEIGHTS = [0.60, 0.30, 0.10]

PLATE_LETTERS = "АВЕКМНОРСТУХ"
# Города. price_multiplier - во сколько раз цены дороже базовых (Владивосток = 1.0).
# weight - доля водителей (а значит, и поездок) в городе.
CITIES = {
    "Москва": {
        "price_multiplier": 1.6, "weight": 0.35,
        "plate_regions": ["77", "177", "777"], "license_region": "77",
    },
    "Санкт-Петербург": {
        "price_multiplier": 1.35, "weight": 0.20,
        "plate_regions": ["78", "178"], "license_region": "78",
    },
    "Новосибирск": {
        "price_multiplier": 1.0, "weight": 0.15,
        "plate_regions": ["54", "154"], "license_region": "54",
    },
    "Хабаровск": {
        "price_multiplier": 0.95, "weight": 0.10,
        "plate_regions": ["27"], "license_region": "27",
    },
    "Владивосток": {
        "price_multiplier": 1.0, "weight": 0.20,
        "plate_regions": ["25", "125"], "license_region": "25",
    },
}
CITY_NAMES = list(CITIES)
CITY_WEIGHTS = [CITIES[name]["weight"] for name in CITY_NAMES]

# Базовые тарифы: (название, цена за км, цена посадки, минимальная стоимость)
BASE_TARIFFS = [
    ("Эконом", 18.0, 99.0, 199.0),
    ("Комфорт", 24.0, 149.0, 299.0),
    ("Бизнес", 38.0, 249.0, 499.0),
]
PHONE_CODES = ["914", "924", "984", "902"]

def build_tariffs() -> list[Tariff]:
    tariffs: list[Tariff] = []
    tariff_id = 1
    for city, info in CITIES.items():
        k = info["price_multiplier"]
        for name, price_per_km, base_fare, min_fare in BASE_TARIFFS:
            tariffs.append(
                Tariff(
                    tariff_id=tariff_id,
                    name=name,
                    price_per_km=round(price_per_km * k, 1),
                    base_fare=float(round(base_fare * k)),
                    min_fare=float(round(min_fare * k)),
                    demand_coefficient=1.0,
                    city=city,
                )
            )
            tariff_id += 1
    return tariffs


def _full_name(rng: random.Random) -> str:
    surname = rng.choice(MALE_SURNAMES)
    patronymic = rng.choice(MALE_PATRONYMICS)
    if rng.random() < 0.9:  # 90% водителей - мужчины
        return f"{surname} {rng.choice(MALE_FIRST_NAMES)} {patronymic}"
    return f"{surname}а {rng.choice(FEMALE_FIRST_NAMES)} {patronymic[:-2]}на"

def _phone(rng: random.Random) -> str:
    n = rng.randint(0, 9_999_999)
    return f"+7 {rng.choice(PHONE_CODES)} {n // 10000:03d}-{n // 100 % 100:02d}-{n % 100:02d}"

def _plate(rng: random.Random, regions: list[str]) -> str:
    letters = "".join(rng.choice(PLATE_LETTERS) for _ in range(3))
    return f"{letters[0]}{rng.randint(0, 999):03d}{letters[1:]}{rng.choice(regions)}"


def _license(rng: random.Random, region: str) -> str:
    return f"{region} {rng.randint(0, 99):02d} {rng.randint(0, 999_999):06d}"

def generate_drivers(count: int, rng: random.Random) -> list[Driver]:
    drivers: list[Driver] = []
    used_plates: set[str] = set()
    used_licenses: set[str] = set()
    for driver_id in range(1, count + 1):
        car_class = rng.choices(CLASS_NAMES, weights=CLASS_WEIGHTS)[0]
        city = rng.choices(CITY_NAMES, weights=CITY_WEIGHTS)[0]
        city_info = CITIES[city]
        plate = _plate(rng, city_info["plate_regions"])
        while plate in used_plates:
            plate = _plate(rng, city_info["plate_regions"])
        used_plates.add(plate)

        license_number = _license(rng, city_info["license_region"])
        while license_number in used_licenses:
            license_number = _license(rng, city_info["license_region"])
        used_licenses.add(license_number)

        hired_at = REFERENCE_DATE - timedelta(days=rng.randint(30, 6 * 365))
        years_in_company = (REFERENCE_DATE - hired_at).days // 365
        experience_years = rng.randint(1, 15) + years_in_company

        rating = round(min(5.0, max(3.5, rng.gauss(4.7, 0.25))), 2)

        drivers.append(
            Driver(
                driver_id=driver_id,
                full_name=_full_name(rng),
                phone=_phone(rng),
                license_number=license_number,
                rating=rating,
                experience_years=experience_years,
                hired_at=hired_at,
                car_model=rng.choice(CAR_MODELS[car_class]),
                plate_number=plate,
                car_class=car_class,
                city=city,
            )
        )
    return drivers