import sys
from datetime import datetime
from pathlib import Path
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.database import backup_engine, primary_engine

TABLES_TO_SYNC = [
    "taipei_house_2023_2026_clean",
    "district_population_2023_2026",
    "district_schools_summary",
    "taipei_3districts_schools_detail",
    "district_facilities_summary",
    "taipei_3districts_facilities_detail",
    "district_transport_summary",
    "taipei_3districts_transport_stations",
]


def sync_primary_to_gcp():
    print("=" * 70)
    print(f" 啟動資料庫備份作業：本機 PostgreSQL ──► GCP 雲端備援 DB")
    print(f" 執行時間：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    if backup_engine is None:
        raise RuntimeError(
            "找不到 GCP 雲端備援資料庫連線設定！請檢查 backend/.env 中的 GCP_DB_* 或 BACKUP_DB_URL。"
        )

    for table in TABLES_TO_SYNC:
        try:
            print(f"正在讀取主資料庫資料表：{table} ...")
            df = pd.read_sql_table(table, con=primary_engine)

            with backup_engine.begin() as gcp_conn:
                df.to_sql(
                    table,
                    con=gcp_conn,
                    if_exists="replace",
                    index=False,
                    chunksize=1000,
                )
            print(f"  ✅ [{table}] 同步至 GCP 成功（共 {len(df)} 筆）")
        except Exception as e:
            print(f"  ❌ [{table}] 同步失敗：{e}")

    print("\n🎉 所有資料表 GCP 雲端備援同步作業完成！\n")


if __name__ == "__main__":
    sync_primary_to_gcp()