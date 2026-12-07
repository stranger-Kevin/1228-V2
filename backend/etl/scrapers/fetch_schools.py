import sys
import unicodedata
from pathlib import Path
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.database import primary_engine

TARGET_DISTRICTS = ["大安區", "中山區", "內湖區"]
SCHOOLS_CSV_URL = "https://data.taipei/api/dataset/99b04b33-2388-433d-bb40-3e7b81db5a2f/resource/d7fe0337-2a54-4a64-95a8-0cd35e66ddd8/download"


def pad_display(text: str, width: int, align: str = "left") -> str:
    """依中文字(寬2)與英數字(寬1)計算實際顯示寬度並補齊空白"""
    s = str(text)
    disp_w = sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in s)
    pad = max(0, width - disp_w)
    return (" " * pad + s) if align == "right" else (s + " " * pad)


def run_fetch_schools():
    print("=" * 70)
    print(" 臺北市三行政區各級學校資料抓取與入庫程序")
    print("=" * 70)

    try:
        df_raw = pd.read_csv(SCHOOLS_CSV_URL, encoding="utf-8-sig")
    except UnicodeDecodeError:
        df_raw = pd.read_csv(SCHOOLS_CSV_URL, encoding="cp950")

    df_raw.columns = [str(c).strip() for c in df_raw.columns]
    str_cols = df_raw.select_dtypes(include=["object", "string"]).columns
    for col in str_cols:
        df_raw[col] = df_raw[col].astype(str).str.strip()

    df_filtered = df_raw[df_raw["行政區"].isin(TARGET_DISTRICTS)].copy()

    df_detail = pd.DataFrame({
        "行政區": df_filtered["行政區"],
        "學層別": df_filtered.get("學層別", ""),
        "隸屬別": df_filtered.get("隸屬別", ""),
        "學校名稱": df_filtered.get("學校名稱", ""),
        "學校代碼": df_filtered.get("學校代碼", ""),
        "民國年": pd.to_numeric(df_filtered.get("民國年", pd.NA), errors="coerce"),
    })

    df_detail["行政區"] = pd.Categorical(
        df_detail["行政區"], categories=TARGET_DISTRICTS, ordered=True
    )
    df_detail = df_detail.sort_values(["行政區", "學層別", "學校名稱"]).reset_index(drop=True)
    df_detail["行政區"] = df_detail["行政區"].astype(str)

    level_pivot = (
        df_detail.groupby(["行政區", "學層別"], observed=False)
        .size()
        .unstack(fill_value=0)
        .reindex(TARGET_DISTRICTS, fill_value=0)
        .reset_index()
    )
    level_pivot.columns.name = None

    count_cols = [c for c in level_pivot.columns if c != "行政區"]
    level_pivot["學校總數"] = level_pivot[count_cols].sum(axis=1)

    # 直接寫入主要 PostgreSQL 資料庫（不存本機 CSV）
    with primary_engine.begin() as conn:
        df_detail.to_sql("taipei_3districts_schools_detail", con=conn, if_exists="replace", index=False)
        level_pivot.to_sql("district_schools_summary", con=conn, if_exists="replace", index=False)

    cols = list(level_pivot.columns)
    col_widths = {
        c: max(sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in str(c)), 6) + 2
        for c in cols
    }

    line_len = sum(col_widths.values())
    print("\n 三行政區各級學校數量統計表：")
    print("=" * line_len)
    print("".join(pad_display(c, col_widths[c], "left" if c == "行政區" else "right") for c in cols))
    print("-" * line_len)
    for _, row in level_pivot.iterrows():
        print("".join(pad_display(row[c], col_widths[c], "left" if c == "行政區" else "right") for c in cols))
    print("=" * line_len)
    print("\n✅ 學校明細與統計總表已直接寫入主資料庫！\n")


if __name__ == "__main__":
    run_fetch_schools()