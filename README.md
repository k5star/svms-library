# SVMS Media Library

CDOUBLES AI SVMS 監控系統的 Web 影像專案庫。整合 SVMS 的攝影機截圖與錄影檔案，提供 Gallery 瀏覽、截圖即時監視、告警推播、AI 車牌/人臉搜尋、以及停車場付款系統整合。

---

## 功能特色

| 功能 | 說明 |
|------|------|
| **Gallery** | 瀏覽所有 SVMS 截圖與錄影，支援無限捲動、多條件篩選、Lightbox 大圖 |
| **截圖即時監視器** | 以 SVMS 自動寫入的截圖為基礎，偵測新截圖 → WebSocket 即時推播至瀏覽器，自動刷新頻道畫面（每 5 秒備援輪詢） |
| **Live HLS 串流** | RTSP → HLS 即時影像串流（需 FFmpeg + 攝影機同網段連線） |
| **Events** | 即時告警時間線，透過 MQTT + WebSocket 推送到瀏覽器 |
| **Search** | 車牌號碼搜尋、人臉偵測事件瀏覽 |
| **Parkyard** | 整合停車場付款系統，車牌 ↔ 截圖交叉查詢 |
| **Dashboard** | 媒體數量統計、各頻道分佈、最近媒體與告警 |
| **File Watcher** | 自動偵測 SVMS 新增的截圖/錄影並即時索引 + WebSocket 推播 |
| **影片轉換** | 將 SVMS 專有 `.rf` 格式轉換為標準 MP4 播放 |

---

## 系統需求

- **CDOUBLES AI SVMS V2.15.0** — 已安裝並運行
- **Python 3.10+**（請使用 **venv 環境**，勿使用系統 Python）
- **FFmpeg** — 影片轉換與 HLS 串流所需
  ```
  winget install ffmpeg
  ```
- **SVMS 路徑**:
  - 媒體根目錄: `C:\Users\jackl\CDOUBLES SVMS\device\`
  - 資料庫目錄: `C:\Users\jackl\AppData\Roaming\CDOUBLES\CDOUBLES SVMS\`

---

## 安裝

```bash
cd "C:\Users\jackl\VS code\svms-library"

# 建立虛擬環境
python -m venv venv
venv\Scripts\activate

# 安裝套件
pip install -r requirements.txt
```

> ⚠️ **重要**：務必使用 venv 內的 Python 啟動，避免與其他 Python 環境衝突（如系統 Python 佔用 port 8080）。

---

## 組態設定

在專案根目錄建立 `.env` 檔案：

```env
# Flask
FLASK_SECRET_KEY=your-secret-key-here
FLASK_DEBUG=true
FLASK_PORT=8080

# SVMS 路徑
SVMS_MEDIA_ROOT=C:\Users\jackl\CDOUBLES SVMS\device
SVMS_DB_DIR=C:\Users\jackl\AppData\Roaming\CDOUBLES\CDOUBLES SVMS

# MQTT（與 parkyard 共用 broker，啟動失敗時自動背景重試）
MQTT_BROKER=broker.hivemq.com
MQTT_PORT=1883

# 攝影機設定
CAMERA_IP=                            # 單一 IP 直連（選填）
CAMERA_DEVICE_ID=H7GTA3CL8PVV7D6S111A

# 多頻道 IP 設定（格式：ch:ip, 逗號分隔）
CAMERA_IPS=1:192.168.10.201,2:192.168.10.202,3:192.168.10.203,4:192.168.10.204,5:192.168.10.207,6:192.168.10.208

# SVMS HTTP 管理 API 認證
SVMS_HTTP_HOST=localhost
SVMS_HTTP_PORT=80
SVMS_HTTP_USER=admin
SVMS_HTTP_PASS=                       # 填入 VMS 登入密碼
SVMS_RTSP_PORT=554

# 本地資料庫
DB_PATH=data/library.db

# Parkyard 整合（選填）
PARKYARD_DB_PATH=C:\Users\jackl\VS code\parkyard\data\transactions.db

# FFmpeg 路徑（若已加入 PATH 則不需要）
FFMPEG_PATH=ffmpeg
```

### 攝影機連線模式

| 模式 | 設定方式 | RTSP URL 格式 |
|------|----------|--------------|
| **多頻道直連** | `CAMERA_IPS=1:192.168.10.201,...` | `rtsp://admin:{pass}@{ip}:554/Streaming/Channels/102` |
| **單 IP 直連** | `CAMERA_IP=192.168.1.xxx` | `rtsp://{CAMERA_IP}/ch{ch}/stream{0\|1}` |
| **P2P 模式** | `CAMERA_IP=`（留空）| `rtsp://admin:{pass}@localhost:{SVMS_RTSP_PORT}/ch{ch}/stream{0\|1}` |

> **⚠️ P2P 架構說明**：CDOUBLES SVMS 使用雲端 P2P Relay 連線攝影機（RSP2PServer.exe）。本機並不開放標準 RTSP 埠，因此若電腦與攝影機不在同一網段，HLS 直播串流功能將無法使用。此時請改用**截圖即時監視器**（`/stream`），效果等同近即時影像瀏覽。

---

## 截圖即時監視器（主要即時檢視方式）

`/stream` 頁面提供以截圖為基礎的即時監視體驗，**不需要攝影機直連 IP 或 RTSP 授權**：

```
SVMS 告警/手動截圖 → 寫入磁碟 (PNG)
→ watchdog 偵測新檔案
→ 索引至 library.db
→ SocketIO 推播 new_media 事件
→ 瀏覽器即時更新頻道畫面 + 綠色閃爍提示
```

| 端點 | 說明 |
|------|------|
| `GET /stream` | 所有頻道截圖監視器頁面 |
| `GET /stream/<ch>/latest` | 取得該頻道最新截圖 PNG（no-cache） |
| `GET /stream/<ch>/latest/info` | 取得截圖詳細資訊 JSON |

---

## 啟動

**方法一：雙擊 `start.bat`**（自動建立 venv、安裝套件、啟動）

**方法二：手動啟動**

```bash
# 確保使用 venv Python（不是系統 Python）
venv\Scripts\activate
python app.py
```

啟動後開啟瀏覽器：**http://localhost:8080**

### 啟動日誌說明

```
Database initialized
Scanning SVMS directories...        ← 自動掃描並索引媒體檔案
Scan complete: N new, M skipped...
Generating thumbnails...            ← 為圖片產生縮圖
Watching: ...\Manual Capture       ← 啟動即時檔案監控（6 個目錄）
Watching: ...\Alarm Capture
...
File watcher started, monitoring 6 directories
Failed to start MQTT subscriber: [Errno 11001] getaddrinfo failed  ← 無網路時正常，背景自動重試
Starting SVMS Media Library on port 8080
```

> MQTT 連線失敗時，系統會在背景每隔 10/20/30/40/50 秒自動重試，不影響其他功能。

---

## 系統狀態確認

```bash
curl http://localhost:8080/api/system/status
```

回傳範例：
```json
{
  "svms_http": false,
  "mqtt": false,
  "file_watcher": true,
  "media_count": 12,
  "active_streams": []
}
```

| 欄位 | 說明 |
|------|------|
| `svms_http` | SVMS HTTP API (port 80) 是否可達（P2P 架構下通常為 false） |
| `mqtt` | MQTT broker 連線狀態 |
| `file_watcher` | watchdog 是否正常運行 |
| `media_count` | 已索引媒體總數 |
| `active_streams` | 目前運行中的 HLS 串流 |

---

## 頁面說明

### `/` Dashboard
系統總覽：媒體數量統計卡片、最近 12 筆媒體縮圖、最近告警清單。

### `/gallery` 影像庫
- **左側篩選欄**: 媒體類型、擷取類型、頻道、方向 (IN/OUT)、日期範圍、標籤、星號
- **右側網格**: 自動無限捲動，點擊縮圖在 Lightbox 中檢視原始影像或播放影片
- **導覽列 Scan 按鈕**: 手動觸發重新掃描 SVMS 目錄

### `/gallery/<id>` 媒體詳情
檢視完整影像或播放轉換後的 MP4 影片。可新增星號、備註、標籤。

### `/stream` 截圖即時監視器
每個頻道以最新截圖呈現，透過 WebSocket 即時更新。也支援每 3/5/10 秒自動刷新。點擊頻道圖片可全螢幕放大。若攝影機與電腦在同網段，可點擊 **Start** 啟動 HLS 串流。

### `/events` 告警時間線
顯示所有透過 MQTT 接收的告警事件，可依頻道、類型、日期篩選。

### `/search` AI 搜尋
- **車牌搜尋**: 輸入車牌號碼，搜尋相關告警事件與標注備註的媒體
- **人臉偵測**: 依頻道與日期範圍查詢人臉偵測事件

### `/parkyard` 停車場整合
唯讀橋接 parkyard 停車付款系統：統計卡片、車牌查詢、最近停車紀錄。

---

## API 速查

```
# 媒體
GET  /api/media                          列表（支援 type, capture_type, channel, direction, date_from, date_to, starred, tag, page, per_page, sort, order）
GET  /api/media/<id>                     詳情
PATCH /api/media/<id>                    更新（is_starred, notes, tags）
GET  /api/media/<id>/thumbnail           縮圖 (PNG)
GET  /api/media/<id>/file                原始檔案
GET  /api/media/<id>/stream              MP4 串流（.rf 自動轉換）

# 標籤
GET  /api/tags                           標籤列表
POST /api/tags                           建立標籤 { name, color }
DELETE /api/tags/<id>                    刪除標籤

# 系統
GET  /api/channels                       頻道列表（含 AI 設定）
GET  /api/stats                          統計數據
GET  /api/system/status                  系統連線狀態（svms_http, mqtt, file_watcher, media_count）
POST /api/system/scan                    觸發目錄重新掃描

# 告警
GET  /api/alarms                         告警事件列表
POST /api/alarms/<id>/acknowledge        確認告警

# 搜尋
GET  /api/search/plate?plate=ABC-1234    車牌搜尋
GET  /api/search/face?channel=1          人臉事件搜尋

# Parkyard
GET  /api/parkyard/records               停車紀錄
GET  /api/parkyard/stats                 統計數據
GET  /api/parkyard/plate/<plate_no>      車牌歷史

# 截圖即時監視
GET  /stream                             即時監視器頁面
GET  /stream/<ch>/latest                 最新截圖 PNG（no-cache）
GET  /stream/<ch>/latest/info            最新截圖 JSON 資訊

# HLS 串流（需攝影機直連）
POST /stream/<channel_id>/start          啟動 HLS 串流
POST /stream/<channel_id>/stop           停止 HLS 串流
GET  /stream/<channel_id>/hls/<filename> HLS 片段
```

---

## 目錄結構

```
svms-library/
├── app.py                    # Flask + SocketIO 入口
├── config.py                 # 全域設定（讀取 .env，使用絕對路徑 load_dotenv）
├── requirements.txt
├── start.bat                 # Windows 一鍵啟動
├── .env                      # 環境變數（不進版控）
│
├── models/
│   ├── __init__.py           # SQLAlchemy db 實例
│   └── media.py              # MediaFile, Tag, AlarmEvent 模型
│
├── modules/
│   ├── media_parser.py       # SVMS 檔名解析
│   ├── file_scanner.py       # 初始目錄掃描
│   ├── file_watcher.py       # watchdog 即時監控 + SocketIO 推播
│   ├── thumbnail_generator.py # Pillow 縮圖
│   ├── rf_converter.py       # .rf (ALRS) → MP4
│   ├── svms_db_reader.py     # 唯讀存取 SVMS SQLite
│   ├── svms_http_api.py      # Hikvision ISAPI HTTP 封裝
│   ├── mqtt_subscriber.py    # MQTT 訂閱 + SocketIO 推播（背景重試）
│   └── rtsp_proxy.py         # FFmpeg RTSP→HLS 代理（支援多頻道 IP）
│
├── routes/
│   ├── gallery.py            # /gallery
│   ├── media_api.py          # /api/media + /api/system/status
│   ├── dashboard.py          # /
│   ├── events.py             # /events
│   ├── stream.py             # /stream（截圖監視器 + HLS）
│   ├── search.py             # /search
│   └── parkyard.py           # /parkyard
│
├── templates/                # Jinja2 + HTMX + Alpine.js
│   └── stream/
│       └── live.html         # 截圖即時監視器（WebSocket + auto-refresh）
├── static/
│   ├── css/app.css
│   ├── js/gallery.js
│   ├── js/stream.js
│   ├── js/notifications.js
│   ├── img/no-signal.png     # 無截圖時的佔位圖
│   ├── thumbnails/           # 產生的縮圖（gitignore）
│   └── converted/            # 轉換的 MP4（gitignore）
│
├── data/library.db           # 應用 SQLite 資料庫（gitignore）
├── logs/library.log          # 應用日誌（gitignore）
└── tests/
    └── test_media_parser.py  # 14 個單元測試
```

---

## SVMS 媒體格式

### 檔案命名規則

```
{group}_{channel}_{deviceID}_{direction}_{hash}_{YYYYMMDDHHmmss}.{ext}

範例:
  0_2_H7GTA3CL8PVV7D6S111A_IN_15f23df379f0480fa27a96af3dc3fc1a_20260207110644.png
  0_1_H7GTA3CL8PVV7D6S111A_203_187eb008b6e34a8c8ac338cf3fa0fcae_20260222095826.rf
```

### .rf 影片格式（ALRS 容器）

```
ALRSFile header (56 bytes)
→ RSFm frame header (40 bytes)
  → H.264 NAL units (SPS + PPS + IDR)
→ RSFm frame header (40 bytes)
  → H.264 NAL units ...
```

轉換流程：擷取 H.264 NAL stream → FFmpeg `-c:v copy` 包裝為 MP4（不重新編碼）

---

## 常見問題

### Q: 啟動後看不到任何媒體
點擊導覽列的 **Scan** 按鈕，或確認 `.env` 中的 `SVMS_MEDIA_ROOT` 路徑正確。

### Q: 影片點擊後無法播放
確認已安裝 FFmpeg 並加入系統 PATH（或在 `.env` 中設定 `FFMPEG_PATH`）。

### Q: `/stream` 頁面顯示無截圖
確認 SVMS 已正常運行並曾產生截圖（告警截圖或手動截圖）。截圖位於 `C:\Users\jackl\CDOUBLES SVMS\device\picture\` 各子目錄。

### Q: 即時監視器畫面不更新
1. 確認 app.py 是用 **venv Python** 啟動（非系統 Python）。
2. 查看 `venv\Scripts\python.exe` 是否為執行中的 process。
3. 若 port 8080 被系統 Python 佔用，先執行 `taskkill /F /IM python.exe /T` 再重啟。

### Q: HLS 直播串流無法啟動（P2P 架構）
CDOUBLES SVMS 使用 P2P 雲端 Relay（RSP2PServer.exe）連接攝影機，本機不開放標準 RTSP。**解法**：
- 若電腦有有線網路可連到攝影機（192.168.10.x 網段），設定 `CAMERA_IPS` 後即可使用直連 RTSP。
- 若無法連線攝影機，使用 `/stream` 截圖即時監視器（不需直連）。

### Q: MQTT 告警未顯示（getaddrinfo failed）
DNS 解析失敗或網路不通時的正常錯誤。系統已實作背景自動重試（最多 5 次）。等待網路恢復後自動重連。手動確認：`curl http://localhost:8080/api/system/status`，看 `"mqtt": true`。

### Q: Parkyard 頁面顯示 503
Parkyard 資料庫不存在或路徑設定有誤。確認 `PARKYARD_DB_PATH` 指向正確的 `transactions.db`。

---

## 技術棧

| 層次 | 技術 |
|------|------|
| Backend | Flask 3.x, Flask-SocketIO, Flask-SQLAlchemy |
| Database | SQLite（應用）+ SQLite read-only（SVMS） |
| Frontend | HTMX 2.x, Alpine.js 3.x, Tailwind CSS |
| Video | FFmpeg（轉換 + HLS），HLS.js（播放） |
| Realtime | paho-mqtt, SocketIO WebSocket, Socket.IO CDN |
| File Watch | watchdog（6 個目錄） |
| Image | Pillow |
| Test | pytest（14 tests） |

---

## 版本紀錄

| 日期 | 版本 | 內容 |
|------|------|------|
| 2026-03-01 | v1.0.0 | 初始版本，完成 Phase 1-3 全功能 |
| 2026-03-01 | v1.1.0 | 截圖即時監視器（WebSocket 推播）；多頻道 CAMERA_IPS；P2P 架構說明；MQTT 背景重試；/api/system/status；svms_http_api 模組 |
