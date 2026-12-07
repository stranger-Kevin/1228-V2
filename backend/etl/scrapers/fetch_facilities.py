import sys
import unicodedata
from pathlib import Path
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.database import primary_engine

TARGET_DISTRICTS = ["大安區", "中山區", "內湖區"]
FACILITIES_CSV_URL = "https://data.taipei/api/dataset/b9dc370d-1375-4fb2-9e54-08711799cda8/resource/18ae9e5e-ed1c-4397-99db-9fd9e482ccd9/download"


def pad_display(text: str, width: int, align: str = "left") -> str:
    s = str(text)
    disp_w = sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in s)
    pad = max(0, width - disp_w)
    return (" " * pad + s) if align == "right" else (s + " " * pad)


def run_fetch_facilities():
    print("=" * 70)
    print(" 臺北市三行政區公共設施資料抓取與入庫程序")
    print("=" * 70)

    try:
        df_raw = pd.read_csv(FACILITIES_CSV_URL, encoding="utf-8-sig")
    except UnicodeDecodeError:
        df_raw = pd.read_csv(FACILITIES_CSV_URL, encoding="cp950")

    df_raw.columns = [str(c).strip() for c in df_raw.columns]
    if "行政區" not in df_raw.columns:
        raise ValueError(f"找不到「行政區」欄位，目前抓到的欄位為：{list(df_raw.columns)}")

    str_cols = df_raw.select_dtypes(include=["object", "string"]).columns
    for col in str_cols:
        df_raw[col] = df_raw[col].astype(str).str.strip()

    df_filtered = df_raw[df_raw["行政區"].isin(TARGET_DISTRICTS)].copy()

    area_col = next((c for c in df_filtered.columns if "面積" in c), None)
    df_detail = pd.DataFrame({
        "行政區": df_filtered["行政區"],
        "公共設施分類": df_filtered.get("公共設施分類", ""),
        "公共設施名稱": df_filtered.get("公共設施名稱", ""),
        "段名": df_filtered.get("段名", ""),
        "地號": df_filtered.get("地號", ""),
        "土地面積_平方公尺": pd.to_numeric(df_filtered[area_col], errors="coerce").fillna(0) if area_col else 0,
    })

    df_detail["行政區"] = pd.Categorical(
        df_detail["行政區"], categories=TARGET_DISTRICTS, ordered=True
    )
    df_detail = df_detail.sort_values(["行政區", "公共設施分類", "公共設施名稱"]).reset_index(drop=True)
    df_detail["行政區"] = df_detail["行政區"].astype(str)

    count_pivot = (
        df_detail.groupby(["行政區", "公共設施分類"], observed=False)
        .size()
        .unstack(fill_value=0)
        .reindex(TARGET_DISTRICTS, fill_value=0)
        .reset_index()
    )
    count_pivot.columns.name = None

    cat_cols = [c for c in count_pivot.columns if c != "行政區"]
    count_pivot["公設總數"] = count_pivot[cat_cols].sum(axis=1)

    area_sum = (
        df_detail.groupby("行政區", observed=False)["土地面積_平方公尺"]
        .sum()
        .reindex(TARGET_DISTRICTS, fill_value=0)
        .round(2)
        .reset_index(name="公設總面積_平方公尺")
    )
    summary = pd.merge(count_pivot, area_sum, on="行政區")

    # 直接寫入主要 PostgreSQL 資料庫（不存本機 CSV）
    with primary_engine.begin() as conn:
        df_detail.to_sql("taipei_3districts_facilities_detail", con=conn, if_exists="replace", index=False)
        summary.to_sql("district_facilities_summary", con=conn, if_exists="replace", index=False)

    cols = list(summary.columns)
    col_widths = {
        c: max(sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in str(c)), 8) + 2
        for c in cols
    }
    line_len = sum(col_widths.values())
    print("\n 三行政區公共設施數量與面積統計表：")
    print("=" * line_len)
    print("".join(pad_display(c, col_widths[c], "left" if c == "行政區" else "right") for c in cols))
    print("-" * line_len)
    for _, row in summary.iterrows():
        print("".join(pad_display(row[c], col_widths[c], "left" if c == "行政區" else "right") for c in cols))
    print("=" * line_len)
    print("\n✅ 公設明細與統計總表已直接寫入主資料庫！\n")


if __name__ == "__main__":
    run_fetch_facilities()