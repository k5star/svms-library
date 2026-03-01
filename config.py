# config.py
# -------------------------------
# SVMS Media Library - 全域設定檔
# -------------------------------

from dotenv import load_dotenv
from pathlib import Path
import os

# 使用 config.py 所在目錄的絕對路徑載入 .env
# 確保無論從哪個工作目錄啟動 app 都能正確載入
_ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=True)

# -------------------------------
# 專案基底路徑
# -------------------------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# -------------------------------
# 建立必要資料夾
# -------------------------------
DATA_DIR = os.path.join(BASE_DIR, "data")
LOG_DIR = os.path.join(BASE_DIR, "logs")
THUMBNAIL_DIR = os.path.join(BASE_DIR, "static", "thumbnails")
CONVERTED_DIR = os.path.join(BASE_DIR, "static", "converted")

for d in [DATA_DIR, LOG_DIR, THUMBNAIL_DIR, CONVERTED_DIR]:
    os.makedirs(d, exist_ok=True)

# -------------------------------
# Flask 設定
# -------------------------------
SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-secret-key-change-in-production")
FLASK_PORT = int(os.getenv("FLASK_PORT", "8080"))
FLASK_DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"

# -------------------------------
# 自有資料庫設定
# -------------------------------
_db_path_raw = os.getenv("DB_PATH", os.path.join(DATA_DIR, "library.db"))
DB_PATH = os.path.join(BASE_DIR, _db_path_raw) if not os.path.isabs(_db_path_raw) else _db_path_raw
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
SQLALCHEMY_DATABASE_URI = f"sqlite:///{DB_PATH}"
SQLALCHEMY_TRACK_MODIFICATIONS = False

# -------------------------------
# SVMS 路徑設定
# -------------------------------
SVMS_MEDIA_ROOT = os.getenv("SVMS_MEDIA_ROOT", r"C:\Users\jackl\CDOUBLES SVMS\device")
SVMS_DB_DIR = os.getenv("SVMS_DB_DIR", r"C:\Users\jackl\AppData\Roaming\CDOUBLES\CDOUBLES SVMS")

SVMS_LOCAL_DB = os.path.join(SVMS_DB_DIR, "Local.db")
SVMS_ALARM_DB = os.path.join(SVMS_DB_DIR, "Alarm.db")

# 監控的媒體目錄
SVMS_PICTURE_DIRS = [
    os.path.join(SVMS_MEDIA_ROOT, "picture", "Manual Capture"),
    os.path.join(SVMS_MEDIA_ROOT, "picture", "Alarm Capture"),
    os.path.join(SVMS_MEDIA_ROOT, "picture", "Download Capture"),
]
SVMS_VIDEO_DIRS = [
    os.path.join(SVMS_MEDIA_ROOT, "video", "Manual Record"),
    os.path.join(SVMS_MEDIA_ROOT, "video", "Alarm Record"),
    os.path.join(SVMS_MEDIA_ROOT, "video", "Download Record"),
]
SVMS_ALL_DIRS = SVMS_PICTURE_DIRS + SVMS_VIDEO_DIRS

# -------------------------------
# MQTT 設定
# -------------------------------
MQTT_BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))

# -------------------------------
# 攝影機設定
# -------------------------------
CAMERA_IP = os.getenv("CAMERA_IP", "")
CAMERA_DEVICE_ID = os.getenv("CAMERA_DEVICE_ID", "H7GTA3CL8PVV7D6S111A")

# 逐頻道 IP 對應表（從 .env CAMERA_IPS 解析）
# 格式: "1:192.168.10.201,2:192.168.10.202,..."
# 解析後: {1: "192.168.10.201", 2: "192.168.10.202", ...}
CAMERA_IP_MAP: dict[int, str] = {}
_camera_ips_raw = os.getenv("CAMERA_IPS", "")
for _entry in _camera_ips_raw.split(","):
    _entry = _entry.strip()
    if ":" in _entry:
        _ch, _ip = _entry.split(":", 1)
        try:
            CAMERA_IP_MAP[int(_ch.strip())] = _ip.strip()
        except ValueError:
            pass

# -------------------------------
# SVMS HTTP 管理 API 設定
# （本地伺服器 port 80，Hikvision ISAPI 相容）
# -------------------------------
SVMS_HTTP_HOST = os.getenv("SVMS_HTTP_HOST", "localhost")
SVMS_HTTP_PORT = int(os.getenv("SVMS_HTTP_PORT", "80"))
SVMS_HTTP_USER = os.getenv("SVMS_HTTP_USER", "admin")
SVMS_HTTP_PASS = os.getenv("SVMS_HTTP_PASS", "")
SVMS_RTSP_PORT = int(os.getenv("SVMS_RTSP_PORT", "554"))

# -------------------------------
# 縮圖設定
# -------------------------------
THUMBNAIL_WIDTH = 320
THUMBNAIL_HEIGHT = 180

# -------------------------------
# FFmpeg
# -------------------------------
FFMPEG_PATH = os.getenv("FFMPEG_PATH", "ffmpeg")

# -------------------------------
# Parkyard 整合
# -------------------------------
PARKYARD_DB_PATH = os.getenv("PARKYARD_DB_PATH", r"C:\Users\jackl\VS code\parkyard\data\transactions.db")

# -------------------------------
# Logging 設定
# -------------------------------
LOG_FILE = os.getenv("LOG_PATH", os.path.join(LOG_DIR, "library.log"))
