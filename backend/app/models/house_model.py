from typing import Literal, Optional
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
    facility_count: int = Field(..., description="公設地號筆數（地籍清冊列數，非設施座數）")
    mrt_station_count: int = Field(..., description="捷運站數量")


class AreaConditionResponse(BaseModel):
    areas: list[AreaConditionItem]

class StationItem(BaseModel):
    transport_type: Optional[str] = Field(None, description="站點類型（原始值）")
    station_id: Optional[str] = Field(None, description="站點編號")
    station_name: Optional[str] = Field(None, description="站名")
    district: Optional[str] = Field(None, description="行政區")
    address: Optional[str] = Field(None, description="地址")
    lat: float = Field(..., description="緯度")
    lon: float = Field(..., description="經度")


class StationResponse(BaseModel):
    stations: list[StationItem]


class TransactionItem(BaseModel):
    transaction_id: Optional[str] = Field(None, description="交易編號")
    district: Optional[str] = Field(None, description="行政區")
    trade_date: Optional[str] = Field(None, description="成交日期")
    area_ping: Optional[float] = Field(None, description="建物移轉總面積（坪）")
    total_price: Optional[float] = Field(None, description="總價（萬元）")
    price_per_ping: Optional[float] = Field(None, description="單價（萬元/坪）")


class TransactionResponse(BaseModel):
    transactions: list[TransactionItem]
    total: int = Field(..., description="符合條件總筆數")
    limit: int = Field(..., description="每頁筆數")
    offset: int = Field(..., description="起始偏移")
