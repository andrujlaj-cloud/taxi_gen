CREATE DATABASE IF NOT EXISTS taxi;

-- Справочник водителей
CREATE TABLE IF NOT EXISTS taxi.drivers
(
    driver_id         UInt32,
    full_name         String,
    phone             String,
    license_number    String,
    rating            Float32,
    experience_years  UInt8,
    hired_at          Date,
    car_model         LowCardinality(String),
    plate_number      String,
    car_class         LowCardinality(String),
    city              LowCardinality(String)
)
ENGINE = ReplacingMergeTree
ORDER BY driver_id;

-- Справочник тарифов
CREATE TABLE IF NOT EXISTS taxi.tariffs
(
    tariff_id           UInt16,
    name                LowCardinality(String),
    price_per_km        Float32,
    base_fare           Float32,
    min_fare            Float32,
    demand_coefficient  Float32,
    city                LowCardinality(String)
)
ENGINE = ReplacingMergeTree
ORDER BY tariff_id;

-- Поездки (таблица фактов)
CREATE TABLE IF NOT EXISTS taxi.trips
(
    trip_id           UUID,
    driver_id         UInt32,
    tariff_id         UInt16,
    city              LowCardinality(String),
    pickup            LowCardinality(String),
    dropoff           LowCardinality(String),
    distance_km       Float32,
    duration_min      Float32,
    ordered_at        DateTime,
    finished_at       DateTime,
    price             Float32,
    passenger_rating  Nullable(UInt8),
    payment_method    LowCardinality(String),
    status            LowCardinality(String)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(ordered_at)
ORDER BY (city, ordered_at);