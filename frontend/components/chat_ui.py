import streamlit as st
from google import genai
from google.genai import types
from services.api_client import fetch_house_context


def render_chat_advisor():
    """渲染 AI 房市顧問聊天分頁"""
    st.subheader("💬 AI 臺北市房市數據分析顧問")

    if "user_gemini_key" not in st.session_state:
        st.session_state.user_gemini_key = ""
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [
            {
                "role": "assistant",
                "content": "您好！我已連接臺北市住宅交易行情資料庫（大安區、中山區、內湖區）。請問有什麼購屋條件、單價比較或區域機能想了解的嗎？",
            }
        ]

    # --- 狀態 A：尚未提供 API Key ---
    if not st.session_state.user_gemini_key:
        st.info(
            "🔑 請先在下方提供您的 **Google Gemini API Key** 以啟動 AI 房市顧問聊天功能（金鑰僅暫存於本次網頁瀏覽中，不會儲存至伺服器）。"
        )

        with st.form("api_key_form"):
            key_input = st.text_input(
                "輸入 Google Gemini API Key",
                type="password",
                placeholder="AIzaSy...",
            )
            submitted_key = st.form_submit_button("🚀 啟動 AI 聊天功能", type="primary")

            if submitted_key:
                if key_input.strip():
                    st.session_state.user_gemini_key = key_input.strip()
                    st.rerun()
                else:
                    st.error("請輸入有效的 API Key！")

        st.markdown(
            """
        **啟動後您可以詢問的問題範例：**
        * 「請比較大安區、中山區與內湖區的每坪單價與生活機能差異。」
        * 「如果我的購屋預算在 3,500 萬元左右，且重視捷運便利性，推薦哪一區？」
        * 「目前這三個行政區的成交量佔比與近期價格走勢如何？」
        """
        )

    # --- 狀態 B：已提供 API Key，顯示聊天介面 ---
    else:
        top_col1, top_col2, top_col3 = st.columns([6, 2, 2])
        with top_col1:
            st.caption("✅ AI 顧問已連線 ｜ 數據範圍：**大安區、中山區、內湖區**")
        with top_col2:
            if st.button("🗑️ 清除對話紀錄", use_container_width=True):
                st.session_state.chat_messages = [
                    {
                        "role": "assistant",
                        "content": "對話紀錄已清除！請問還有什麼想了解的房市問題嗎？",
                    }
                ]
                st.rerun()
        with top_col3:
            if st.button("🔄 更換 / 移除金鑰", use_container_width=True):
                st.session_state.user_gemini_key = ""
                st.rerun()

        chat_container = st.container(height=420)
        with chat_container:
            for msg in st.session_state.chat_messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

        with st.form("chat_input_form", clear_on_submit=True):
            input_col, btn_col = st.columns([8, 2])
            with input_col:
                user_prompt = st.text_input(
                    "輸入問題",
                    placeholder="請輸入您想詢問的房市問題（例如：比較三區單價與捷運數量）...",
                    label_visibility="collapsed",
                )
            with btn_col:
                send_clicked = st.form_submit_button(
                    "發送", type="primary", use_container_width=True
                )

        if send_clicked and user_prompt.strip():
            st.session_state.chat_messages.append(
                {"role": "user", "content": user_prompt}
            )
            with chat_container:
                with st.chat_message("user"):
                    st.markdown(user_prompt)

                with st.chat_message("assistant"):
                    with st.spinner("正在調閱即時資料庫數據並分析中..."):
                        try:
                            house_context = fetch_house_context()

                            system_instruction = f"""
                            你是一位專業、客觀的臺北市房地產數據分析師。
                            請完全依據以下從資料庫 API 取得的真實數據回答使用者問題，並引用具體數字（如每坪單價、平均總價、捷運站數、學校數或公設地號筆數（地號筆數不是設施座數，不可說成公設有幾座））來佐證，切勿憑空捏造數據。
                            回覆請使用繁體中文，語氣親切專業，重點處可用條列式整理。

                            【即時資料庫統計數據】：
                            {house_context}
                            """

                            contents = []
                            for m in st.session_state.chat_messages:
                                role = "user" if m["role"] == "user" else "model"
                                contents.append(
                                    types.Content(
                                        role=role,
                                        parts=[
                                            types.Part.from_text(text=m["content"])
                                        ],
                                    )
                                )

                            client = genai.Client(
                                api_key=st.session_state.user_gemini_key
                            )

                            available_models = [
                                m.name.replace("models/", "")
                                for m in client.models.list()
                                if "generateContent" in (m.supported_actions or [])
                                and "gemini" in m.name.lower()
                            ]
                            flash_models = [
                                m for m in available_models if "flash" in m.lower()
                            ]
                            candidate_models = (
                                flash_models if flash_models else available_models
                            )

                            response = None
                            last_error = None

                            for model_name in candidate_models:
                                try:
                                    response = client.models.generate_content(
                                        model=model_name,
                                        contents=contents,
                                        config=types.GenerateContentConfig(
                                            system_instruction=system_instruction,
                                        ),
                                    )
                                    break
                                except Exception as model_err:
                                    last_error = model_err
                                    continue

                            if response is None:
                                raise last_error

                            reply_text = response.text
                            st.markdown(reply_text)
                            st.session_state.chat_messages.append(
                                {"role": "assistant", "content": reply_text}
                            )
                        except Exception as e:
                            st.error(
                                f"AI 回覆發生錯誤（請檢查 API Key 是否正確或稍後再試）：{e}"
                            )