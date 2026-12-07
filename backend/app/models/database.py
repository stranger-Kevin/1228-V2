import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from fastapi import HTTPException, status
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

# 定位至 backend/.env（目前檔案位於 backend/app/models/database.py，往上三層即為 backend/）
BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BACKEND_DIR / ".env"

if ENV_PATH.exists():
    load_dotenv(ENV_PATH, override=True)
else:
    load_dotenv(override=True)


def get_db_url(prefix: str = "DB") -> Optional[str]:
    direct_url = os.getenv(f"{prefix}_URL")
    if direct_url:
        return direct_url

    host = os.getenv(f"{prefix}_HOST")
    port = os.getenv(f"{prefix}_PORT", "5432")
    name = os.getenv(f"{prefix}_NAME")
    user = os.getenv(f"{prefix}_USER")
    password = os.getenv(f"{prefix}_PASSWORD")

    if all([host, name, user, password]):
        return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}"
    return None


primary_url = get_db_url("DB") or os.getenv("DATABASE_URL")
if not primary_url:
    raise RuntimeError("找不到主資料庫連線設定，請檢查 backend/.env 檔案內容")

backup_url = (
    get_db_url("BACKUP_DB")
    or get_db_url("GCP_DB")
    or get_db_url("CLOUD_DB")
    or os.getenv("BACKUP_DATABASE_URL")
    or os.getenv("GCP_DATABASE_URL")
)

primary_engine = create_engine(
    primary_url,
    connect_args={"connect_timeout": 3},
    pool_pre_ping=True,
)

backup_engine = (
    create_engine(
        backup_url,
        connect_args={"connect_timeout": 5},
        pool_pre_ping=True,
    )
    if backup_url
    else None
)


def execute_query_with_failover(sql_str: str, params: Optional[dict] = None):
    """優先查詢主要 PostgreSQL，若連線異常則自動切換至雲端備援 DB"""
    params = params or {}
    engines = [primary_engine]
    if backup_engine:
        engines.append(backup_engine)

    last_error = None
    for engine in engines:
        try:
            with engine.connect() as conn:
                result = conn.execute(text(sql_str), params)
                return result.mappings().all()
        except SQLAlchemyError as e:
            last_error = e
            continue

    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=f"資料庫連線失敗，無法取得資料: {str(last_error)}",
    )