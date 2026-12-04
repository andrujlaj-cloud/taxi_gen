from __future__ import annotations

import math
import random
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class District: #район условно в километрах от центра города
    name: str
    x_km: float
    y_km: float
    weight: float  # как часто сюда/отсюда ездят

D = District

DISTRICTS: dict[str, list[District]] = {
    "Москва": [
        D("Центр", 0, 0, 22), D("Хамовники", -3, -4, 10), D("Басманный", 3, 0, 10),
        D("Бутово", 0, -18, 9), D("Митино", -12, 10, 9), D("Выхино", 14, -4, 9),
        D("Аэропорт Шереметьево", -13, 24, 3),
    ],
    "Санкт-Петербург": [
        D("Центр", 0, 0, 22), D("Василеостровский", -4, 1, 10), D("Петроградский", -2, 3, 9),
        D("Московский район", 0, -8, 10), D("Купчино", 3, -10, 9), D("Мурино", 7, 12, 8),
        D("Аэропорт Пулково", -3, -14, 3),
    ],
    "Новосибирск": [
        D("Центр", 0, 0, 25), D("Заельцовский", -1, 6, 10), D("Дзержинский", 0, 8, 9),
        D("Октябрьский", 3, -2, 10), D("Ленинский", -7, -3, 10), D("Академгородок", 11, -20, 6),
        D("Аэропорт Толмачёво", -17, -2, 3),
    ],
    "Хабаровск": [
        D("Центр", 0, 0, 28), D("Железнодорожный", -2, 1, 15), D("Кировский", -3, 5, 15),
        D("Краснофлотский", 3, -5, 14), D("Индустриальный", 5, 4, 12),
        D("Аэропорт Хабаровск", 7, 5, 3),
    ],
    "Владивосток": [
        D("Центр", 0, 0, 25), D("Первая Речка", 4, 4, 12), D("Вторая Речка", 7, 6, 12),
        D("Снеговая Падь", 8, 9, 9), D("Эгершельд", -1, -4, 8), D("Кампус ДВФУ", 1, -10, 6),
        D("Аэропорт Владивосток", 19, 31, 3),
    ],
}

ROAD_FACTOR = 1.3 #типо дорога длиннее прямой

def pick_district(rng: random.Random, city: str) -> District:
    districts = DISTRICTS[city]
    return rng.choices(districts, weights=[d.weight for d in districts])[0]

def route_distance_km(rng: random.Random, a: District, b: District) -> float:
    if a.name == b.name:  # поездка внутри одного района
        return round(rng.uniform(1.5, 5.0), 1)
    straight = math.hypot(a.x_km - b.x_km, a.y_km - b.y_km)
    km = straight * ROAD_FACTOR * rng.uniform(0.9, 1.15)
    return round(max(km, 1.5), 1)