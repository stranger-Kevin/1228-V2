import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from etl.scrapers.fetch_facilities import run_fetch_facilities
from etl.scrapers.fetch_gov_data import run_fetch_gov_data
from etl.scrapers.fetch_schools import run_fetch_schools
from etl.scrapers.fetch_tdx_mrt import run_fetch_tdx_mrt
from etl.transformers.clean_pipeline import run_clean_real_estate
from jobs.db_backup_sync import sync_primary_to_gcp


def run_all_pipeline():
    print("🚀 開始執行完整資料管線（爬蟲抓取 -> Pandas 清洗入庫 -> GCP 雲端備援同步）...\n")

    run_fetch_gov_data()
    run_fetch_schools()
    run_fetch_facilities()
    run_fetch_tdx_mrt()
    run_clean_real_estate()
    sync_primary_to_gcp()

    print("🏁 全部資料更新與 GCP 備援同步皆已完成！")


if __name__ == "__main__":
    run_all_pipeline()