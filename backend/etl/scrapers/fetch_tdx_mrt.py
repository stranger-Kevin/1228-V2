import os
import sys
from pathlib import Path
import pandas as pd
import requests
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.database import primary_engine

# 載入 backend/.env 中的 TDX 金鑰
ENV_PATH = BACKEND_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH, override=True)
else:
    load_dotenv(override=True)

CLIENT_ID = os.getenv("TDX_CLIENT_ID")
CLIENT_SECRET = os.getenv("TDX_CLIENT_SECRET")

AUTH_URL = "https://tdx.transportdata.tw/auth/realms/TDXConnect/protocol/openid-connect/token"
METRO_URL = "https://tdx.transportdata.tw/api/basic/v2/Rail/Metro/Station/TRTC?$format=JSON"
BUS_URL = "https://tdx.transportdata.tw/api/basic/v2/Bus/Stop/City/Taipei?$format=JSON"

TARGET_DISTRICTS = ["大安區", "中山區", "內湖區"]

DISTRICT_BBOX = {
    "大安區": {"lat": (25.015, 25.045), "lon": (121.525, 121.560)},
    "中山區": {"lat": (25.045, 25.095), "lon": (121.520, 121.560)},
    "內湖區": {"lat": (25.055, 25.115), "lon": (121.565, 121.625)},
}


def get_tdx_token() -> str:
    if not CLIENT_ID or not CLIENT_SECRET:
        raise ValueError("請確認 backend/.env 檔案中的 TDX_CLIENT_ID 與 TDX_CLIENT_SECRET 是否設定正確！")

    headers = {"content-type": "application/x-www-form-urlencoded"}
    data = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID.strip(),
        "client_secret": CLIENT_SECRET.strip(),
    }
    res = requests.post(AUTH_URL, headers=headers, data=data, timeout=10)
    if res.status_code != 200:
        print("TDX 認證失敗詳細原因：", res.text)
    res.raise_for_status()
    return res.json().get("access_token")


def fetch_tdx_data(url: str, token: str) -> list:
    headers = {
        "authorization": f"Bearer {token}",
        "Accept-Encoding": "gzip",
    }
    res = requests.get(url, headers=headers, timeout=15)
    res.raise_for_status()
    return res.json()


def infer_district(address: str, lat, lon) -> str | None:
    """優先從地址萃取行政區；若地址缺漏，則以座標邊界備援判斷"""
    if address:
        for dist in TARGET_DISTRICTS:
            if dist in address:
                return dist

    if lat is not None and lon is not None:
        try:
            lat_f, lon_f = float(lat), float(lon)
            for dist, box in DISTRICT_BBOX.items():
                lat_min, lat_max = box["lat"]
                lon_min, lon_max = box["lon"]
                if lat_min <= lat_f <= lat_max and lon_min <= lon_f <= lon_max:
                    return dist
        except (ValueError, TypeError):
            return None

    return None


def validate_stations_df(df: pd.DataFrame, label: str) -> pd.DataFrame:
    """執行資料正確性與完整性驗證，並輸出格式化報告"""
    before_na = len(df)
    df = df.dropna(subset=["station_name", "district", "lat", "lon"]).copy()
    na_removed = before_na - len(df)

    valid_coord = df["lat"].between(24.95, 25.25) & df["lon"].between(121.40, 121.70)
    invalid_count = (~valid_coord).sum()
    if invalid_count > 0:
        df = df[valid_coord].copy()

    before_dedup = len(df)
    df = df.drop_duplicates(subset=["district", "station_name"]).copy()
    dedup_removed = before_dedup - len(df)

    dist_counts = df["district"].value_counts()
    dist_str = " | ".join([f"{d}: {dist_counts.get(d, 0)} 站" for d in TARGET_DISTRICTS])

    print(f"\n┌──────────────────────────────────────────────────────────┐")
    print(f"│ 【{label}】資料清洗與驗證報告")
    print(f"├──────────────────────────────────────────────────────────┤")
    print(f"│  • 原始篩選：{before_na:>5} 筆  |  缺值剔除：{na_removed:>3} 筆")
    print(f"│  • 去重移除：{dedup_removed:>5} 筆  |  最終保留：{len(df):>3} 筆")
    print(f"│  • 區域分布：{dist_str}")
    print(f"└──────────────────────────────────────────────────────────┘")
    return df


def run_fetch_tdx_mrt():
    print("=" * 60)
    print(" 臺北市大眾運輸站點抓取與入庫程序")
    print("=" * 60)

    token = get_tdx_token()
    print(" 認證狀態：TDX Access Token 取得成功")

    # --- 1. 處理捷運站點 ---
    raw_metro = fetch_tdx_data(METRO_URL, token)
    metro_list = []
    for m in raw_metro:
        addr = m.get("StationAddress") or ""
        lat = m.get("StationPosition", {}).get("PositionLat")
        lon = m.get("StationPosition", {}).get("PositionLon")
        district = infer_district(addr, lat, lon)
        if district:
            metro_list.append({
                "transport_type": "Metro",
                "station_id": m.get("StationID"),
                "station_name": (m.get("StationName") or {}).get("Zh_tw"),
                "district": district,
                "address": addr,
                "lat": lat,
                "lon": lon,
            })
    df_metro = validate_stations_df(pd.DataFrame(metro_list), "捷運站點 Metro")

    # --- 2. 處理公車站點 ---
    raw_bus = fetch_tdx_data(BUS_URL, token)
    bus_list = []
    for b in raw_bus:
        addr = b.get("StopAddress") or ""
        lat = b.get("StopPosition", {}).get("PositionLat")
        lon = b.get("StopPosition", {}).get("PositionLon")
        district = infer_district(addr, lat, lon)
        if district:
            bus_list.append({
                "transport_type": "Bus",
                "station_id": b.get("StopID"),
                "station_name": (b.get("StopName") or {}).get("Zh_tw"),
                "district": district,
                "address": addr,
                "lat": lat,
                "lon": lon,
            })
    df_bus = validate_stations_df(pd.DataFrame(bus_list), "公車站點 Bus")

    # --- 3. 合併明細與統計，直接寫入主要 PostgreSQL 資料庫（不存本機 CSV）---
    df_all_stations = pd.concat([df_metro, df_bus], ignore_index=True)
    df_all_stations["transport_type"] = df_all_stations["transport_type"].str.capitalize()
    df_all_stations.columns = [col.title() for col in df_all_stations.columns]

    summary = (
        df_all_stations.groupby(["District", "Transport_Type"])
        .size()
        .unstack(fill_value=0)
        .reindex(TARGET_DISTRICTS, fill_value=0)
        .reset_index()
    )
    summary.columns.name = None
    summary.columns = [col.capitalize() for col in summary.columns]
    summary["Total"] = summary["Bus"] + summary["Metro"]

    with primary_engine.begin() as conn:
        df_all_stations.to_sql("taipei_3districts_transport_stations", con=conn, if_exists="replace", index=False)
        summary.to_sql("district_transport_summary", con=conn, if_exists="replace", index=False)

    print("\n" + "=" * 60)
    print(" 三行政區大眾運輸站點統計總表")
    print("=" * 60)
    print(f" {'行政區':<8} {'公車站 (Bus)':>12} {'捷運站 (Metro)':>14} {'總計':>8}")
    print("-" * 60)
    for _, row in summary.iterrows():
        print(f" {row['District']:<8} {row['Bus']:>14} {row['Metro']:>16} {row['Total']:>10}")
    print("=" * 60)
    print("\n✅ 捷運與公車站點明細及統計總表已直接寫入主資料庫！\n")


if __name__ == "__main__":
    run_fetch_tdx_mrt()