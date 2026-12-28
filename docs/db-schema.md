# DB Schema 設計圖

第8組_臺北市住宅交易行情與區域分析系統。資料庫共八張核心表，彼此獨立、無外鍵綁定，以共同的行政區欄位對齊；跨表統計在查詢層以行政區 JOIN（`/house/area`）。座標只存在於站點表，學校、公設、交易資料無經緯度。

```mermaid
erDiagram
    taipei_house_2023_2026_clean {
        text 編號 "案件編號，去重依據"
        text 鄉鎮市區 "大安區/中山區/內湖區"
        text 交易標的
        text 主要用途 "只留含住"
        text 交易年月日 "民國年原始值"
        date 交易日期 "清洗衍生"
        int 交易年份 "清洗衍生"
        text 交易年月 "清洗衍生，趨勢分組"
        float 建物移轉總面積平方公尺
        float 建物移轉總面積坪 "清洗衍生，乘0.3025"
        float 總價元
        float 總價萬元 "清洗衍生"
        float 單價元平方公尺
        float 單價萬元每坪 "清洗衍生"
        text 資料季別 "實價登錄季別"
    }
    district_population_2023_2026 {
        text 行政區
        int 西元年
        int 民國年
        int 月份
        int 戶數
        int 總人口數
        int 男性人口數
        int 女性人口數
    }
    district_schools_summary {
        text 行政區
        int 各學層別數量 "學層別動態欄位"
        int 學校總數
    }
    taipei_3districts_schools_detail {
        text 行政區
        text 學層別
        text 隸屬別
        text 學校名稱
        text 學校代碼
        int 民國年
    }
    district_facilities_summary {
        text 行政區
        int 各分類地號筆數 "公共設施分類動態欄位"
        int 公設總數 "地號筆數，非設施座數"
        float 公設總面積_平方公尺
    }
    taipei_3districts_facilities_detail {
        text 行政區
        text 公共設施分類
        text 公共設施名稱
        text 段名
        text 地號
        float 土地面積_平方公尺
    }
    district_transport_summary {
        text District
        int Bus
        int Metro
        int Total
    }
    taipei_3districts_transport_stations {
        text Transport_Type "Metro/Bus"
        text Station_Id
        text Station_Name
        text District
        text Address
        float Lat
        float Lon
    }
```

## 表格說明

| 表名 | 內容 | 來源 |
|---|---|---|
| `taipei_house_2023_2026_clean` | 清理後住宅交易明細（另保留實價登錄原始欄位） | 內政部實價登錄，`clean_pipeline.py` |
| `district_population_2023_2026` | 三區人口統計（每年取最後一月） | Data.Taipei，`fetch_gov_data.py` |
| `district_schools_summary` | 三區學校數量總表 | Data.Taipei，`fetch_schools.py` |
| `taipei_3districts_schools_detail` | 學校明細 | Data.Taipei，`fetch_schools.py` |
| `district_facilities_summary` | 三區公設地號筆數與總面積 | Data.Taipei，`fetch_facilities.py` |
| `taipei_3districts_facilities_detail` | 公設地籍明細，一列一筆地號 | Data.Taipei，`fetch_facilities.py` |
| `district_transport_summary` | 三區捷運與公車站數總表 | TDX，`fetch_tdx_mrt.py` |
| `taipei_3districts_transport_stations` | 站點明細，含經緯度 | TDX，`fetch_tdx_mrt.py` |

## 設計原則

1. 資料表彼此獨立：一種實體一張表，更新單一資料不影響其他表。
2. 無外鍵：跨表統計以行政區欄位對齊，查詢層 JOIN。
3. 明細表與彙總表分開：學校、公設、站點各有明細與總表，圖表讀總表、查詢讀明細。
4. 原始欄位與衍生欄位並存：衍生欄位（交易日期、坪數、總價萬元、單價萬元每坪）清洗時算好入庫。
5. 座標只在站點表：無座標資料不推估、不上地圖。
