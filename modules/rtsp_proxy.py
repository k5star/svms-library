# modules/rtsp_proxy.py
# -------------------------------
# RTSP 即時影像 → HLS 串流代理
# -------------------------------

import os
import subprocess
import logging
from urllib.parse import quote as url_quote
from config import (
    FFMPEG_PATH,
    CAMERA_IP,
    CAMERA_IP_MAP,
    CAMERA_DEVICE_ID,
    SVMS_HTTP_USER,
    SVMS_HTTP_PASS,
    SVMS_HTTP_HOST,
    SVMS_RTSP_PORT,
)

logger = logging.getLogger(__name__)

# 儲存各頻道的 FFmpeg process
_stream_processes: dict[int, subprocess.Popen] = {}

# Hikvision 攝影機 RTSP port（標準 554）
_HIKVISION_RTSP_PORT = 554


def _encode_pass(password: str) -> str:
    """URL-encode 密碼中的特殊字元（如 @ → %40）。"""
    return url_quote(password.strip(), safe="")


def get_rtsp_url(channel_id: int, stream_type: int = 1) -> str:
    """取得攝影機 RTSP URL。

    stream_type: 0=主碼流(101), 1=子碼流(102)（預設子碼流，頻寬較低）

    連線模式優先順序：
      1. 逐頻道模式（CAMERA_IPS 有設定該頻道）：
         直接連接攝影機 IP，使用 Hikvision ISAPI RTSP 格式
         → rtsp://admin:{pass}@{ip}:554/Streaming/Channels/10{1|2}
      2. 單 IP 直連模式（CAMERA_IP 有值）：
         → rtsp://{CAMERA_IP}/ch{channel_id}/stream{stream_type}
      3. P2P 模式（CAMERA_IP 為空、CAMERA_IPS 也沒有該頻道）：
         → rtsp://admin:{pass}@localhost:{SVMS_RTSP_PORT}/ch{channel_id}/stream{stream_type}
    """
    pass_encoded = _encode_pass(SVMS_HTTP_PASS)

    # --- 模式 1: 逐頻道直連（CAMERA_IPS）---
    channel_ip = CAMERA_IP_MAP.get(channel_id)
    if channel_ip:
        # Hikvision ISAPI RTSP URL:
        # stream_id = 101 (主碼流) 或 102 (子碼流)
        # 因為是單頻道獨立攝影機，固定用 channel 1 (10x)
        stream_id = 101 if stream_type == 0 else 102
        return (
            f"rtsp://{SVMS_HTTP_USER}:{pass_encoded}"
            f"@{channel_ip}:{_HIKVISION_RTSP_PORT}"
            f"/Streaming/Channels/{stream_id}"
        )

    # --- 模式 2: 單 IP 直連（舊版 CAMERA_IP）---
    if CAMERA_IP:
        return f"rtsp://{CAMERA_IP}/ch{channel_id}/stream{stream_type}"

    # --- 模式 3: P2P（透過本地 RSP2PDaemon 代理）---
    if not SVMS_HTTP_PASS.strip():
        logger.warning(
            "SVMS_HTTP_PASS 未設定，RTSP 串流需要密碼驗證。"
            "請在 .env 中填入 SVMS_HTTP_PASS。"
        )
    return (
        f"rtsp://{SVMS_HTTP_USER}:{pass_encoded}"
        f"@{SVMS_HTTP_HOST}:{SVMS_RTSP_PORT}"
        f"/ch{channel_id}/stream{stream_type}"
    )


def start_hls_stream(channel_id: int, output_dir: str) -> bool:
    """啟動 FFmpeg 將 RTSP 轉為 HLS 片段。"""
    if channel_id in _stream_processes:
        proc = _stream_processes[channel_id]
        if proc.poll() is None:
            return True  # 已在運行

    rtsp_url = get_rtsp_url(channel_id)
    logger.info(f"Starting HLS stream for channel {channel_id}")
    # 隱藏密碼的 log（僅顯示協議和 IP）
    _log_url = rtsp_url.split("@")[-1] if "@" in rtsp_url else rtsp_url
    logger.debug(f"RTSP → ...@{_log_url}")

    hls_dir = os.path.join(output_dir, f"ch{channel_id}")
    os.makedirs(hls_dir, exist_ok=True)
    playlist_path = os.path.join(hls_dir, "playlist.m3u8")

    cmd = [
        FFMPEG_PATH,
        "-rtsp_transport", "tcp",
        "-i", rtsp_url,
        "-c:v", "copy",
        "-c:a", "aac",
        "-f", "hls",
        "-hls_time", "2",
        "-hls_list_size", "5",
        "-hls_flags", "delete_segments+append_list",
        "-hls_segment_filename", os.path.join(hls_dir, "segment_%03d.ts"),
        playlist_path,
    ]

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        _stream_processes[channel_id] = proc
        logger.info(f"HLS stream started for channel {channel_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to start HLS stream for channel {channel_id}: {e}")
        return False


def stop_hls_stream(channel_id: int):
    """停止指定頻道的 HLS 串流。"""
    proc = _stream_processes.pop(channel_id, None)
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        logger.info(f"HLS stream stopped for channel {channel_id}")


def stop_all_streams():
    """停止所有 HLS 串流。"""
    for channel_id in list(_stream_processes.keys()):
        stop_hls_stream(channel_id)


def get_active_streams() -> list[int]:
    """取得目前運行中的串流頻道列表。"""
    active = []
    for channel_id, proc in list(_stream_processes.items()):
        if proc.poll() is None:
            active.append(channel_id)
        else:
            del _stream_processes[channel_id]
    return active
