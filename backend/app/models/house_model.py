from typing import Literal
from pydantic import BaseModel, Field

DistrictEnum = Literal["大安區", "中山區", "內湖區"]


class HousePriceItem(BaseModel):
    district: str = Field(..., description="行政區")
    transaction_count: int = Field(..., description="總交易筆數")
    avg_price_per_ping: float = Field(..., description="平均每坪單價（萬元）")
    avg_total_price: float = Field(..., description="平均總價（萬元）")


class HousePriceResponse(BaseModel):
    data: list[HousePriceItem]


class HouseTrendItem(BaseModel):
    trade_year_month: str = Field(..., description="交易年月")
    district: str = Field(..., description="行政區")
    trade_count: int = Field(..., description="該月成交筆數")
    avg_price_per_ping: float = Field(..., description="該月平均每坪單價（萬元）")


class HouseTrendResponse(BaseModel):
    trend: list[HouseTrendItem]


class AreaConditionItem(BaseModel):
    district: str = Field(..., description="行政區")
    population: int = Field(..., description="最新總人口數")
    school_count: int = Field(..., description="學校總數")
    facility_count: int = Field(..., description="公共設施總數")
    mrt_station_count: int = Field(..., description="捷運站數量")


class AreaConditionResponse(BaseModel):
    areas: list[AreaConditionItem]