import pandas as pd
import streamlit as st
from services.api_client import get_house_transactions

PAGE_SIZE = 50
DISTRICTS = ["全部", "大安區", "中山區", "內湖區"]


def _run_query(params: dict, offset: int):
    result = get_house_transactions({**params, "limit": PAGE_SIZE, "offset": offset})
    st.session_state.tx_result = result
    st.session_state.tx_params = params
    st.session_state.tx_offset = offset


def render_transactions():
    """明細查詢分頁：條件任選組合，後端分頁。"""
    st.subheader("🔍 住宅交易明細查詢")
    st.caption("條件任選組合，不填就是不限。路名查詢待資料庫欄位確認後再補。")

    col1, col2, col3 = st.columns(3)
    with col1:
        district = st.selectbox("行政區", DISTRICTS, key="tx_district")
        min_ping = st.number_input("最小坪數（0＝不限）", min_value=0.0, value=0.0, key="tx_min_ping")
        max_ping = st.number_input("最大坪數（0＝不限）", min_value=0.0, value=0.0, key="tx_max_ping")
    with col2:
        min_total = st.number_input("最小總價萬元（0＝不限）", min_value=0.0, value=0.0, key="tx_min_total")
        max_total = st.number_input("最大總價萬元（0＝不限）", min_value=0.0, value=0.0, key="tx_max_total")
    with col3:
        date_from = st.date_input("成交日期起（可留空）", value=None, key="tx_date_from")
        date_to = st.date_input("成交日期迄（可留空）", value=None, key="tx_date_to")

    if st.button("查詢", key="tx_search"):
        params = {
            "district": None if district == "全部" else district,
            "min_ping": min_ping or None,
            "max_ping": max_ping or None,
            "min_total_price": min_total or None,
            "max_total_price": max_total or None,
            "date_from": date_from.isoformat() if date_from else None,
            "date_to": date_to.isoformat() if date_to else None,
        }
        try:
            _run_query(params, 0)
        except Exception as e:
            st.error(f"查詢失敗：{e}")

    result = st.session_state.get("tx_result")
    if not result:
        st.info("設定條件後按「查詢」。")
        return

    total = result.get("total", 0)
    offset = st.session_state.get("tx_offset", 0)
    rows = result.get("transactions", [])
    st.write(f"符合條件共 **{total}** 筆，目前顯示第 {offset + 1 if rows else 0}–{offset + len(rows)} 筆。")

    if rows:
        df = pd.DataFrame(rows).rename(columns={
            "transaction_id": "編號",
            "district": "行政區",
            "trade_date": "成交日期",
            "area_ping": "坪數",
            "total_price": "總價（萬元）",
            "price_per_ping": "單價（萬元/坪）",
        })
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("沒有符合條件的交易。")

    col_prev, col_next = st.columns(2)
    with col_prev:
        if st.button("⬅ 上一頁", key="tx_prev", disabled=offset <= 0):
            try:
                _run_query(st.session_state.tx_params, max(0, offset - PAGE_SIZE))
                st.rerun()
            except Exception as e:
                st.error(f"查詢失敗：{e}")
    with col_next:
        if st.button("下一頁 ➡", key="tx_next", disabled=offset + PAGE_SIZE >= total):
            try:
                _run_query(st.session_state.tx_params, offset + PAGE_SIZE)
                st.rerun()
            except Exception as e:
                st.error(f"查詢失敗：{e}")
