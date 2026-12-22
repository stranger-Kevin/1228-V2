# 🏙️ 臺北市住宅交易行情與生活機能分析系統

本專案為一套整合 **自動化資料工程（ETL）**、**雙資料庫高可用備援架構（HA Failover）**、**RESTful API 後端** 與 **AI 數據分析顧問** 的全端不動產分析平台。

系統聚焦於臺北市三大核心行政區——**大安區、中山區、內湖區**（2023–2026 年交易資料），透過多維度數據交叉比對「房價單價趨勢」與「區域生活機能（捷運、學校、公共設施、人口）」，協助購屋族與分析師快速掌握市場行情。

## ✅ 功能清單（現狀）

前端共 **四個分頁**：

1. **📊 資料圖表儀表板**：三區房價與交易量比較、歷月單價與交易量趨勢、生活機能指標（人口、學校數、公設總數、捷運站數）。
2. **🗺️ 地圖**：台北市三區捷運／公車站點標點，顏色分行政區（🔴 大安區、🔵 中山區、🟢 內湖區），符號分站點類型（● 捷運、■ 公車）；可多選行政區與站點類型篩選。
3. **🔍 明細查詢**：以行政區、坪數範圍、總價範圍、成交日期區間任選組合查詢住宅交易明細，分頁顯示並附總筆數。
4. **💬 AI 房市顧問聊天**：使用者自帶 Gemini API Key（BYOK），回答前注入即時房價與生活機能彙總數據。

後端目前實際提供 **5 支資料 API 加 1 支健康檢查**（見下方 API 規格表）。

---

## 🛠️ 核心技術棧（Tech Stack）

| 系統層級 | 採用技術 / 套件 | 用途說明 |
| :--- | :--- | :--- |
| **前端介面與視覺化** | `Streamlit`, `Plotly` | 打造四分頁互動介面（儀表板、地圖、明細查詢、AI 房市顧問） |
| **生成式 AI 引擎** | `google-genai` (Gemini API) | 結合即時資料庫上下文注入（Context Injection）與模型自動降級機制 |
| **後端 API 框架** | `FastAPI`, `Uvicorn`, `Pydantic` | 提供 RESTful API、Pydantic 參數與回應模型驗證（行政區以 Enum 限定三區）、自動生成 Swagger 文件 |
| **資料庫與高可用架構** | `PostgreSQL`, `SQLAlchemy`, `GCP Cloud SQL` | 本機主資料庫搭配雲端備援資料庫，實作自動故障轉移（Failover） |
| **資料工程（ETL）** | `Pandas`, `Requests`（另用 Python 標準函式庫 `zipfile`） | 擷取政府開放資料（Data.Taipei / TDX）與清洗內政部實價登錄 |

---

## 📂 專案目錄結構

```text
1228-V2/
├── 不動產成交案件2023-2026/     # 內政部實價登錄原始 zip（112-1 至 115-3，共 15 個）
├── backend/                     # FastAPI 後端與資料管線核心
│   ├── app/
│   │   ├── main.py              # FastAPI 應用程式進入點、CORS 與路由掛載
│   │   ├── controllers/
│   │   │   └── house_controller.py  # 請求協調與回應格式封裝
│   │   ├── models/
│   │   │   ├── database.py          # 雙 DB 引擎初始化與 Failover 查詢機制
│   │   │   └── house_model.py       # Pydantic 資料模型與行政區 Enum 驗證
│   │   ├── routes/
│   │   │   └── house_routes.py      # /house/* API 端點定義
│   │   └── services/
│   │       └── house_service.py     # SQL 聚合查詢與多表 CTE 關聯邏輯
│   ├── etl/
│   │   ├── data/
│   │   │   └── taipei_districts.geojson  # 三區行政區邊界（站點歸區判定用）
│   │   ├── scrapers/                # 外部開放資料爬蟲模組
│   │   │   ├── fetch_gov_data.py    # 抓取各行政區人口統計資料
│   │   │   ├── fetch_schools.py     # 抓取各級學校分布資料
│   │   │   ├── fetch_facilities.py  # 抓取公園、體育場、廣場等公共設施
│   │   │   └── fetch_tdx_mrt.py     # TDX 捷運／公車站點，行政區邊界判定歸區
│   │   └── transformers/
│   │       └── clean_pipeline.py    # 實價登錄解壓縮、住宅過濾、單位換算與入庫
│   ├── jobs/
│   │   ├── db_backup_sync.py        # 手動執行：8 張核心表全量同步至 GCP Cloud SQL
│   │   └── etl_scheduler.py         # 手動執行：依序跑四支爬蟲、實價登錄清洗與備援同步
│   └── .env.example             # 環境變數範本（只放變數名；.env 本身不進版控）
├── frontend/                    # Streamlit 前端應用程式
│   ├── app.py                   # 前端主程式（支援一鍵背景拉起 FastAPI 後端）
│   ├── components/
│   │   ├── charts.py            # 五大 Plotly 互動式統計圖表與明細表
│   │   ├── map_view.py          # 地圖分頁（三區分色、捷運／公車分符號標點）
│   │   ├── transactions.py      # 明細查詢分頁（條件篩選＋分頁）
│   │   └── chat_ui.py           # BYOK 金鑰管理與 Gemini AI 房市顧問介面
│   └── services/
│       └── api_client.py        # 封裝後端 API 呼叫與 AI 上下文摘要組裝
├── .gitignore                   # Git 忽略清單（排除 .env、.venv 等；實價登錄 zip 仍在 repo 內）
├── README.md                    # 專案說明文件
└── requirements.txt             # 直接相依套件清單（dev-kevin 為整理後 11 項全鎖版）
```

---

## 🔄 系統資料流與互動流程

### 1. 資料流向：從外部爬取到雙資料庫備援
```mermaid
flowchart LR
    A["1. 資料來源<br/>實價登錄 + 政府開放資料"] --> B["2. ETL 清洗入庫<br/>(etl_scheduler.py)"]
    B --> C[("3. 本機主資料庫<br/>PostgreSQL")]
    C -- "手動執行全量同步" --> D[("4. 雲端備援庫<br/>GCP Cloud SQL")]
    C & D --> E["5. FastAPI 後端<br/>(異常自動切換備援)"]
```

### 2. 使用者互動：儀表板、地圖、明細查詢與 AI 顧問
```mermaid
flowchart TD
    User(["👤 使用者開啟 Streamlit 網頁"]) --> Choice{"選擇功能分頁"}
    
    Choice -- "📊 數據儀表板" --> API1["呼叫 FastAPI 取得統計數據"]
    API1 --> Chart["渲染 5 組房價與生活機能圖表"]

    Choice -- "🗺️ 地圖" --> API3["呼叫 /house/stations 取得站點經緯度"]
    API3 --> Map["三區分色、捷運／公車分符號標點"]

    Choice -- "🔍 明細查詢" --> API4["呼叫 /house/transactions 依條件查詢"]
    API4 --> Detail["分頁顯示交易明細與總筆數"]
    
    Choice -- "💬 AI 房市顧問" --> Key["輸入個人 Gemini API Key"]
    Key --> API2["自動抓取最新房價當作參考背景"]
    API2 --> AI["Gemini AI 依據真實數據回答問題"]
```

---

## ✨ 專案技術亮點

### 1. 雙資料庫高可用性故障轉移（High Availability Failover）
在 `backend/app/models/database.py` 中實作了 `execute_query_with_failover()` 查詢引擎：
- **連線健康檢查**：啟用 `pool_pre_ping=True` 預先檢測連線池狀態，並設定嚴格的連線超時（主庫 `3 秒`、備援庫 `5 秒`）。
- **無縫容錯切換**：當本機主 PostgreSQL 發生斷線或維護異常時，系統會自動捕獲 `SQLAlchemyError` 並無縫切換至 **GCP Cloud SQL 雲端備援資料庫**，確保前端服務不中斷。
- **備援同步（手動執行）**：透過 `jobs/db_backup_sync.py` 手動將 8 張核心資料表（包含原始明細與聚合總表）全量覆寫同步至雲端；目前無自動排程，備援資料新舊取決於上次手動同步時間。

### 2. AI 房市顧問：BYOK 與防幻覺機制（Context Injection）
在 `frontend/components/chat_ui.py` 中設計了兼顧安全性、成本控制與準確度的 AI 架構：
- **BYOK（Bring Your Own Key）隱私設計**：使用者在網頁端輸入自己的 Google Gemini API Key，金鑰僅暫存於瀏覽器的 `st.session_state` 中，絕不寫入後端伺服器或資料庫。
- **即時數據注入（杜絕模型幻覺）**：每次發問前，系統會動態呼叫 `fetch_house_context()` 擷取最新的三區價格統計、生活機能指標及近 18 筆（三區各 6 個月）成交趨勢，寫入 `system_instruction`，強制 LLM 必須引用真實數據作答。
- **動態模型探索與容錯降級**：自動透過 `client.models.list()` 篩選可用且支援 `generateContent` 的 `Gemini Flash` 模型清單，若單一模型遇到速率限制或異常，會自動輪詢下一個可用模型。

### 3. 嚴謹的實價登錄 ETL 清洗邏輯
在 `backend/etl/transformers/clean_pipeline.py` 中針對內政部實價登錄資料進行標準化處理：
- **交易標的純化**：過濾掉純「土地」與單獨「車位」交易，並篩選 `主要用途` 包含「住」字樣之案件，避免商辦或車位拉低住宅單價。
- **曆法與單位換算**：自動將民國年格式（如 `1130512`）轉換為標準西元日期與 `YYYY-MM` 交易年月；將平方公尺乘以 `0.3025` 換算為「坪」，並以案件 `編號` 進行去重（Deduplication）。

### 4. 站點行政區邊界判定
捷運／公車站點歸區不再用經緯度矩形框選猜測。`fetch_tdx_mrt.infer_district()` 以行政區邊界 point-in-polygon 判定站點落在 大安區、中山區、內湖區 何者之內，落在三區外直接排除；邊界來源與判定規則見下方「站點歸區」與「驗證結果」。

### 5. 一鍵啟動開發體驗（One-Click Launch）
在 `frontend/app.py` 內建 `subprocess` 生命週期管理：直接執行 `python frontend/app.py` 即可自動在背景啟動 FastAPI 伺服器、開啟 `/docs` 互動式 API 文件，並拉起 Streamlit 網頁介面；關閉前端時亦會自動回收後端進程。

---

## 🗄️ 資料庫資料表設計（PostgreSQL）

| 資料表名稱 | 來源腳本 | 內容說明 |
| :--- | :--- | :--- |
| `taipei_house_2023_2026_clean` | `clean_pipeline.py` | 2023–2026 年大安、中山、內湖區清洗後住宅交易明細主表 |
| `district_population_2023_2026` | `fetch_gov_data.py` | 各行政區歷年各月份總人口數統計表 |
| `district_schools_summary` | `fetch_schools.py` | 三行政區各級學校數量統計總表（另存 `*_detail` 明細表） |
| `district_facilities_summary` | `fetch_facilities.py` | 三行政區公園、體育場、廣場等公設數量總表（另存 `*_detail` 明細表） |
| `district_transport_summary` | `fetch_tdx_mrt.py` | 三行政區捷運／公車站點數量統計總表（另存 `taipei_3districts_transport_stations` 站點明細表，含經緯度） |

---

## 🔌 後端 API 端點規格（FastAPI）

後端服務預設運行於 `http://127.0.0.1:8000`，完整互動文件可於 `/docs` 檢視。目前實際提供 **5 支資料 API 加 1 支健康檢查**：

> ⚠️ 後端啟動需要資料庫連線設定（`.env` 中的主資料庫連線資訊）；未設定時後端會直接啟動失敗，連健康檢查 `GET /` 也起不來。

| HTTP 方法 | 端點路徑 | 查詢參數 | 功能說明 |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | 無 | 系統健康檢查（Health Check） |
| `GET` | `/house/price` | `district`（選填：大安區 / 中山區 / 內湖區） | 查詢各區住宅總交易筆數、平均每坪單價（萬元）與平均總價（萬元） |
| `GET` | `/house/trend` | `district`（選填：大安區 / 中山區 / 內湖區） | 查詢 2023–2026 年各行政區歷月房價單價與交易量走勢 |
| `GET` | `/house/area` | 無（一次回三區） | 查詢三區生活機能指標（人口、學校數、公設總數、捷運站數） |
| `GET` | `/house/stations` | `district`（選填） | 查詢捷運／公車站點經緯度（地圖標點用） |
| `GET` | `/house/transactions` | `district`、`min_ping`、`max_ping`、`min_total_price`、`max_total_price`、`date_from`、`date_to`（皆選填）、`limit`（預設 50、上限 200）、`offset` | 住宅交易明細查詢，條件任選組合、依成交日期新到舊分頁回傳並附總筆數 |

### 🗺️ 地圖分頁與 🔍 明細查詢分頁

- **地圖**：以 `taipei_3districts_transport_stations` 的經緯度標點。顏色分行政區（🔴 大安區、🔵 中山區、🟢 內湖區），符號分站點類型（● 捷運、■ 公車），圖例說明文字列於分頁標題下方（地圖上不另設圖例橫條）；可多選行政區與站點類型篩選，滑鼠停留顯示站名、行政區、類型與地址。學校、公設與交易資料目前無經緯度，不在地圖標點範圍。
- **明細查詢**：查 `taipei_house_2023_2026_clean`，可用行政區、坪數範圍、總價範圍、成交日期區間任選組合，結果分頁顯示並附總筆數。
- **限制**：交易主表路名／門牌欄位名稱尚未經資料庫 schema 確認，明細查詢暫不提供路名查詢，待確認欄位後再補。
- **站點歸區（行政區邊界判定）**：`fetch_tdx_mrt.infer_district()` 已改以行政區邊界 point-in-polygon 判定取代經緯度矩形框選。邊界檔 `backend/etl/data/taipei_districts.geojson` 來源為內政部國土測繪中心「鄉鎮市區界線(TWD97經緯度)」（政府資料開放平臺 dataset 7441），經 Taiwan Atlas（dkaoster/taiwan-atlas，MIT）`towns-10t.json` TopoJSON 轉換並裁剪大安、中山、內湖三區；幾何經量化與簡化（比例尺 1:10000），座標 WGS84。判定規則：地址明寫非三區直接排除；有座標以邊界判定為準，落在三區外排除；座標缺漏才以地址區名備援。資料庫若仍是舊框選資料，查詢層短期過濾（只回三區、排除地址明寫非三區、座標範圍收緊）保留作防呆，ETL 重跑驗收後可移除。
- **圖表資料正確性分級**：儀表板區塊 1（價格比較）與區塊 2（歷月趨勢）查交易主表，行政區來自實價登錄原始「鄉鎮市區」欄位直接篩選（`clean_pipeline.py` 以 `isin` 篩三區），非座標框選，數字可信，僅受實價登錄本身申報與清洗條件（排除土地／車位、主要用途含「住」）影響。區塊 3 的人口、學校數、公設總數來自 Data.Taipei 原始「行政區」欄位直接篩選彙總（`fetch_gov_data.py`／`fetch_schools.py`／`fetch_facilities.py` 皆 `isin` 篩三區），不受框選誤歸影響，可信。區塊 3 的捷運站數量來自 `district_transport_summary`；站點歸區已改行政區邊界判定，並已於 2026-12-22 在學校重跑站點 ETL，明細與總表已以邊界歸區重算，儀表板站數為重算後的正確值（見「驗證結果」），不再是舊框選近似值。

- **重跑站點 ETL（只跑站點，不跑全管線）**：在專案根目錄、venv 啟用狀態下執行 `python backend/etl/scrapers/fetch_tdx_mrt.py`。它只重抓 TDX 捷運與公車站點、以邊界判定歸區，並重寫 `taipei_3districts_transport_stations` 與 `district_transport_summary` 兩張表，不動其他資料表。跑完重啟後端，在地圖分頁按「重新載入站點資料」，確認士林、南港方向站點消失，儀表板捷運站數同步更新。


## 🧪 驗證結果（學校實跑）

- **驗收日期**：2026-12-22，於學校電腦以 `dev-kevin` 分支實跑通過。
- **前端四分頁**：儀表板、地圖、明細查詢、AI 房市顧問皆可開啟；地圖三區分色、捷運圓形／公車方形標點正常，地圖上方不設圖例橫條。
- **站點邊界判定重跑**：重跑 `python backend/etl/scrapers/fetch_tdx_mrt.py` 成功寫入主資料庫。邊界來源為內政部國土測繪中心「鄉鎮市區界線(TWD97經緯度)」（政府資料開放平臺 dataset 7441），經 Taiwan Atlas 轉換並裁剪三區（詳見上方「站點歸區」）。
- **重算後站點統計**（`district_transport_summary`）：

| 行政區 | 捷運站（Metro） | 公車站（Bus） | 總計 |
| :--- | ---: | ---: | ---: |
| 大安區 | 10 | 145 | 155 |
| 中山區 | 6 | 154 | 160 |
| 內湖區 | 7 | 190 | 197 |

## ⚠️ 已知限制與安全待辦

- **路名查詢未提供**：交易主表路名／門牌欄位名稱尚未經資料庫 schema 確認，明細查詢暫不提供路名查詢；學校、公設與交易資料無經緯度，地圖只標捷運／公車站點，不做交易熱力圖。
- **備援同步為手動**：`db_backup_sync.py` 為手動全量覆寫、無自動排程，備援資料新舊取決於上次同步時間；Failover 只捕捉 `SQLAlchemyError`。
- **`.env` 安全待辦**：`dev-kevin` 已將 `backend/.env` 移出版控追蹤並提供 `backend/.env.example`，但其他分支（`main`、`dev-ruby`、`dev-kenny`）與舊 commit 歷史仍含 `.env`，且其中金鑰（TDX、學校 PostgreSQL、GCP Cloud SQL）尚未輪換。徹底處理需輪換金鑰並同步其他分支／清除歷史；在輪換前請勿把本機 `.env` 再次 commit 或 push。
- **查詢層防呆保留**：站點查詢仍保留只回三區等短期過濾作防呆；資料已以邊界判定重算，後續確認無誤後可移除。

## 🚀 團隊協作與快速啟動指南

### 1. 下載專案並切換至個人開發分支
請先確認已接受 GitHub 協作者邀請，並切換到對應的專屬分支進行開發（請勿直接推送至 `main`）：

```bash
git clone https://github.com/stranger-Kevin/1228-V2.git
cd 1228-V2

# Ruby 請執行：
git checkout dev-ruby

# Kenny 請執行：
git checkout dev-kenny

# Kevin 請執行：
git checkout dev-kevin


# 建立虛擬環境
python -3.12 -m venv .venv

# 啟動虛擬環境
.venv\Scripts\activate      # Windows
# source .venv/bin/activate # Mac / Linux

# 安裝專案相依套件（dev-kevin 為整理後 11 項直接相依；其他分支可能仍為舊清單）
pip install -r requirements.txt


# 建立 backend/.env（程式固定讀 backend/.env，不是根目錄 .env）
# Windows:     copy backend\.env.example backend\.env
# Mac / Linux: cp backend/.env.example backend/.env
# 再照 backend/.env.example 的變數名，填入本機 PostgreSQL / GCP Cloud SQL / TDX 連線資訊
# （.env 已排除版控，clone 不會拿到，需自行建立；未設定資料庫連線，後端連健康檢查都起不來）

# （首次執行）執行 ETL 管線清洗實價登錄與開放資料並寫入資料庫
python backend/jobs/etl_scheduler.py

#開啟dashboard
python frontend/app.py
```

---

## 👶 嬰兒版：git clone 後每一步（PowerShell）

> 假設工具齊全：Git、Python 3.12 已安裝。以下全部在 PowerShell 執行，一步一個指令區塊；每步先看「看到這樣才算對」，不對就停，不要往下跑。

### 第 1 步：clone 並切 dev-kevin 分支

```powershell
git clone https://github.com/stranger-Kevin/1228-V2.git
cd 1228-V2
git checkout dev-kevin
```

✅ 看到這樣才算對：最後一行顯示 `Switched to branch 'dev-kevin'`，或 `Already on 'dev-kevin'`。
❌ 不對就停：出現 `not found` 或權限錯誤，先確認 GitHub 協作者邀請已接受。

### 第 2 步：確認人在專案目錄

```powershell
Get-ChildItem
```

✅ 看到這樣才算對：清單裡有 `backend`、`frontend`、`README.md`、`requirements.txt`。
❌ 不對就停：沒有這些，先 `cd` 進 `1228-V2` 目錄再重看。

### 第 3 步：建 Python 3.12 虛擬環境並啟用

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

✅ 看到這樣才算對：PowerShell 提示字元最前面出現 `(.venv)`。
❌ 不對就停：若出現「因為這個系統上已停用指令碼執行」之類的執行原則錯誤，先執行下面這行，再重跑啟用指令：

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 第 4 步：裝套件（11 項版）

```powershell
pip install -r requirements.txt
```

✅ 看到這樣才算對：最後顯示 `Successfully installed`，且沒有紅色 `ERROR`。
❌ 不對就停：出現 `ERROR` 先截圖，不要繼續；常見原因是 Python 不是 3.12 或網路擋住。

### 第 5 步：建立 backend/.env 並填值

兩種方式擇一。方式 A 照範本建（推薦）：

```powershell
Copy-Item backend\.env.example backend\.env
notepad backend\.env
```

方式 B 從其他分支單獨拉既有 `.env`（其他分支仍追蹤該檔時；拉下來只供本機使用，**不要 commit**）：

```powershell
git checkout origin/main -- backend/.env
git restore --staged backend/.env
git status
```

✅ 看到這樣才算對（方式 B）：`backend` 資料夾裡有 `.env`，且 `git status` 沒有把 `.env` 列為待提交。
❌ 不對就停：`git status` 若顯示 `.env` 已暫存，先 `git restore --staged backend/.env` 取消暫存，絕不要提交。

在記事本裡照變數名填值，填完存檔關閉：

- 主資料庫（學校本機 PostgreSQL）：填 `DB_URL`，或分開填 `DB_HOST`、`DB_NAME`、`DB_USER`、`DB_PASSWORD`（`DB_PORT` 不填預設 5432）。二選一，不要兩種都填。
- 備援資料庫（GCP Cloud SQL）：填 `BACKUP_DB_URL`，或分開填 `BACKUP_DB_HOST`、`BACKUP_DB_NAME`、`BACKUP_DB_USER`、`BACKUP_DB_PASSWORD`。二選一。
- TDX：填 `TDX_CLIENT_ID` 與 `TDX_CLIENT_SECRET`。

✅ 看到這樣才算對：`backend` 資料夾裡有 `.env` 檔案，且主庫、備援、TDX 三組都已填。
❌ 不對就停：`.env` 放在專案根目錄是錯的，程式固定讀 `backend\.env`。沒填資料庫連線，後端連健康檢查都起不來。

### 第 6 步：確認資料已入庫

先開瀏覽器或用下面指令打 API 前，先確認資料庫裡有表。若學校主庫已入庫，這步用 psql 查筆數（帳號、資料庫名換成你的）：

```powershell
psql -U 你的帳號 -d 你的資料庫名 -c "SELECT count(*) FROM taipei_house_2023_2026_clean;"
```

✅ 看到這樣才算對：回傳筆數大於 0。
❌ 不對就停：表不存在或筆數 0，代表還沒入庫。首次入庫要跑 ETL（會依序抓人口、學校、公設、捷運、清洗實價登錄並同步備援，任一支失敗整條中斷）：

```powershell
python backend/jobs/etl_scheduler.py
```

跑完再重查筆數；若學校主庫本來就有資料，不要重跑全管線。

若只有站點歸區需要更新（例如拉到邊界判定新版後），只重跑站點 ETL 一支，不要跑全管線：

```powershell
python backend/etl/scrapers/fetch_tdx_mrt.py
```

✅ 看到這樣才算對：印出三行政區大眾運輸站點統計總表，並顯示站點明細及統計總表已直接寫入主資料庫。

### 第 7 步：一鍵啟動

```powershell
python frontend/app.py
```

✅ 看到這樣才算對：PowerShell 依序印出「正在背景啟動 FastAPI 後端伺服器…」「正在開啟 FastAPI 互動文件 (http://127.0.0.1:8000/docs)…」「正在啟動 Streamlit 儀表板並自動開啟瀏覽器…」；瀏覽器自動開 `/docs` 分頁，Streamlit 儀表板在 `http://localhost:8501` 開啟。
❌ 不對就停：瀏覽器開了但沒資料，先看第 9 步常見卡住，不要重複啟動。

### 第 8 步：驗證五支資料 API、健檢與四個分頁

瀏覽器逐一開下面六個網址（1 支健康檢查加 5 支資料 API）：

```text
http://127.0.0.1:8000/
http://127.0.0.1:8000/house/price
http://127.0.0.1:8000/house/trend
http://127.0.0.1:8000/house/area
http://127.0.0.1:8000/house/stations
http://127.0.0.1:8000/house/transactions
```

✅ 看到這樣才算對：`/` 回 `{"status":"ok",...}`；五支資料 API 都回 JSON 資料（不是 503）；Streamlit 四個分頁（📊 資料圖表儀表板、🗺️ 地圖、🔍 明細查詢、💬 AI 房市顧問聊天）皆可開啟，儀表板有圖、地圖有三區分色站點、明細查詢可依條件查到結果。
❌ 不對就停：API 回 503 是資料庫連不上或表不存在，回去檢查第 5、6 步。

### 第 9 步：常見卡住

- **8000 被佔**：一鍵啟動失敗但不報錯、看起來像開了但沒資料。先查誰佔用，關掉舊的後端再重跑第 7 步：

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen
```

- **.env 放錯位置**：放在根目錄沒用，必須是 `backend\.env`。
- **沒填 DB 連線**：後端直接啟動失敗，連 `GET /` 都起不來，先補第 5 步。
- **GCP 白名單**：主庫連不上切備援時，若 GCP Cloud SQL 沒放行目前網路 IP，備援也連不上，API 回 503。先到 GCP 主控台把目前 IP 加入授權網路。
- **停掉服務**：在跑著的 PowerShell 按 `Ctrl+C`，Streamlit 關閉時會一併回收背景 FastAPI。
