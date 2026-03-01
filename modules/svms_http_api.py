# modules/svms_http_api.py
# -------------------------------
# SVMS 本地 HTTP 管理 API 整合
# （Hikvision ISAPI 相容，port 80）
# -------------------------------
#
# 連線方式：
#   - Base URL: http://{SVMS_HTTP_HOST}:{SVMS_HTTP_PORT}
#   - Auth: HTTP Basic Auth (admin / 密碼)
#   - P2P 模式下 RTSP URL: rtsp://admin:{pass}@localhost:{SVMS_RTSP_PORT}/ch{ch}/stream{0|1}
#
# 主要 ISAPI 端點：
#   GET /ISAPI/System/deviceInfo         — 裝置資訊
#   GET /ISAPI/Streaming/channels        — 頻道列表
#   GET /ISAPI/Streaming/channels/{id}/preview — 串流資訊
# -------------------------------

import logging
import socket
import urllib.request
import urllib.error
import base64
import xml.etree.ElementTree as ET
from config import (
    SVMS_HTTP_HOST,
    SVMS_HTTP_PORT,
    SVMS_HTTP_USER,
    SVMS_HTTP_PASS,
    SVMS_RTSP_PORT,
)

logger = logging.getLogger(__name__)

_BASE_URL = f"http://{SVMS_HTTP_HOST}:{SVMS_HTTP_PORT}"
_TIMEOUT = 5  # seconds


# ─────────────────────────────────────────
# 工具函式
# ─────────────────────────────────────────

def _basic_auth_header() -> str:
    """回傳 HTTP Basic Auth 標頭值。"""
    token = base64.b64encode(f"{SVMS_HTTP_USER}:{SVMS_HTTP_PASS}".encode()).decode()
    return f"Basic {token}"


def _get(path: str) -> bytes | None:
    """對 SVMS HTTP API 發出 GET 請求，回傳 bytes 或 None（失敗時）。"""
    url = _BASE_URL + path
    req = urllib.request.Request(url)
    req.add_header("Authorization", _basic_auth_header())
    req.add_header("Accept", "application/xml, text/xml, */*")
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        logger.warning(f"SVMS HTTP API {path} → HTTP {e.code}: {e.reason}")
    except urllib.error.URLError as e:
        logger.debug(f"SVMS HTTP API {path} → URL error: {e.reason}")
    except Exception as e:
        logger.debug(f"SVMS HTTP API {path} → {e}")
    return None


def _parse_xml(data: bytes) -> ET.Element | None:
    """解析 XML，回傳根元素或 None。"""
    try:
        # 移除 XML namespace 前綴以簡化解析
        xml_str = data.decode("utf-8", errors="replace")
        # 去除 xmlns 讓 ElementTree 不受 namespace 影響
        xml_str = xml_str.replace(' xmlns="', ' xmlnsX="')
        return ET.fromstring(xml_str)
    except ET.ParseError as e:
        logger.warning(f"XML parse error: {e}")
    return None


# ─────────────────────────────────────────
# 公開 API
# ─────────────────────────────────────────

def test_connection() -> bool:
    """測試 SVMS HTTP API 是否可達。

    先嘗試 TCP socket 連線，再嘗試 ISAPI 裝置資訊端點。
    回傳 True 表示連線成功（HTTP 200 或 401 都算可達）。
    """
    try:
        sock = socket.create_connection((SVMS_HTTP_HOST, SVMS_HTTP_PORT), timeout=_TIMEOUT)
        sock.close()
    except (OSError, socket.timeout):
        logger.debug(f"SVMS TCP {SVMS_HTTP_HOST}:{SVMS_HTTP_PORT} unreachable")
        return False

    # TCP 可達，嘗試 HTTP 請求
    url = _BASE_URL + "/ISAPI/System/deviceInfo"
    req = urllib.request.Request(url)
    req.add_header("Authorization", _basic_auth_header())
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            return resp.status in (200, 401)
    except urllib.error.HTTPError as e:
        # 401 Unauthorized 表示服務可達，只是密碼錯誤
        return e.code in (200, 401)
    except Exception:
        pass
    # TCP 通但 HTTP 失敗，仍視為部分可達
    return True


def get_device_info() -> dict:
    """取得 SVMS 裝置資訊（ISAPI /System/deviceInfo）。

    回傳範例：
    {
        "device_name": "CDOUBLES SVMS",
        "device_id": "H7GTA3CL8PVV7D6S111A",
        "model": "...",
        "firmware_version": "...",
        "serial_number": "...",
    }
    失敗時回傳空 dict。
    """
    data = _get("/ISAPI/System/deviceInfo")
    if not data:
        return {}

    root = _parse_xml(data)
    if root is None:
        return {}

    def _text(tag: str) -> str:
        el = root.find(tag)
        return el.text.strip() if el is not None and el.text else ""

    return {
        "device_name":      _text("deviceName"),
        "device_id":        _text("deviceID"),
        "model":            _text("model"),
        "firmware_version": _text("firmwareVersion"),
        "serial_number":    _text("serialNumber"),
        "mac_address":      _text("macAddress"),
    }


def get_channels() -> list[dict]:
    """取得 SVMS 串流頻道列表（ISAPI /Streaming/channels）。

    回傳範例：
    [
        {"id": 101, "name": "Camera 01", "enabled": True, "rtsp_url": "rtsp://..."},
        ...
    ]
    失敗時回傳空列表。
    """
    data = _get("/ISAPI/Streaming/channels")
    if not data:
        return []

    root = _parse_xml(data)
    if root is None:
        return []

    channels = []
    for ch_el in root.findall("StreamingChannel"):
        def _t(tag: str) -> str:
            el = ch_el.find(tag)
            return el.text.strip() if el is not None and el.text else ""

        ch_id_str = _t("id")
        try:
            ch_id = int(ch_id_str)
        except ValueError:
            ch_id = 0

        enabled_str = _t("enabled")
        enabled = enabled_str.lower() not in ("false", "0", "no")

        channels.append({
            "id":       ch_id,
            "name":     _t("channelName") or f"Channel {ch_id}",
            "enabled":  enabled,
            "rtsp_url": get_stream_url(ch_id),
        })

    return channels


def get_stream_url(channel_id: int, stream_type: int = 1) -> str:
    """回傳指定頻道的 RTSP 串流 URL。

    P2P 模式（CAMERA_IP 為空）下使用本地 daemon 代理：
        rtsp://admin:{pass}@localhost:{SVMS_RTSP_PORT}/ch{channel_id}/stream{stream_type}

    stream_type: 0 = 主碼流, 1 = 子碼流（較低頻寬，預設）
    """
    return (
        f"rtsp://{SVMS_HTTP_USER}:{SVMS_HTTP_PASS}"
        f"@{SVMS_HTTP_HOST}:{SVMS_RTSP_PORT}"
        f"/ch{channel_id}/stream{stream_type}"
    )


def get_channel_preview_info(channel_id: int) -> dict:
    """取得指定頻道的串流設定（ISAPI /Streaming/channels/{id}/preview）。

    回傳解析後的 dict，失敗時回傳空 dict。
    """
    data = _get(f"/ISAPI/Streaming/channels/{channel_id}/preview")
    if not data:
        return {}

    root = _parse_xml(data)
    if root is None:
        return {}

    def _t(tag: str) -> str:
        el = root.find(tag)
        return el.text.strip() if el is not None and el.text else ""

    return {
        "video_codec":  _t("videoCodecType"),
        "resolution":   _t("videoResolutionWidth") + "x" + _t("videoResolutionHeight"),
        "frame_rate":   _t("maxFrameRate"),
        "bitrate_max":  _t("vbrUpperCap"),
    }
