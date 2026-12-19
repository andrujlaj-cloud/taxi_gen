import random
from collections import defaultdict
from datetime import datetime
from statistics import mean, median

from taxi_generator.anomalies import AnomalyCalendar
from taxi_generator.catalog import CITY_NAMES, build_tariffs, generate_drivers
from taxi_generator.intensity import iter_orders
from taxi_generator.trip import generate_trip, index_tariffs

SEED = 42
START, END = datetime(2025, 3, 1), datetime(2025, 4, 15)

rng = random.Random(SEED)
drivers = generate_drivers(100, rng)
drivers_by_city = {c: [d for d in drivers if d.city == c] for c in CITY_NAMES}
tariff_index = index_tariffs(build_tariffs())
calendar = AnomalyCalendar(SEED)

trips = [
    generate_trip(rng, moment, drivers_by_city[city], tariff_index, calendar)
    for moment, city in iter_orders(rng, START, END, 1.0, calendar)
]
done = [t for t in trips if t.status == "Завершена"]
print(f"Поездок: {len(trips)}, завершённых: {len(done)}")

# 1. Ремонт дороги: сравниваем окно ремонта с остальным временем в том же городе
works = [e for e in calendar.between(START, END) if e.kind == "road_works"]
print(f"\nРемонтов дорог: {len(works)}")
e = max(works, key=lambda x: x.end - x.start)  # самый долгий ремонт
inside = [t for t in done if t.city == e.city and e.start <= t.ordered_at < e.end]
outside = [t for t in done if t.city == e.city and not (e.start <= t.ordered_at < e.end)]
print(f"{e.city}, ремонт {e.start:%d.%m %H:%M} - {e.end:%d.%m %H:%M}")
for name, group in (("во время ремонта", inside), ("в остальное время", outside)):
    print(
        f"  {name}: расстояние {mean(t.distance_km for t in group):.1f} км, "
        f"время {mean(t.duration_min for t in group):.1f} мин, "
        f"цена {mean(t.price for t in group):.0f} руб ({len(group)} поездок)"
    )

# 2. Неправильный путь: сравниваем поездку с типичной длиной того же маршрута
by_route = defaultdict(list)
for t in done:
    if t.pickup != t.dropoff:  # внутри района расстояние и так случайное
        by_route[(t.city, t.pickup, t.dropoff)].append(t.distance_km)
typical = {route: median(values) for route, values in by_route.items()}

total = defaultdict(int)
suspicious = defaultdict(int)
for t in done:
    if t.pickup == t.dropoff:
        continue
    total[t.driver_id] += 1
    if t.distance_km > 1.3 * typical[(t.city, t.pickup, t.dropoff)]:
        suspicious[t.driver_id] += 1

print("\nВодители с самой большой долей кружных поездок:")
ranked = sorted(total, key=lambda d: suspicious[d] / total[d], reverse=True)[:7]
for driver_id in ranked:
    print(f"  водитель {driver_id}: {suspicious[driver_id]} из {total[driver_id]} "
          f"({suspicious[driver_id] / total[driver_id]:.0%})")

# 3. Цена за километр: у кружных поездок ниже, ведь цену фиксируют заранее
paid = [t for t in done if t.price > 0 and t.distance_km > 0]


def price_per_km(group):
    return mean(t.price / t.distance_km for t in group)


print(
    f"\nЦена за км: у недобросовестных водителей "
    f"{price_per_km([t for t in paid if t.driver_id % 20 == 0]):.1f} руб, "
    f"у остальных {price_per_km([t for t in paid if t.driver_id % 20 != 0]):.1f} руб"
)

# 4. Аварии: завершённая поездка с нулевой ценой
free = [t for t in done if t.price == 0.0]
print(f"\nБесплатных завершённых поездок (аварии): {len(free)}")
print(f"  среднее время: {mean(t.duration_min for t in free):.0f} мин, "
      f"средняя оценка: {mean(t.passenger_rating for t in free):.1f}")