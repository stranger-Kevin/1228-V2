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