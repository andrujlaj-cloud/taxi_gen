from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime


def _get_int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


def _get_float(name: str, default: float) -> float:
    return float(os.getenv(name, default))


@dataclass(frozen=True, slots=True)
class Settings:
    seed: int
    drivers_count: int
    interval_seconds: float   # пауза между батчами в realtime
    base_rate: float          # заказов в минуту по всей сети на старте
    backfill_start: datetime  # с какого момента генерировать историю
    clickhouse_host: str
    clickhouse_port: int
    clickhouse_database: str
    clickhouse_user: str
    clickhouse_password: str

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            seed=_get_int("GENERATOR_SEED", 42),
            drivers_count=_get_int("GENERATOR_DRIVERS_COUNT", 200),
            interval_seconds=_get_float("GENERATOR_INTERVAL_SECONDS", 1.0),
            base_rate=_get_float("GENERATOR_BASE_RATE", 10.0),
            backfill_start=datetime.fromisoformat(
                os.getenv("GENERATOR_BACKFILL_START", "2026-01-01T00:00:00")
            ),
            clickhouse_host=os.getenv("CLICKHOUSE_HOST", "localhost"),
            clickhouse_port=_get_int("CLICKHOUSE_PORT", 8123),
            clickhouse_database=os.getenv("CLICKHOUSE_DATABASE", "taxi"),
            clickhouse_user=os.getenv("CLICKHOUSE_USER", "default"),
            clickhouse_password=os.getenv("CLICKHOUSE_PASSWORD", ""),
        )