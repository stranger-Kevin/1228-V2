import os
import threading
import webbrowser
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.house_routes import router as house_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 若需單獨測試後端並自動開啟 Swagger 文件，可在 backend/.env 設定 AUTO_OPEN_DOCS=true
    should_open = os.getenv("AUTO_OPEN_DOCS", "false").lower() == "true"
    if should_open and not os.environ.get("BROWSER_OPENED"):
        os.environ["BROWSER_OPENED"] = "1"
        threading.Timer(
            1.0, lambda: webbrowser.open("http://127.0.0.1:8000/docs")
        ).start()
    yield


app = FastAPI(
    title="臺北市住宅交易行情與區域分析 API",
    description="提供大安區、中山區、內湖區之住宅單價比較、成交趨勢與生活條件查詢",
    version="1.0.0",
    lifespan=lifespan,
)

# 允許前端 Streamlit 跨域呼叫 API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 掛載住宅行情分析路由（維持 /house/price、/house/trend、/house/area 路徑不變）
app.include_router(house_router, prefix="/house", tags=["住宅行情分析"])


@app.get("/", tags=["系統狀態"])
def health_check():
    return {"status": "ok", "message": "臺北市住宅交易行情與區域分析 API 運作中"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)