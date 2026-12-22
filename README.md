# 🏙️ 臺北市住宅交易行情與生活機能分析系統

## 1. 這是什麼？

這是一個看臺北市房市的網站。

- 只看三區：**大安區、中山區、內湖區**。
- 交易資料期間：**2023–2026 年**。
- 可以看房價、成交量、生活機能、站點地圖。
- 也可以查單筆交易明細。
- 還可以問 AI 房市顧問。

### 先看懂幾個詞

- **ETL**：把外面的資料抓回來、清乾淨、放進資料庫。
- **API**：前端向後端拿資料的窗口。
- **Failover**：主資料庫壞掉時，自動改用備援資料庫。
- **BYOK**：使用者自己提供 AI 金鑰。
- **邊界判定（point-in-polygon）**：看一個座標點落在那一個行政區的邊界裡面。
- **schema**：資料庫裡的表名、欄位名與欄位型別清單。

---

## 2. 能做什麼？

網站有四個分頁。

### 📊 資料圖表儀表板

- 看三區房價。
- 看三區成交量。
- 看歷月房價與成交量變化。
- 看人口、學校數、公設總數、捷運站數。

### 🗺️ 地圖

- 地圖只標捷運站與公車站。
- 顏色分行政區：
  - 🔴 大安區
  - 🔵 中山區
  - 🟢 內湖區
- 符號分站點類型：
  - ● 捷運
  - ■ 公車
- 可以多選行政區。
- 可以多選站點類型。
- 滑鼠停在站點上，可以看站名、行政區、類型與地址。
- 學校、公設、交易資料目前沒有經緯度。
- 所以這三類資料不在地圖上標點。

### 🔍 明細查詢

可以任選條件查住宅交易：

- 行政區
- 坪數範圍
- 總價範圍
- 成交日期區間

結果會分頁顯示。
結果也會顯示符合條件的總筆數。

### 💬 AI 房市顧問聊天

- 使用者輸入自己的 Gemini API Key。
- 金鑰只放在目前瀏覽器工作階段。
- 金鑰不寫入後端。
- 金鑰不寫入資料庫。
- 每次發問前，系統先抓最新房價與生活機能彙總。
- 系統也會抓近 18 筆成交趨勢。
- 這是三區各 6 個月的趨勢。
- 系統把這些真實數字交給 AI。
- AI 再依數字回答。
- 這是為了減少 AI 自己編數字。
- 如果一個 Gemini Flash 模型不能用，系統會試下一個可用模型。

---

## 3. 怎麼跑？

第一次使用，請直接照最後的「嬰兒版」第 1 步做到第 9 步。

先記住四件事：

1. Kevin 用 `dev-kevin` 分支。
2. Ruby 用 `dev-ruby` 分支。
3. Kenny 用 `dev-kenny` 分支。
4. 不要直接把程式推到 `main`。

已經裝好、填好設定、資料也入庫時，只需要啟動：

```powershell
python frontend/app.py
```

這個指令會做三件事：

1. 在背景啟動後端。
2. 開啟後端文件頁 `http://127.0.0.1:8000/docs`。
3. 啟動網站 `http://localhost:8501`。

關閉網站時，背景後端也會一起關閉。

---

## 4. 程式怎麼運作？

### 資料怎麼進來？

1. 從內政部實價登錄拿交易資料。
2. 從 Data.Taipei 拿人口、學校、公設資料。
3. 從 TDX 拿捷運與公車站點。
4. 用 ETL 清理資料。
5. 把資料寫進本機主資料庫。
6. 需要備援時，手動把 8 張表同步到 GCP Cloud SQL。
7. 後端從主資料庫讀資料。
8. 主資料庫連不上時，後端改讀備援資料庫。
9. 前端透過 API 拿資料並畫出畫面。

```mermaid
flowchart LR
    A["實價登錄與政府開放資料"] --> B["ETL 清理"]
    B --> C[("本機主資料庫")]
    C -- "手動同步" --> D[("GCP 備援資料庫")]
    C --> E["FastAPI 後端"]
    D --> E
    E --> F["Streamlit 網站"]
```

### 用了什麼技術？

| 部分 | 技術 | 做什麼 |
| :--- | :--- | :--- |
| 網站畫面 | Streamlit、Plotly | 做分頁、圖表與地圖 |
| AI 顧問 | google-genai（Gemini API） | 依真實彙總數字回答問題 |
| 後端 | FastAPI、Uvicorn、Pydantic | 提供 API，並檢查輸入與回傳格式 |
| 資料庫 | PostgreSQL、SQLAlchemy、GCP Cloud SQL | 存資料，並在主庫故障時切換備援 |
| 資料清理 | Pandas、Requests、Python `zipfile` | 抓資料、清資料、解壓縮實價登錄檔案 |

Pydantic 是檢查資料格式的工具。
例如行政區只接受大安區、中山區、內湖區。

### 主資料庫壞掉時怎麼辦？

- 後端先連本機主資料庫。
- 主庫連線等待上限是 3 秒。
- 主庫失敗後，後端改連 GCP 備援資料庫。
- 備援庫連線等待上限是 5 秒。
- 備援資料不是自動更新。
- 要手動執行同步程式。
- 所以備援資料的新舊，要看上次同步時間。

### 交易資料怎麼清？

- 拿掉純土地交易。
- 拿掉單獨車位交易。
- 只留主要用途包含「住」的案件。
- 民國日期改成西元日期。
- 平方公尺換成坪：乘以 `0.3025`。
- 用案件編號去掉重複資料。

這樣做是避免土地、車位、商辦把住宅價格拉偏。

### 站點怎麼分行政區？

以前用經緯度矩形框猜行政區。
矩形框會把邊界外的站也框進來。
例如士林、南港方向的站可能被誤分。

現在改用行政區邊界判定：

1. 地址明寫非三區，直接排除。
2. 有經緯度時，看座標落在那一區邊界內。
3. 座標落在三區外，直接排除。
4. 沒有座標時，才用地址裡的區名判斷。

邊界檔是 `backend/etl/data/taipei_districts.geojson`。
GeoJSON 是存地圖邊界的檔案格式。
檔案只保留大安、中山、內湖三區。

邊界原始來源：

- 內政部國土測繪中心「鄉鎮市區界線（TWD97 經緯度）」。
- 政府資料開放平臺 dataset `7441`。
- 經 Taiwan Atlas（`dkaoster/taiwan-atlas`，MIT）轉換。
- 原始檔是 `towns-10t.json`。
- 幾何有量化與簡化。
- 比例尺是 1:10000。
- 座標使用 WGS84。

### 資料庫有那些表？

資料庫共有 8 張核心表。

| 表名 | 內容 |
| :--- | :--- |
| `taipei_house_2023_2026_clean` | 清理後的住宅交易明細 |
| `district_population_2023_2026` | 三區人口統計 |
| `district_schools_summary` | 三區學校數量總表 |
| `taipei_3districts_schools_detail` | 學校明細 |
| `district_facilities_summary` | 三區公設數量總表 |
| `taipei_3districts_facilities_detail` | 公設明細 |
| `district_transport_summary` | 三區捷運與公車站數總表 |
| `taipei_3districts_transport_stations` | 站點明細，包含經緯度 |

### 後端 API

後端網址是 `http://127.0.0.1:8000`。
文件頁是 `http://127.0.0.1:8000/docs`。

後端共有 5 支資料 API。
另外有 1 支健康檢查。
健康檢查就是確認後端有沒有活著。

> 注意：沒有填資料庫連線設定時，後端起不來。
> 連健康檢查也起不來。

| 方法 | 路徑 | 參數 | 回傳什麼 |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | 無 | 後端是否正常 |
| `GET` | `/house/price` | `district` 選填 | 各區交易筆數、平均每坪單價、平均總價 |
| `GET` | `/house/trend` | `district` 選填 | 各區歷月單價與交易量 |
| `GET` | `/house/area` | 無 | 三區人口、學校數、公設總數、捷運站數 |
| `GET` | `/house/stations` | `district` 選填 | 捷運與公車站點經緯度 |
| `GET` | `/house/transactions` | 區、坪數、總價、日期、頁數條件皆選填 | 交易明細與總筆數 |

`district` 只能填：

- `大安區`
- `中山區`
- `內湖區`

不填 `district`，就是三區一起查。

明細查詢參數：

- `district`：行政區。
- `min_ping`：最小坪數。
- `max_ping`：最大坪數。
- `min_total_price`：最小總價，單位是萬元。
- `max_total_price`：最大總價，單位是萬元。
- `date_from`：成交日期起，格式 `YYYY-MM-DD`。
- `date_to`：成交日期迄，格式 `YYYY-MM-DD`。
- `limit`：每頁幾筆，預設 50，最多 200。
- `offset`：從第幾筆後開始拿，預設 0。

### 檔案放在那裡？

```text
1228-V2/
├── 不動產成交案件2023-2026/       # 實價登錄原始 zip，共 15 個
├── backend/                       # 後端與資料清理
│   ├── app/
│   │   ├── main.py                # 後端入口
│   │   ├── controllers/           # 整理 API 回傳格式
│   │   ├── models/                # 資料庫連線與資料格式檢查
│   │   ├── routes/                # API 路徑
│   │   └── services/              # 查資料庫的程式
│   ├── etl/
│   │   ├── data/
│   │   │   └── taipei_districts.geojson  # 三區邊界檔
│   │   ├── scrapers/              # 抓人口、學校、公設、站點
│   │   └── transformers/          # 清理實價登錄
│   ├── jobs/                      # 跑完整 ETL 與備援同步
│   └── .env.example               # 設定範本，只放變數名
├── frontend/                      # 網站畫面
│   ├── app.py                     # 網站入口，也會啟動後端
│   ├── components/
│   │   ├── charts.py              # 儀表板圖表
│   │   ├── map_view.py            # 地圖分頁
│   │   ├── transactions.py        # 明細查詢分頁
│   │   └── chat_ui.py             # AI 顧問分頁
│   └── services/
│       └── api_client.py          # 前端呼叫 API 的程式
├── .gitignore                     # 不上傳 Git 的檔案清單
├── README.md                      # 本文件
└── requirements.txt               # 需要安裝的 Python 套件
```

---

## 5. 驗證結果

驗收日期：**2026-12-22**。
驗收地點：學校電腦。
驗收分支：`dev-kevin`。

已確認：

- 四個分頁都可以開啟。
- 地圖有三區分色。
- 捷運是圓形。
- 公車是方形。
- 地圖上方沒有圖例橫條。
- 站點邊界判定 ETL 已重跑。
- 站點明細已寫回主資料庫。
- 站點總表已寫回主資料庫。

重算後的站點數：

| 行政區 | 捷運站 | 公車站 | 總計 |
| :--- | ---: | ---: | ---: |
| 大安區 | 10 | 145 | 155 |
| 中山區 | 6 | 154 | 160 |
| 內湖區 | 7 | 190 | 197 |

### 圖表數字可信嗎？

- 房價圖可信。
- 歷月趨勢圖可信。
- 原因：行政區直接用實價登錄原始「鄉鎮市區」欄位。
- 人口數字可信。
- 學校數可信。
- 公設總數可信。
- 原因：行政區直接用 Data.Taipei 原始「行政區」欄位。
- 捷運站數已用邊界判定重算。
- 所以捷運站數不再是舊矩形框選的近似值。

房價仍會受兩個因素影響：

1. 實價登錄本身申報是否正確。
2. 清理條件，例如排除土地、車位，只留主要用途含「住」的案件。

---

## 6. 已知限制與安全待辦

### 功能限制

- 明細查詢還不能查路名。
- 原因：還沒確認交易主表裡路名或門牌欄位叫什麼。
- 地圖只標捷運站與公車站。
- 學校、公設、交易資料沒有經緯度。
- 所以目前不做交易熱力圖。
- 備援同步要手動執行。
- 目前沒有自動排程。
- Failover 只處理 `SQLAlchemyError` 這類資料庫錯誤。
- 站點查詢還保留短期防呆過濾。
- 資料已用邊界判定重算。
- 後續確認穩定後，可以移除防呆過濾。

### `.env` 安全待辦

`.env` 是放帳號、密碼、金鑰的設定檔。

目前狀況：

- `dev-kevin` 已把 `backend/.env` 移出版控追蹤。
- `dev-kevin` 有 `backend/.env.example` 範本。
- 範本只放變數名，不放真值。
- `main` 仍含 `.env`。
- `dev-ruby` 仍含 `.env`。
- `dev-kenny` 仍含 `.env`。
- 舊 commit 歷史也仍含 `.env`。
- TDX 金鑰尚未輪換。
- 學校 PostgreSQL 密碼尚未輪換。
- GCP Cloud SQL 密碼尚未輪換。

徹底處理要做三件事：

1. 輪換所有金鑰與密碼。
2. 同步其他分支，移出 `.env`。
3. 清除舊 commit 歷史裡的 `.env`。

在完成前：

- 不要把本機 `.env` commit。
- 不要把本機 `.env` push。

---

## 7. 👶 嬰兒版：git clone 後每一步（PowerShell）

> 先假設 Git 與 Python 3.12 已安裝。
> 以下全部在 PowerShell 執行。
> 一步只做一件事。
> 每步先看「看到這樣才算對」。
> 不對就停，不要往下跑。

### 第 1 步：下載專案並切到 `dev-kevin`

`clone` 是把 GitHub 專案下載到電腦。
`checkout` 是切換分支。

```powershell
git clone https://github.com/stranger-Kevin/1228-V2.git
cd 1228-V2
git checkout dev-kevin
```

✅ 看到這樣才算對：

- 顯示 `Switched to branch 'dev-kevin'`。
- 或顯示 `Already on 'dev-kevin'`。

❌ 不對就停：

- 出現 `not found`。
- 出現權限錯誤。
- 先確認 GitHub 協作者邀請已接受。

### 第 2 步：確認人在專案目錄

```powershell
Get-ChildItem
```

✅ 看到這樣才算對：清單裡有這四項：

- `backend`
- `frontend`
- `README.md`
- `requirements.txt`

❌ 不對就停：

- 沒有這些項目。
- 先 `cd` 進 `1228-V2` 目錄。
- 再重跑這一步。

### 第 3 步：建虛擬環境並啟用

虛擬環境是專案自己的 Python 房間。
套件裝在房間裡，不會跟其他專案打架。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

✅ 看到這樣才算對：

- PowerShell 提示字元最前面出現 `(.venv)`。

❌ 不對就停：

- 出現執行原則錯誤。
- 先執行下面這行。
- 再重跑啟用指令。

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 第 4 步：安裝套件

`requirements.txt` 是套件清單。
`dev-kevin` 清單有 11 項直接套件。
版本都已鎖定。

```powershell
pip install -r requirements.txt
```

✅ 看到這樣才算對：

- 最後顯示 `Successfully installed`。
- 沒有紅色 `ERROR`。

❌ 不對就停：

- 出現 `ERROR` 先截圖。
- 常見原因：Python 不是 3.12。
- 常見原因：學校網路擋住下載。

### 第 5 步：建立 `backend/.env` 並填值

程式固定讀 `backend\.env`。
放在專案根目錄沒有用。

#### 方法 A：照範本建立（推薦）

```powershell
Copy-Item backend\.env.example backend\.env
notepad backend\.env
```

#### 方法 B：從其他分支拉既有 `.env`

只有其他分支仍追蹤 `.env` 時才能用。
拉下來只供本機使用。
**不要 commit。**

```powershell
git checkout origin/main -- backend/.env
git restore --staged backend/.env
git status
```

✅ 方法 B 看到這樣才算對：

- `backend` 資料夾裡有 `.env`。
- `git status` 沒有把 `.env` 列為待提交。

❌ 方法 B 不對就停：

- `git status` 顯示 `.env` 已暫存。
- 先執行 `git restore --staged backend/.env`。
- 絕對不要提交 `.env`。

#### 在記事本填值

主資料庫是學校本機 PostgreSQL。
二選一，不要兩種都填：

- 填 `DB_URL`。
- 或分開填 `DB_HOST`、`DB_NAME`、`DB_USER`、`DB_PASSWORD`。
- `DB_PORT` 不填時，預設是 `5432`。

備援資料庫是 GCP Cloud SQL。
二選一，不要兩種都填：

- 填 `BACKUP_DB_URL`。
- 或分開填 `BACKUP_DB_HOST`、`BACKUP_DB_NAME`、`BACKUP_DB_USER`、`BACKUP_DB_PASSWORD`。

TDX 要填兩項：

- `TDX_CLIENT_ID`
- `TDX_CLIENT_SECRET`

填完後存檔。
存檔後關閉記事本。

✅ 看到這樣才算對：

- `backend` 資料夾裡有 `.env`。
- 主資料庫已填。
- 備援資料庫已填。
- TDX 已填。

❌ 不對就停：

- `.env` 放在專案根目錄。
- 沒填資料庫連線。
- 沒填連線時，後端連健康檢查都起不來。

### 第 6 步：確認資料已入庫

先查交易主表有幾筆。
把帳號與資料庫名換成你的。

```powershell
psql -U 你的帳號 -d 你的資料庫名 -c "SELECT count(*) FROM taipei_house_2023_2026_clean;"
```

✅ 看到這樣才算對：

- 回傳筆數大於 0。

❌ 不對就停：

- 表不存在。
- 筆數是 0。
- 這代表還沒入庫。

第一次入庫才跑完整 ETL：

```powershell
python backend/jobs/etl_scheduler.py
```

完整 ETL 會依序做：

1. 抓人口。
2. 抓學校。
3. 抓公設。
4. 抓捷運與公車站點。
5. 清理實價登錄。
6. 同步備援資料庫。

任一支失敗，整條會中斷。
跑完後，再查一次交易筆數。

如果學校主庫本來就有資料，不要重跑完整 ETL。

如果只有站點歸區要更新，只跑站點 ETL：

```powershell
python backend/etl/scrapers/fetch_tdx_mrt.py
```

✅ 看到這樣才算對：

- 印出三行政區站點統計表。
- 顯示站點明細已寫入主資料庫。
- 顯示站點總表已寫入主資料庫。

### 第 7 步：一鍵啟動

```powershell
python frontend/app.py
```

✅ 看到這樣才算對：

- PowerShell 印出正在啟動 FastAPI 後端。
- PowerShell 印出正在開啟 `http://127.0.0.1:8000/docs`。
- PowerShell 印出正在啟動 Streamlit 儀表板。
- 瀏覽器自動開 `/docs` 分頁。
- 網站開在 `http://localhost:8501`。

❌ 不對就停：

- 瀏覽器開了但沒資料。
- 先看第 9 步。
- 不要重複啟動很多次。

### 第 8 步：檢查 API 與四個分頁

JSON 是後端回傳資料的文字格式。
`503` 是後端暫時拿不到資料。

逐一開這六個網址：

```text
http://127.0.0.1:8000/
http://127.0.0.1:8000/house/price
http://127.0.0.1:8000/house/trend
http://127.0.0.1:8000/house/area
http://127.0.0.1:8000/house/stations
http://127.0.0.1:8000/house/transactions
```

✅ 看到這樣才算對：

- `/` 回傳 `{"status":"ok",...}`。
- 五支資料 API 都回傳 JSON 資料。
- 五支資料 API 都不是 `503`。
- 四個分頁都可以開啟。
- 儀表板有圖。
- 地圖有三區分色站點。
- 明細查詢可以依條件查到結果。

❌ 不對就停：

- API 回傳 `503`。
- 這通常是資料庫連不上。
- 這也可能是資料表不存在。
- 回去檢查第 5 步與第 6 步。

### 第 9 步：常見卡住

#### 8000 被佔用

症狀：

- 網站開了。
- 但畫面沒資料。
- 可能是舊後端還活著。

先查誰佔用 8000：

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen
```

關掉舊後端後，再重跑第 7 步。

#### `.env` 放錯位置

- 放在專案根目錄沒有用。
- 必須放在 `backend\.env`。

#### 沒填資料庫連線

- 後端會直接啟動失敗。
- 連 `GET /` 都起不來。
- 先補第 5 步。

#### GCP 白名單沒放行

- 主庫連不上時，後端會改連 GCP 備援。
- GCP 沒放行目前網路 IP 時，備援也連不上。
- API 會回傳 `503`。
- 先到 GCP 主控台加入目前 IP。

#### 停掉服務

- 在跑著的 PowerShell 按 `Ctrl+C`。
- 網站關閉時，背景後端會一起關閉。
