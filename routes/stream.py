# routes/stream.py
# -------------------------------
# 即時影像：截圖監視器 + HLS 串流
# -------------------------------

import os
from flask import Blueprint, render_template, send_file, abort, jsonify, Response
from sqlalchemy import desc
from models import db
from models.media import MediaFile
from modules.rtsp_proxy import (
    start_hls_stream,
    stop_hls_stream,
    get_active_streams,
)
from modules.svms_db_reader import get_channel_alarm_configs
from config import CAMERA_IP, CAMERA_IP_MAP

stream_bp = Blueprint("stream", __name__)

HLS_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "hls")
os.makedirs(HLS_OUTPUT_DIR, exist_ok=True)

# 無截圖時的 1×1 灰色佔位 PNG（避免 <img> 顯示破圖）
_PLACEHOLDER_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108000000003a7e"
    "9b550000000a4944415478 9cc3f00000000101000518d84e0000000049454e44ae426082"
    .replace(" ", "")
)


@stream_bp.route("/stream")
def stream_list():
    """即時影像頻道列表（截圖監視器 + HLS）。"""
    channels = get_channel_alarm_configs()
    active_streams = get_active_streams()

    for ch in channels:
        ch_id = ch.get("ChannelID", 0)
        ch["camera_ip"] = CAMERA_IP_MAP.get(ch_id, CAMERA_IP or "")

        # 查詢該頻道最新截圖
        latest = (
            MediaFile.query
            .filter_by(channel_id=ch_id, media_type="image")
            .order_by(desc(MediaFile.captured_at))
            .first()
        )
        ch["has_snapshot"] = latest is not None
        ch["latest_at"]    = str(latest.captured_at) if latest else None

    return render_template(
        "stream/live.html",
        channels=channels,
        active_streams=active_streams,
        has_cameras=bool(CAMERA_IP_MAP or CAMERA_IP),
        camera_ip_map=CAMERA_IP_MAP,
    )


# ─────────────────────────────────────────
# 截圖即時監視器端點
# ─────────────────────────────────────────

@stream_bp.route("/stream/<int:channel_id>/latest")
def latest_snapshot(channel_id):
    """回傳該頻道最新一張截圖 PNG。

    前端以 ?t={timestamp} cache-busting 方式呼叫，保證每次拿到最新圖。
    """
    latest = (
        MediaFile.query
        .filter_by(channel_id=channel_id, media_type="image")
        .order_by(desc(MediaFile.captured_at))
        .first()
    )

    image_path = None
    if latest:
        if latest.thumbnail_path and os.path.exists(latest.thumbnail_path):
            image_path = latest.thumbnail_path
        elif os.path.exists(latest.file_path):
            image_path = latest.file_path

    if image_path:
        resp = send_file(image_path, mimetype="image/png")
    else:
        resp = Response(_PLACEHOLDER_PNG, mimetype="image/png")

    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    resp.headers["Pragma"]        = "no-cache"
    resp.headers["Expires"]       = "0"
    return resp


@stream_bp.route("/stream/<int:channel_id>/latest/info")
def latest_snapshot_info(channel_id):
    """回傳該頻道最新截圖的 JSON 資訊。"""
    latest = (
        MediaFile.query
        .filter_by(channel_id=channel_id, media_type="image")
        .order_by(desc(MediaFile.captured_at))
        .first()
    )
    if not latest:
        return jsonify({"has_snapshot": False})
    return jsonify({
        "has_snapshot": True,
        "id":           latest.id,
        "captured_at":  str(latest.captured_at),
        "capture_type": latest.capture_type,
        "file_name":    latest.file_name,
    })


# ─────────────────────────────────────────
# HLS 即時串流（需直接網路連線至攝影機）
# ─────────────────────────────────────────

@stream_bp.route("/stream/<int:channel_id>/start", methods=["POST"])
def start_stream(channel_id):
    """啟動頻道 HLS 串流。"""
    success = start_hls_stream(channel_id, HLS_OUTPUT_DIR)
    if success:
        return jsonify({"status": "started", "channel_id": channel_id})
    return jsonify({"status": "failed", "channel_id": channel_id}), 500


@stream_bp.route("/stream/<int:channel_id>/stop", methods=["POST"])
def stop_stream(channel_id):
    """停止頻道 HLS 串流。"""
    stop_hls_stream(channel_id)
    return jsonify({"status": "stopped", "channel_id": channel_id})


@stream_bp.route("/stream/<int:channel_id>/hls/<path:filename>")
def serve_hls(channel_id, filename):
    """提供 HLS 片段。"""
    file_path = os.path.join(HLS_OUTPUT_DIR, f"ch{channel_id}", filename)
    if not os.path.exists(file_path):
        abort(404)

    mimetype = "application/vnd.apple.mpegurl" if filename.endswith(".m3u8") else "video/mp2t"
    resp = send_file(file_path, mimetype=mimetype)
    resp.headers["Cache-Control"] = "no-cache"
    return resp
