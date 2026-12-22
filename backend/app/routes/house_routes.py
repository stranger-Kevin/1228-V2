from datetime import date
from typing import Optional
from fastapi import APIRouter, Query
from app.controllers.house_controller import (
    handle_get_area_condition,
    handle_get_house_price,
    handle_get_house_transactions,
    handle_get_house_trend,
    handle_get_stations,
)
from app.models.house_model import (
    AreaConditionResponse,
    DistrictEnum,
    HousePriceResponse,
    HouseTrendResponse,
    StationResponse,
    TransactionResponse,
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

@router.get(
    "/stations",
    summary="捷運／公車站點經緯度（地圖標點）",
    response_model=StationResponse,
)
def get_stations(
    district: Optional[DistrictEnum] = Query(
        None, description="篩選行政區（不填則顯示全部三區）"
    )
):
    return handle_get_stations(district)


@router.get(
    "/transactions",
    summary="住宅交易明細查詢（條件任選組合、分頁）",
    response_model=TransactionResponse,
)
def get_house_transactions(
    district: Optional[DistrictEnum] = Query(None, description="行政區"),
    min_ping: Optional[float] = Query(None, ge=0, description="最小坪數"),
    max_ping: Optional[float] = Query(None, ge=0, description="最大坪數"),
    min_total_price: Optional[float] = Query(None, ge=0, description="最小總價（萬元）"),
    max_total_price: Optional[float] = Query(None, ge=0, description="最大總價（萬元）"),
    date_from: Optional[date] = Query(None, description="成交日期起（YYYY-MM-DD）"),
    date_to: Optional[date] = Query(None, description="成交日期迄（YYYY-MM-DD）"),
    limit: int = Query(50, ge=1, le=200, description="每頁筆數（上限 200）"),
    offset: int = Query(0, ge=0, description="起始偏移"),
):
    return handle_get_house_transactions(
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
