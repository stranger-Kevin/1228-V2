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

def fetch_stations_data(district: Optional[DistrictEnum] = None) -> list[dict]:
    """查詢捷運／公車站點經緯度（地圖標點用）"""
    where = ["NULLIF(\"Lat\"::text, '') IS NOT NULL", "NULLIF(\"Lon\"::text, '') IS NOT NULL"]
    params: dict = {}
    if district:
        where.append('"District" = :district')
        params["district"] = district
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
