from typing import Optional
from fastapi import APIRouter, Query
from app.controllers.house_controller import (
    handle_get_area_condition,
    handle_get_house_price,
    handle_get_house_trend,
)
from app.models.house_model import (
    AreaConditionResponse,
    DistrictEnum,
    HousePriceResponse,
    HouseTrendResponse,
)

router = APIRouter()


@router.get(
    "/price",
    summary="各行政區住宅每坪價格比較",
    response_model=HousePriceResponse,
)
def get_house_price(
    district: Optional[DistrictEnum] = Query(
        None, description="篩選行政區（不填則顯示全部三區）"
    )
):
    return handle_get_house_price(district)


@router.get(
    "/trend",
    summary="查詢歷年各月份住宅成交量與價格趨勢",
    response_model=HouseTrendResponse,
)
def get_house_trend(
    district: Optional[DistrictEnum] = Query(
        None, description="篩選特定行政區（不填則顯示全部三區）"
    )
):
    return handle_get_house_trend(district)


@router.get(
    "/area",
    summary="比較三行政區之捷運站數、人口與公共設施條件",
    response_model=AreaConditionResponse,
)
def get_area_condition():
    return handle_get_area_condition()