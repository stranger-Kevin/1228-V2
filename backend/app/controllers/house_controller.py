from datetime import date
from typing import Optional
from app.models.house_model import DistrictEnum
from app.services.house_service import (
    fetch_area_condition_data,
    fetch_house_price_data,
    fetch_house_transactions_data,
    fetch_house_trend_data,
    fetch_stations_data,
)


def handle_get_house_price(district: Optional[DistrictEnum] = None) -> dict:
    data = fetch_house_price_data(district)
    return {"data": data}


def handle_get_house_trend(district: Optional[DistrictEnum] = None) -> dict:
    trend = fetch_house_trend_data(district)
    return {"trend": trend}


def handle_get_area_condition() -> dict:
    areas = fetch_area_condition_data()
    return {"areas": areas}

def handle_get_stations(district: Optional[DistrictEnum] = None) -> dict:
    stations = fetch_stations_data(district)
    return {"stations": stations}


def handle_get_house_transactions(
    district: Optional[DistrictEnum] = None,
    min_ping: Optional[float] = None,
    max_ping: Optional[float] = None,
    min_total_price: Optional[float] = None,
    max_total_price: Optional[float] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    return fetch_house_transactions_data(
        district=district,
        min_ping=min_ping,
        max_ping=max_ping,
        min_total_price=min_total_price,
        max_total_price=max_total_price,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
