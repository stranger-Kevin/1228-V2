import sys
import zipfile
from pathlib import Path
import pandas as pd

# 確保可匯入 backend/app/models/database.py
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.database import primary_engine

PROJECT_ROOT = BACKEND_DIR.parent  # 即 C:\Users\SCE\V2


def parse_roc_date(val):
    s = str(val).strip()
    if s.isdigit() and len(s) >= 6:
        roc_year = int(s[:-4])
        month = int(s[-4:-2])
        day = int(s[-2:])
        return pd.Timestamp(year=roc_year + 1911, month=month, day=day)
    return pd.NaT


def run_clean_real_estate():
    print("=" * 70)
    print(" 臺北市住宅實價登錄資料清洗與入庫程序")
    print("=" * 70)

    # 指向 V2 底下的「不動產成交案件2023-2026」資料夾
    zip_dir = PROJECT_ROOT / "不動產成交案件2023-2026"
    if not zip_dir.exists():
        raise FileNotFoundError(f"找不到原始壓縮檔資料夾：{zip_dir}")

    all_dfs = []
    for zip_path in sorted(zip_dir.glob("*.zip")):
        season_name = zip_path.stem
        with zipfile.ZipFile(zip_path, "r") as z:
            if "A_lvr_land_A.csv" in z.namelist():
                with z.open("A_lvr_land_A.csv") as f:
                    df = pd.read_csv(f, skiprows=[1], low_memory=False)
                    df["資料季別"] = season_name
                    all_dfs.append(df)
                    print(f"已讀取 {season_name}：{len(df)} 筆")

    raw_df = pd.concat(all_dfs, ignore_index=True)
    print(f"\n合併總筆數：{len(raw_df)} 筆")

    # 篩選大安區、中山區、內湖區
    target_districts = ["大安區", "中山區", "內湖區"]
    df_clean = raw_df[raw_df["鄉鎮市區"].isin(target_districts)].copy()

    # 排除土地、商辦及單獨車位交易（保留住宅類）
    df_clean = df_clean[~df_clean["交易標的"].isin(["土地", "車位"])]
    df_clean = df_clean[df_clean["主要用途"].astype(str).str.contains("住", na=False)]

    # 民國年轉西元日期，並篩選 2023–2026 年
    df_clean["交易日期"] = df_clean["交易年月日"].apply(parse_roc_date)
    df_clean = df_clean.dropna(subset=["交易日期"])
    df_clean["交易年份"] = df_clean["交易日期"].dt.year
    df_clean["交易年月"] = df_clean["交易日期"].dt.to_period("M").astype(str)
    df_clean = df_clean[df_clean["交易年份"].between(2023, 2026)]

    # 換算坪數與每坪單價（萬元），並去除重複案件
    df_clean["建物移轉總面積坪"] = (
        pd.to_numeric(df_clean["建物移轉總面積平方公尺"], errors="coerce") * 0.3025
    )
    df_clean["總價萬元"] = pd.to_numeric(df_clean["總價元"], errors="coerce") / 10000
    df_clean["單價萬元每坪"] = (
        pd.to_numeric(df_clean["單價元平方公尺"], errors="coerce") / 0.3025 / 10000
    )
    df_clean = df_clean.drop_duplicates(subset=["編號"])

    # 直接寫入主要 PostgreSQL 資料庫（不存本機 CSV）
    table_name = "taipei_house_2023_2026_clean"
    with primary_engine.begin() as conn:
        df_clean.to_sql(
            table_name,
            con=conn,
            if_exists="replace",
            index=False,
            chunksize=1000,
        )

    print(f"✅ 清洗完成！共 {len(df_clean)} 筆住宅交易已直接寫入主資料庫資料表：{table_name}\n")


if __name__ == "__main__":
    run_clean_real_estate()