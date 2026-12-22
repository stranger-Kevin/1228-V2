import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from services.api_client import get_house_stations

# 顏色規則：行政區分色（大安紅、中山藍、內湖綠），站點類型分符號（捷運圓形、公車方形）
DISTRICT_COLORS = {"大安區": "#e74c3c", "中山區": "#2471a3", "內湖區": "#229954"}
TYPE_SYMBOLS = {"捷運": "circle", "公車": "square"}


def _classify_type(raw) -> str:
    text = str(raw or "").lower()
    if any(k in text for k in ("metro", "mrt", "捷運")):
        return "捷運"
    if any(k in text for k in ("bus", "公車")):
        return "公車"
    return str(raw or "其他")


def _load_stations():
    data = get_house_stations()
    df = pd.DataFrame(data.get("stations", []))
    if not df.empty:
        # 防呆：非三區站點不顯示、不上色（後端已過濾，前端再擋一層）
        df = df[df["district"].isin(DISTRICT_COLORS)].copy()
        df["type_label"] = df["transport_type"].apply(_classify_type)
    st.session_state.map_stations_df = df


def render_map():
    """地圖分頁：三區分色、捷運／公車分符號標點。"""
    st.subheader("🗺️ 臺北市三區站點地圖")
    st.caption(
        "圖例：顏色分行政區（🔴 大安區、🔵 中山區、🟢 內湖區）；"
        "符號分站點類型（● 捷運、■ 公車）。滑鼠停留看站名、區、類型、地址。"
    )

    # tabs 每次 rerun 全執行：資料快取在 session_state，只載入一次或按鈕重載
    if "map_stations_df" not in st.session_state and not st.session_state.get("map_load_tried"):
        st.session_state.map_load_tried = True
        try:
            _load_stations()
        except Exception as e:
            st.error(f"站點資料載入失敗：{e}")
    if st.button("🔄 重新載入站點資料", key="map_reload"):
        try:
            _load_stations()
        except Exception as e:
            st.error(f"站點資料載入失敗：{e}")

    df = st.session_state.get("map_stations_df")
    if df is None or df.empty:
        st.info("尚無站點資料。確認後端與資料庫已啟動後，按上方按鈕重新載入。")
        return

    col1, col2 = st.columns(2)
    with col1:
        districts = st.multiselect(
            "行政區", list(DISTRICT_COLORS), default=list(DISTRICT_COLORS), key="map_districts"
        )
    with col2:
        types = st.multiselect(
            "站點類型", ["捷運", "公車"], default=["捷運", "公車"], key="map_types"
        )

    view = df[df["district"].isin(districts) & df["type_label"].isin(types)]
    if view.empty:
        st.info("目前篩選條件下沒有站點。")
        return

    fig = go.Figure()
    scatter_cls = getattr(go, "Scattermap", None) or go.Scattermapbox
    for district, color in DISTRICT_COLORS.items():
        for type_label, symbol in TYPE_SYMBOLS.items():
            sub = view[(view["district"] == district) & (view["type_label"] == type_label)]
            if sub.empty:
                continue
            fig.add_trace(
                scatter_cls(
                    lat=sub["lat"],
                    lon=sub["lon"],
                    mode="markers",
                    name=f"{district[:-1]}・{type_label}",  # 短標籤避免圖例面板截掉類型
                    marker=dict(size=10, color=color, symbol=symbol, opacity=0.85),
                    customdata=sub[["station_name", "district", "type_label", "address"]],
                    hovertemplate=(
                        "<b>%{customdata[0]}</b><br>行政區：%{customdata[1]}"
                        "<br>類型：%{customdata[2]}<br>地址：%{customdata[3]}<extra></extra>"
                    ),
                )
            )
    map_layout = dict(
        style="open-street-map",
        center=dict(lat=25.05, lon=121.55),
        zoom=11,
    )
    # 圖例橫排在地圖上方：六條「行政區・類型」一次看完，
    # 避免直排圖例面板太窄、類型文字被截掉看似重複
    legend_layout = dict(
        title="行政區・類型",
        orientation="h",
        yanchor="bottom", y=1.02,
        xanchor="left", x=0,
        font=dict(size=11),
        bgcolor="rgba(255,255,255,0.85)",
    )
    if scatter_cls is getattr(go, "Scattermap", None):
        fig.update_layout(map=map_layout, height=640, margin=dict(l=0, r=0, t=70, b=0),
                          legend=legend_layout)
    else:
        fig.update_layout(mapbox=map_layout, height=640, margin=dict(l=0, r=0, t=70, b=0),
                          legend=legend_layout)
    st.plotly_chart(fig, use_container_width=True)
    st.caption(f"目前顯示 {len(view)} 個站點（資料來源：taipei_3districts_transport_stations）。")
