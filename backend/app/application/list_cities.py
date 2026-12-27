from app.application.services import AppServices


def list_cities(services: AppServices) -> list[str]:
    with services.open_unit_of_work() as unit_of_work:
        return unit_of_work.catalog.city_names()
