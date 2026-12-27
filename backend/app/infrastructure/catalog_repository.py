from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.models import Dish, Restaurant
from app.infrastructure.tables import DishRow, RestaurantRow


def restaurant_from_row(row: RestaurantRow) -> Restaurant:
    return Restaurant(
        restaurant_id=row.restaurant_id,
        name=row.name,
        city=row.city,
        cuisine=row.cuisine,
        latitude=row.latitude,
        longitude=row.longitude,
        rating=row.rating,
        is_open=row.is_open,
        price_band=row.price_band,
    )


def dish_from_row(row: DishRow) -> Dish:
    return Dish(
        dish_id=row.dish_id,
        restaurant_id=row.restaurant_id,
        name=row.name,
        veg_type=row.veg_type,
        jain_friendly=row.jain_friendly,
        spice_level=row.spice_level,
        allergens=tuple(row.allergens),
        price_rupees=row.price_rupees,
        prep_minutes=row.prep_minutes,
        rating=row.rating,
    )


class SqlCatalogRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def city_names(self) -> list[str]:
        statement = select(RestaurantRow.city).distinct().order_by(RestaurantRow.city)
        return list(self._session.scalars(statement))

    def restaurants_in_city(self, city: str) -> list[Restaurant]:
        statement = (
            select(RestaurantRow)
            .where(func.lower(RestaurantRow.city) == city.strip().lower())
            .order_by(RestaurantRow.restaurant_id)
        )
        return [restaurant_from_row(row) for row in self._session.scalars(statement)]

    def find_restaurant(self, restaurant_id: str) -> Restaurant | None:
        row = self._session.get(RestaurantRow, restaurant_id)
        return restaurant_from_row(row) if row else None

    def find_dish(self, dish_id: str) -> Dish | None:
        row = self._session.get(DishRow, dish_id)
        return dish_from_row(row) if row else None

    def dishes_of_restaurants(self, restaurant_ids: list[str]) -> list[Dish]:
        statement = (
            select(DishRow).where(DishRow.restaurant_id.in_(restaurant_ids)).order_by(DishRow.dish_id)
        )
        return [dish_from_row(row) for row in self._session.scalars(statement)]
