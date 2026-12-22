from datetime import date
from typing import Optional
from app.models.database import execute_query_with_failover
from app.models.house_model import DistrictEnum


def fetch_house_price_data(district: Optional[DistrictEnum] = None) -> list[dict]:
    """查詢各行政區住宅每坪單價與總價比較"""
    where_clause = 'WHERE "鄉鎮市區" = :district' if district else ""
    sql_str = f"""
        SELECT "鄉鎮市區" AS district,
               COUNT(*) AS transaction_count,
               ROUND(AVG(NULLIF("單價萬元每坪"::text, '')::numeric), 2) AS avg_price_per_ping,
               ROUND(AVG(NULLIF("總價萬元"::text, '')::numeric), 2) AS avg_total_price
        FROM taipei_house_2023_2026_clean
        {where_clause}
        GROUP BY "鄉鎮市區"
        ORDER BY avg_price_per_ping DESC
    """
    params = {"district": district} if district else {}
    result = execute_query_with_failover(sql_str, params)
    return [dict(row) for row in result]


def fetch_house_trend_data(district: Optional[DistrictEnum] = None) -> list[dict]:
    """查詢歷年各月份住宅成交量與價格趨勢"""
    where_clause = 'WHERE "鄉鎮市區" = :district' if district else ""
    sql_str = f"""
        SELECT "交易年月"::text AS trade_year_month,
               "鄉鎮市區" AS district,
               COUNT(*) AS trade_count,
               ROUND(AVG(NULLIF("單價萬元每坪"::text, '')::numeric), 2) AS avg_price_per_ping
        FROM taipei_house_2023_2026_clean
        {where_clause}
        GROUP BY "交易年月", "鄉鎮市區"
        ORDER BY "交易年月" ASC, "鄉鎮市區" ASC
    """
    params = {"district": district} if district else {}
    result = execute_query_with_failover(sql_str, params)
    return [dict(row) for row in result]


def fetch_area_condition_data() -> list[dict]:
    """比較三行政區之捷運站數、人口與公共設施條件"""
    sql_str = """
        WITH latest_pop AS (
            SELECT DISTINCT ON ("行政區")
                   "行政區" AS district,
                   "總人口數"::int AS population
            FROM district_population_2023_2026
            ORDER BY "行政區", "西元年" DESC, "月份" DESC
        )
        SELECT p.district,
               p.population,
               COALESCE(s."學校總數"::int, 0) AS school_count,
               COALESCE(f."公設總數"::int, 0) AS facility_count,
               COALESCE(t."Metro"::int, 0) AS mrt_station_count
        FROM latest_pop p
        LEFT JOIN district_schools_summary s ON p.district = s."行政區"
        LEFT JOIN district_facilities_summary f ON p.district = f."行政區"
        LEFT JOIN district_transport_summary t ON p.district = t."District"
        ORDER BY p.district ASC
    """
    result = execute_query_with_failover(sql_str)
    return [dict(row) for row in result]

# 站點歸區短期過濾（查詢層，不改資料庫資料）：
# ETL fetch_tdx_mrt.infer_district() 地址含非三區（如士林區）時不會回傳 None，
# 而是落到經緯度 bbox 框選；中山區框 lat 25.045-25.095、lon 121.520-121.560
# 為矩形，會把劍潭／士林一帶站點誤歸中山區，District 欄位因此只有三區值，
# 單靠 District 過濾擋不掉。查詢層改以三道規則收緊：
# 1) District 只回三區；2) 地址明寫非三區行政區者排除；
# 3) 各區座標合理範圍（較 ETL bbox 收緊），中山區另排除西北角
#    lat>25.082 且 lon<121.540 的士林方向站點（大直 lon 約 121.546 不受影響，
#    大直本屬中山區）；內湖區東界收至 121.620 並排除東南角
#    lat<25.062 且 lon>121.580 的南港方向站點（東湖站 lat 約 25.066 不受影響）。
#    長期應改行政區邊界判定並重跑 ETL，見 README 限制。
_STATION_TARGET_DISTRICTS = ("大安區", "中山區", "內湖區")
_STATION_NON_TARGET_DISTRICTS = (
    "士林區", "北投區", "大同區", "萬華區", "中正區",
    "信義區", "松山區", "文山區", "南港區",
)
_STATION_COORD_BOUNDS = {
    "大安區": {"lat": (25.010, 25.045), "lon": (121.525, 121.565)},
    "中山區": {"lat": (25.045, 25.092), "lon": (121.518, 121.565)},
    "內湖區": {"lat": (25.055, 25.110), "lon": (121.560, 121.620)},  # 東界收緊，121.625 會框到汐止方向
}


def fetch_stations_data(district: Optional[DistrictEnum] = None) -> list[dict]:
    """查詢捷運／公車站點經緯度（地圖標點用，含歸區誤判過濾，見上方註解）"""
    where = ["NULLIF(\"Lat\"::text, '') IS NOT NULL", "NULLIF(\"Lon\"::text, '') IS NOT NULL"]
    params: dict = {}

    # 1) District 只回三區
    targets = [district] if district else list(_STATION_TARGET_DISTRICTS)
    placeholders = []
    for i, dist in enumerate(targets):
        key = f"target_district_{i}"
        placeholders.append(f":{key}")
        params[key] = dist
    where.append(f'"District" IN ({", ".join(placeholders)})')

    # 2) 地址明寫非三區行政區者排除（地址缺漏者靠座標規則把關）
    for i, dist in enumerate(_STATION_NON_TARGET_DISTRICTS):
        key = f"addr_exclude_{i}"
        where.append(f"COALESCE(\"Address\"::text, '') NOT LIKE :{key}")
        params[key] = f"%{dist}%"

    # 3) 各區座標合理範圍（任一區範圍符合其 District 才保留）
    bound_clauses = []
    for dist in targets:
        box = _STATION_COORD_BOUNDS[dist]
        tag = {"大安區": "daan", "中山區": "zhongshan", "內湖區": "neihu"}[dist]
        params[f"{tag}_district"] = dist
        params[f"{tag}_lat_min"], params[f"{tag}_lat_max"] = box["lat"]
        params[f"{tag}_lon_min"], params[f"{tag}_lon_max"] = box["lon"]
        clause = (
            f'("District" = :{tag}_district'
            f" AND NULLIF(\"Lat\"::text, '')::float BETWEEN :{tag}_lat_min AND :{tag}_lat_max"
            f" AND NULLIF(\"Lon\"::text, '')::float BETWEEN :{tag}_lon_min AND :{tag}_lon_max"
        )
        if dist == "內湖區":
            # 排除東南角南港方向（南港軟體園區／南港站一帶 lat<25.062 且
            # lon>121.580）；東湖站 lat 約 25.066 在此線以北，不受影響。
            # 地址明寫南港區者已由規則 2 排除，這裡擋地址缺漏的框選站。
            clause += (
                " AND NOT (NULLIF(\"Lat\"::text, '')::float < 25.062"
                " AND NULLIF(\"Lon\"::text, '')::float > 121.580)"
            )
        if dist == "中山區":
            # 排除西北角士林方向（劍潭／士林站一帶）；大直在 lon 121.54 以東，不受影響
            clause += (
                " AND NOT (NULLIF(\"Lat\"::text, '')::float > 25.082"
                " AND NULLIF(\"Lon\"::text, '')::float < 121.540)"
            )
        clause += ")"
        bound_clauses.append(clause)
    where.append(f"({' OR '.join(bound_clauses)})")
    sql_str = f"""
        SELECT "Transport_Type"::text AS transport_type,
               "Station_Id"::text AS station_id,
               "Station_Name"::text AS station_name,
               "District"::text AS district,
               "Address"::text AS address,
               NULLIF("Lat"::text, '')::float AS lat,
               NULLIF("Lon"::text, '')::float AS lon
        FROM taipei_3districts_transport_stations
        WHERE {' AND '.join(where)}
        ORDER BY "District" ASC, "Transport_Type" ASC, "Station_Name" ASC
    """
    result = execute_query_with_failover(sql_str, params)
    return [dict(row) for row in result]


def _transaction_where(district, min_ping, max_ping, min_total_price,
                       max_total_price, date_from, date_to):
    """組明細查詢 WHERE；值一律具名綁定，不拼值進 SQL。"""
    clauses: list[str] = []
    params: dict = {}
    if district:
        clauses.append('"鄉鎮市區" = :district')
        params["district"] = district
    if min_ping is not None:
        clauses.append("NULLIF(\"建物移轉總面積坪\"::text, '')::numeric >= :min_ping")
        params["min_ping"] = min_ping
    if max_ping is not None:
        clauses.append("NULLIF(\"建物移轉總面積坪\"::text, '')::numeric <= :max_ping")
        params["max_ping"] = max_ping
    if min_total_price is not None:
        clauses.append("NULLIF(\"總價萬元\"::text, '')::numeric >= :min_total_price")
        params["min_total_price"] = min_total_price
    if max_total_price is not None:
        clauses.append("NULLIF(\"總價萬元\"::text, '')::numeric <= :max_total_price")
        params["max_total_price"] = max_total_price
    if date_from is not None:
        clauses.append('"交易日期"::text >= :date_from')
        params["date_from"] = date_from.isoformat()
    if date_to is not None:
        clauses.append('"交易日期"::text <= :date_to')
        params["date_to"] = date_to.isoformat()
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, params


def fetch_house_transactions_data(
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
    """明細查詢：條件任選組合，分頁回傳並附總筆數。"""
    where, params = _transaction_where(
        district, min_ping, max_ping, min_total_price,
        max_total_price, date_from, date_to,
    )
    count_sql = f"SELECT COUNT(*) AS total FROM taipei_house_2023_2026_clean {where}"
    count_result = execute_query_with_failover(count_sql, params)
    total = int(dict(count_result[0])["total"]) if count_result else 0

    page_params = {**params, "limit": limit, "offset": offset}
    sql_str = f"""
        SELECT "編號"::text AS transaction_id,
               "鄉鎮市區"::text AS district,
               "交易日期"::text AS trade_date,
               NULLIF("建物移轉總面積坪"::text, '')::float AS area_ping,
               NULLIF("總價萬元"::text, '')::float AS total_price,
               NULLIF("單價萬元每坪"::text, '')::float AS price_per_ping
        FROM taipei_house_2023_2026_clean
        {where}
        ORDER BY "交易日期" DESC
        LIMIT :limit OFFSET :offset
    """
    result = execute_query_with_failover(sql_str, page_params)
    return {
        "transactions": [dict(row) for row in result],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
