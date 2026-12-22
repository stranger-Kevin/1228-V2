import pandas as pd
import plotly.express as px
import streamlit as st
from services.api_client import get_house_area, get_house_price, get_house_trend


def render_dashboard():
    """渲染數據圖表儀表板分頁"""
    # --- 區塊 1：呼叫 API 1 (/house/price) ---
    st.subheader("1. 各行政區住宅價格與交易量比較")
    try:
        res_price = get_house_price()
        df_price = pd.DataFrame(res_price.get("data", []))

        if not df_price.empty:
            col1, col2 = st.columns(2)
            with col1:
                fig1 = px.bar(
                    df_price,
                    x="district",
                    y="avg_price_per_ping",
                    color="district",
                    title="各區平均每坪單價（萬元）",
                    text_auto=True,
                    labels={
                        "district": "行政區",
                        "avg_price_per_ping": "平均每坪單價（萬元）",
                    },
                )
                st.plotly_chart(fig1, use_container_width=True)
            with col2:
                fig2 = px.pie(
                    df_price,
                    names="district",
                    values="transaction_count",
                    title="各區住宅成交量佔比",
                    labels={
                        "district": "行政區",
                        "transaction_count": "成交筆數",
                    },
                )
                st.plotly_chart(fig2, use_container_width=True)
        else:
            st.warning("目前 /house/price 查無資料，請確認資料庫欄位名稱是否正確。")
    except Exception as e:
        st.error(f"無法連線至 API (/house/price)：{e}")

    # --- 區塊 2：呼叫 API 2 (/house/trend) ---
    st.subheader("2. 歷年各月份住宅成交趨勢")
    try:
        res_trend = get_house_trend()
        df_trend = pd.DataFrame(res_trend.get("trend", []))

        if not df_trend.empty:
            col3, col4 = st.columns(2)
            with col3:
                fig3 = px.line(
                    df_trend,
                    x="trade_year_month",
                    y="avg_price_per_ping",
                    color="district",
                    markers=True,
                    title="歷年每坪單價走勢（萬元）",
                    labels={
                        "trade_year_month": "交易年月",
                        "avg_price_per_ping": "平均每坪單價（萬元）",
                        "district": "行政區",
                    },
                )
                st.plotly_chart(fig3, use_container_width=True)
            with col4:
                fig4 = px.bar(
                    df_trend,
                    x="trade_year_month",
                    y="trade_count",
                    color="district",
                    barmode="group",
                    title="歷年各月成交件數變化",
                    labels={
                        "trade_year_month": "交易年月",
                        "trade_count": "成交件數",
                        "district": "行政區",
                    },
                )
                st.plotly_chart(fig4, use_container_width=True)
    except Exception as e:
        st.error(f"無法連線至 API (/house/trend)：{e}")

    # --- 區塊 3：呼叫 API 3 (/house/area) ---
    st.subheader("3. 行政區捷運站點、人口與公設地號筆數")
    st.caption(
        "註：公設數字是地籍清冊的地號筆數，不是設施座數；同一座公園會拆成多筆地號。定義只含公園綠地、體育場、廣場、兒遊四類。人口數另列於下方明細表。"
    )
    try:
        res_area = get_house_area()
        df_area = pd.DataFrame(res_area.get("areas", []))

        if not df_area.empty:
            fig5 = px.bar(
                df_area,
                x="district",
                y=["mrt_station_count", "school_count", "facility_count"],
                barmode="group",
                text_auto=True,
                title="各區捷運站數、學校數與公設地號筆數比較",
                labels={
                    "district": "行政區",
                    "value": "數量",
                    "variable": "設施類型",
                },
            )
            newnames = {
                "mrt_station_count": "捷運站數量",
                "school_count": "學校總數",
                "facility_count": "公設地號筆數",
            }
            fig5.for_each_trace(lambda t: t.update(name=newnames.get(t.name, t.name)))
            st.plotly_chart(fig5, use_container_width=True)

            df_display = df_area.rename(
                columns={
                    "district": "行政區",
                    "population": "最新總人口數",
                    "school_count": "學校總數",
                    "facility_count": "公設地號筆數",
                    "mrt_station_count": "捷運站數量",
                }
            )
            st.dataframe(df_display, use_container_width=True, hide_index=True)
    except Exception as e:
        st.error(f"無法連線至 API (/house/area)：{e}")