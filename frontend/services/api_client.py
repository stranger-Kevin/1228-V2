import os

import requests

# 本機未設定環境變數時維持原行為；雲端部署時由 Cloud Run 注入後端網址
API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def get_house_price() -> dict:
    """取得各行政區住宅每坪單價與成交量"""
    res = requests.get(f"{API_BASE}/house/price", timeout=5)
    res.raise_for_status()
    return res.json()


def get_house_trend() -> dict:
    """取得歷年各月份住宅成交趨勢"""
    res = requests.get(f"{API_BASE}/house/trend", timeout=5)
    res.raise_for_status()
    return res.json()


def get_house_area() -> dict:
    """取得各行政區捷運站點、人口與公設地號筆數"""
    res = requests.get(f"{API_BASE}/house/area", timeout=5)
    res.raise_for_status()
    return res.json()


def get_house_stations(params: dict | None = None) -> dict:
    """取得捷運／公車站點經緯度（地圖標點）"""
    res = requests.get(f"{API_BASE}/house/stations", params=params or {}, timeout=10)
    res.raise_for_status()
    return res.json()


def get_house_transactions(params: dict | None = None) -> dict:
    """明細查詢：條件任選組合，後端分頁回傳"""
    clean = {k: v for k, v in (params or {}).items() if v is not None}
    res = requests.get(f"{API_BASE}/house/transactions", params=clean, timeout=10)
    res.raise_for_status()
    return res.json()


def fetch_house_context() -> str:
    """彙整即時 API 數據，提供給 AI 房市顧問作為回答依據"""
    try:
        price_data = get_house_price()
        area_data = get_house_area()
        trend_data = get_house_trend()
        recent_trend = trend_data.get("trend", [])[-18:]
        return f"""
        - 資料範圍：全部三區（大安區、中山區、內湖區）
        - 各區房價與交易量統計：{price_data}
        - 各區生活機能與人口條件：{area_data}
        - 近期各月成交趨勢摘要：{recent_trend}
        """
    except Exception as e:
        return f"（警告：無法取得最新 API 數據，錯誤原因：{e}）"