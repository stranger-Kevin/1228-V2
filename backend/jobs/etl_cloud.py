"""雲端排程入口：只跑四支線上爬蟲，直接寫入 GCP 資料庫。

與本機 etl_scheduler.py 的差別：
- 不跑 clean_pipeline（實價登錄 zip 在本機，季更新手動跑）
- 不跑 db_backup_sync（雲端直接寫 GCP，不需要再同步）
資料庫連線由環境變數 DB_URL 提供（Secret Manager 注入）。
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from etl.scrapers.fetch_facilities import run_fetch_facilities
from etl.scrapers.fetch_gov_data import run_fetch_gov_data
from etl.scrapers.fetch_schools import run_fetch_schools
from etl.scrapers.fetch_tdx_mrt import run_fetch_tdx_mrt


def run_cloud_pipeline():
    print("開始執行雲端資料更新（人口／學校／公設／TDX 站點）...")
    run_fetch_gov_data()
    run_fetch_schools()
    run_fetch_facilities()
    run_fetch_tdx_mrt()
    print("雲端資料更新完成！")


if __name__ == "__main__":
    run_cloud_pipeline()
