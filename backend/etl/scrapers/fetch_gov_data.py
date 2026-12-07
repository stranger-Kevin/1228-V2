import sys
from pathlib import Path
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.database import primary_engine

TARGET_DISTRICTS = ["大安區", "中山區", "內湖區"]
POPULATION_CSV_URL = "https://data.taipei/api/dataset/6a1dbb4e-e99c-4e67-ab09-f6d83852dc99/resource/9681db4c-fb1b-4a23-9013-e74483b6b046/download"


def run_fetch_gov_data():
    print("=" * 70)
    print(" 臺北市三行政區 2023-2026 年人口統計抓取與入庫程序")
    print("=" * 70)

    try:
        df_raw = pd.read_csv(POPULATION_CSV_URL, encoding="utf-8-sig")
    except UnicodeDecodeError:
        df_raw = pd.read_csv(POPULATION_CSV_URL, encoding="cp950")

    df_raw.columns = [c.strip() for c in df_raw.columns]
    df_raw["行政區"] = df_raw["行政區"].astype(str).str.strip()
    df_filtered = df_raw[df_raw["行政區"].isin(TARGET_DISTRICTS)].copy()

    roc_year = pd.to_numeric(df_filtered["年份"], errors="coerce")
    df_clean = pd.DataFrame({
        "行政區": df_filtered["行政區"],
        "西元年": roc_year + 1911,
        "民國年": roc_year,
        "月份": pd.to_numeric(df_filtered["月份"], errors="coerce"),
        "戶數": pd.to_numeric(df_filtered["戶數"], errors="coerce"),
        "總人口數": pd.to_numeric(df_filtered["人口數_合計數量"], errors="coerce"),
        "男性人口數": pd.to_numeric(df_filtered["人口數_男數量"], errors="coerce"),
        "女性人口數": pd.to_numeric(df_filtered["人口數_女數量"], errors="coerce"),
    })

    df_clean = df_clean[(df_clean["西元年"] >= 2023) & (df_clean["西元年"] <= 2026)].copy()

    df_yearly = (
        df_clean.sort_values(["西元年", "月份"])
        .drop_duplicates(subset=["行政區", "西元年"], keep="last")
    )

    df_yearly["行政區"] = pd.Categorical(df_yearly["行政區"], categories=TARGET_DISTRICTS, ordered=True)
    df_yearly = df_yearly.sort_values(["行政區", "西元年"]).reset_index(drop=True)
    df_yearly["行政區"] = df_yearly["行政區"].astype(str)

    # 直接寫入主要 PostgreSQL 資料庫（不存本機 CSV）
    table_name = "district_population_2023_2026"
    with primary_engine.begin() as conn:
        df_yearly.to_sql(table_name, con=conn, if_exists="replace", index=False)

    print("\n 三行政區 2023-2026 年每年人口統計表：")
    print("=" * 98)
    print(f"{'行政區':<6} {'西元年':>6} {'民國年':>6} {'月份':>4} {'戶數':>10} {'總人口數':>10} {'男性人口數':>10} {'女性人口數':>10}")
    print("-" * 98)
    for _, r in df_yearly.iterrows():
        print(
            f"{r['行政區']:<6} "
            f"{int(r['西元年']):>8} "
            f"{int(r['民國年']):>8} "
            f"{int(r['月份']):>6} "
            f"{int(r['戶數']):>10} "
            f"{int(r['總人口數']):>10} "
            f"{int(r['男性人口數']):>12} "
            f"{int(r['女性人口數']):>12}"
        )
    print("=" * 98)
    print(f"\n✅ 2023-2026 年度人口統計已直接寫入主資料庫資料表：{table_name}\n")


if __name__ == "__main__":
    run_fetch_gov_data()