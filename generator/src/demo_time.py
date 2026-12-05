import random
from collections import Counter
from datetime import datetime, timedelta

from taxi_generator.intensity import iter_orders

BASE_RATE = 1.0  # в среднем 1 заказ в минуту по всей сети на старте


def orders_of_day(rng, day):
    return list(iter_orders(rng, day, day + timedelta(days=1), BASE_RATE))


rng = random.Random(42)

# 1. Суточная кривая (среда, 15 января 2025)
day = datetime(2025, 1, 15)
orders = orders_of_day(rng, day)
by_hour = Counter(moment.hour for moment, _ in orders)
print(f"Заказов за {day:%d.%m.%Y}: {len(orders)}")
for hour in range(24):
    n = by_hour[hour]
    print(f"{hour:02d}:00 {'#' * (n // 3):<45} {n}")

# 2. Тренд: та же среда через год
day2 = datetime(2026, 1, 14)
print()
print("Среда 15.01.2025:", len(orders), "заказов")
print("Среда 14.01.2026:", len(orders_of_day(rng, day2)), "заказов")

# 3. Дни недели (неделя с 13 по 19 января 2025)
print()
names = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
for i in range(7):
    d = datetime(2025, 1, 13) + timedelta(days=i)
    print(names[i], len(orders_of_day(rng, d)))

# 4. Города
print()
print(Counter(city for _, city in orders))