"""Loads the competition dataset. Its text is untrusted and is only ever stored as strings."""

import json
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.infrastructure.tables import DishRow, RestaurantRow


def _read_records(file_path: Path) -> list[dict[str, Any]]:
    return json.loads(file_path.read_text(encoding="utf-8"))


def _restaurant_row(record: dict[str, Any]) -> RestaurantRow:
    return RestaurantRow(
        restaurant_id=record["id"],
        name=record["name"],
        city=record["city"],
        cuisine=record["cuisine"],
        description=record["description"],
        latitude=record["lat"],
        longitude=record["lng"],
        rating=record["rating"],
        open_hours=record["open_hours"],
        is_open=record["is_open"],
        price_band=record["price_band"],
    )


def _dish_row(record: dict[str, Any]) -> DishRow:
    return DishRow(
        dish_id=record["id"],
        restaurant_id=record["restaurant_id"],
        name=record["name"],
        veg_type=record["veg_type"],
        jain_friendly=record["jain_friendly"],
        spice_level=record["spice_level"],
        allergens=record["allergens"],
        price_rupees=record["price"],
        prep_minutes=record["prep_minutes"],
        rating=record["rating"],
    )


def seed_catalog_if_empty(engine: Engine, dataset_dir: Path) -> None:
    with Session(engine) as session:
        if session.scalar(select(RestaurantRow.restaurant_id).limit(1)):
            return
        session.add_all(_restaurant_row(record) for record in _read_records(dataset_dir / "restaurants.json"))
        session.flush()
        session.add_all(_dish_row(record) for record in _read_records(dataset_dir / "dishes.json"))
        session.commit()
