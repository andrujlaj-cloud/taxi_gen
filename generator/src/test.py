import random
from collections import Counter, defaultdict
from datetime import datetime
from statistics import mean

from taxi_generator.catalog import build_tariffs, generate_drivers
from taxi_generator.trip import generate_trip, index_tariffs

rng = random.Random(42)  # <- тот самый seed
drivers = generate_drivers(100, rng)
drivers_by_id = {d.driver_id: d for d in drivers}  # быстрый поиск водителя по id
tariff_index = index_tariffs(build_tariffs())
start = datetime(2025, 1, 1, 12, 0, 0)

trips = [generate_trip(rng, start, drivers, tariff_index) for _ in range(5000)]

print("Первые 5 поездок")
for t in trips[:5]:
    d = drivers_by_id[t.driver_id]
    print(f"{t.city}: {t.pickup} -> {t.dropoff}, {t.distance_km} км, {t.price} руб, {t.status}")
    print(
        f"    водитель: {d.full_name} ({d.car_model}, {d.car_class}), "
        f"рейтинг водителя: {d.rating}, оценка пассажира: {t.passenger_rating}"
    )

print()
print("Статусы ")
print(Counter(t.status for t in trips))

done = [t for t in trips if t.status == "Завершена"]
print()
print("Средний чек")
for city in ("Москва", "Владивосток"):
    prices = [t.price for t in done if t.city == city]
    print(city, "средний чек:", round(mean(prices)), "руб")

print()
print("Рейтинг в справочнике и средняя оценка пассажиров")
grades = defaultdict(list)
for t in done:
    grades[t.driver_id].append(t.passenger_rating)
for driver_id in range(1, 6):
    d = drivers_by_id[driver_id]
    got = grades[driver_id]
    print(f"{d.full_name}: в справочнике {d.rating}, средняя оценка {round(mean(got), 2)} ({len(got)} поездок)")