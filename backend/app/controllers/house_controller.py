from typing import Optional
from app.models.house_model import DistrictEnum
from app.services.house_service import (
    fetch_area_condition_data,
    fetch_house_price_data,
    fetch_house_trend_data,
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