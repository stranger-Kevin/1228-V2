import os
import subprocess
import sys
import time
import webbrowser
import requests
import streamlit as st
from components.charts import render_dashboard
from components.chat_ui import render_chat_advisor
from components.map_view import render_map
from components.transactions import render_transactions
from services.api_client import API_BASE

FRONTEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(FRONTEND_DIR)
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")


def render_app():
    # 設定網頁標題與版面
    st.set_page_config(page_title="臺北市住宅交易行情分析", layout="wide")
    st.title("🏙️ 臺北市住宅交易行情與區域分析系統")

    # 備援檢查：本機透過 streamlit run 啟動時，確保後端 API 也有在運作
    # 雲端模式（有 API_BASE_URL）後端是獨立服務，不在本機啟動
    if "api_started" not in st.session_state and not os.getenv("API_BASE_URL"):
        try:
            requests.get(f"{API_BASE}/house/price", timeout=1)
        except Exception:
            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "app.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8020",
                ],
                cwd=BACKEND_DIR,
            )
            time.sleep(2)
        st.session_state.api_started = True

    # ================= 同頁面內切換欄位標籤 =================
    tab_dashboard, tab_map, tab_tx, tab_chat = st.tabs(
        ["📊 數據圖表儀表板", "🗺️ 地圖", "🔍 明細查詢", "💬 AI 房市顧問聊天"]
    )

    with tab_dashboard:
        render_dashboard()

    with tab_map:
        render_map()

    with tab_tx:
        render_transactions()

    with tab_chat:
        render_chat_advisor()


# 判斷是否正在透過 Streamlit 伺服器執行
if os.environ.get("STREAMLIT_SERVER_RUNNING") == "true":
    render_app()
elif __name__ == "__main__":
    # 直接執行 python frontend/app.py 或按 VS Code 執行鈕(▶) 時進入這裡
    env = os.environ.copy()
    env["STREAMLIT_SERVER_RUNNING"] = "true"

    print("🚀 正在背景啟動 FastAPI 後端伺服器...")
    api_process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8020",
        ],
        cwd=BACKEND_DIR,
    )
    time.sleep(2)  # 等待 FastAPI 初始化完成

    # 自動開啟 API 互動文件分頁（內含 /house/price、/house/trend、/house/area 三支完整欄位）
    print("📖 正在開啟 FastAPI 互動文件 (http://127.0.0.1:8020/docs)...")
    webbrowser.open("http://127.0.0.1:8020/docs")

    # 如果你想直接彈出三支原始 JSON 網址，也可把下面三行取消註解：
    # webbrowser.open("http://127.0.0.1:8000/house/price")
    # webbrowser.open("http://127.0.0.1:8000/house/trend")
    # webbrowser.open("http://127.0.0.1:8000/house/area")

    print("🌐 正在啟動 Streamlit 儀表板並自動開啟瀏覽器...")
    try:
        subprocess.run(
            [sys.executable, "-m", "streamlit", "run", os.path.abspath(__file__)],
            env=env,
        )
    finally:
        # 關閉 Streamlit 時，一併關閉背景的 FastAPI 進程
        api_process.terminate()