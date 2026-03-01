# routes/media_api.py
# -------------------------------
# 媒體 REST API
# -------------------------------

import os
from flask import Blueprint, jsonify, request, send_file, abort
from models import db
from models.media import MediaFile, Tag, MediaFileTag
from modules.rf_converter import convert_media_file
from modules.thumbnail_generator import generate_thumbnail
from modules.file_scanner import scan_svms_directories
from modules.svms_db_reader import get_channel_alarm_configs
from modules.svms_http_api import test_connection as svms_http_test
from modules.rtsp_proxy import get_active_streams
from sqlalchemy import desc, func

api_bp = Blueprint("api", __name__)


@api_bp.route("/api/media")
def list_media():
    """列出媒體檔案（含分頁、篩選、排序）。"""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 50, type=int)

    query = MediaFile.query

    # 篩選
    media_type = request.args.get("type")
    if media_type:
        query = query.filter(MediaFile.media_type == media_type)

    capture_type = request.args.get("capture_type")
    if capture_type:
        query = query.filter(MediaFile.capture_type == capture_type)

    channel = request.args.get("channel")
    if channel:
        channels = [int(c) for c in channel.split(",")]
        query = query.filter(MediaFile.channel_id.in_(channels))

    direction = request.args.get("direction")
    if direction:
        query = query.filter(MediaFile.direction == direction)

    date_from = request.args.get("date_from")
    if date_from:
        query = query.filter(MediaFile.captured_at >= date_from)

    date_to = request.args.get("date_to")
    if date_to:
        query = query.filter(MediaFile.captured_at <= date_to + " 23:59:59")

    if request.args.get("starred") == "true":
        query = query.filter(MediaFile.is_starred.is_(True))

    tag_name = request.args.get("tag")
    if tag_name:
        query = query.join(MediaFile.tags).filter(Tag.name == tag_name)

    # 排序
    sort = request.args.get("sort", "captured_at")
    order = request.args.get("order", "desc")
    sort_col = getattr(MediaFile, sort, MediaFile.captured_at)
    query = query.order_by(desc(sort_col) if order == "desc" else sort_col)

    # 分頁
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "items": [m.to_dict() for m in pagination.items],
        "total": pagination.total,
        "page": page,
        "per_page": per_page,
        "pages": pagination.pages,
        "has_next": pagination.has_next,
    })


@api_bp.route("/api/media/<int:media_id>")
def get_media(media_id):
    """取得單一媒體詳情。"""
    media = MediaFile.query.get_or_404(media_id)
    return jsonify(media.to_dict())


@api_bp.route("/api/media/<int:media_id>", methods=["PATCH"])
def update_media(media_id):
    """更新媒體標註（星號、備註、標籤）。"""
    media = MediaFile.query.get_or_404(media_id)
    data = request.get_json()

    if "is_starred" in data:
        media.is_starred = data["is_starred"]
    if "notes" in data:
        media.notes = data["notes"]
    if "tags" in data:
        media.tags = []
        for tag_name in data["tags"]:
            tag = Tag.query.filter_by(name=tag_name).first()
            if not tag:
                tag = Tag(name=tag_name)
                db.session.add(tag)
            media.tags.append(tag)

    db.session.commit()
    return jsonify(media.to_dict())


@api_bp.route("/api/media/<int:media_id>/thumbnail")
def serve_thumbnail(media_id):
    """提供縮圖。"""
    media = MediaFile.query.get_or_404(media_id)

    # 嘗試產生縮圖
    if not media.thumbnail_path or not os.path.exists(media.thumbnail_path):
        generate_thumbnail(media)

    if media.thumbnail_path and os.path.exists(media.thumbnail_path):
        return send_file(media.thumbnail_path, mimetype="image/png")

    abort(404)


@api_bp.route("/api/media/<int:media_id>/file")
def serve_file(media_id):
    """提供原始檔案。"""
    media = MediaFile.query.get_or_404(media_id)
    if not os.path.exists(media.file_path):
        abort(404)
    return send_file(media.file_path)


@api_bp.route("/api/media/<int:media_id>/stream")
def serve_stream(media_id):
    """提供轉換後的 MP4 串流。"""
    media = MediaFile.query.get_or_404(media_id)

    if media.file_format != "rf":
        abort(400, description="Not a video file")

    # 需要時觸發轉換
    if media.conversion_status != "completed":
        convert_media_file(media)

    if media.converted_path and os.path.exists(media.converted_path):
        return send_file(media.converted_path, mimetype="video/mp4")

    abort(404, description="Video conversion failed")


# --- 標籤 API ---

@api_bp.route("/api/tags")
def list_tags():
    """列出所有標籤。"""
    tags = Tag.query.order_by(Tag.name).all()
    return jsonify([t.to_dict() for t in tags])


@api_bp.route("/api/tags", methods=["POST"])
def create_tag():
    """建立標籤。"""
    data = request.get_json()
    name = data.get("name", "").strip()
    if not name:
        abort(400, description="Tag name is required")

    existing = Tag.query.filter_by(name=name).first()
    if existing:
        return jsonify(existing.to_dict()), 200

    tag = Tag(name=name, color=data.get("color", "#3B82F6"))
    db.session.add(tag)
    db.session.commit()
    return jsonify(tag.to_dict()), 201


@api_bp.route("/api/tags/<int:tag_id>", methods=["DELETE"])
def delete_tag(tag_id):
    """刪除標籤。"""
    tag = Tag.query.get_or_404(tag_id)
    db.session.delete(tag)
    db.session.commit()
    return jsonify({"status": "deleted"})


# --- 頻道 & 統計 ---

@api_bp.route("/api/channels")
def list_channels():
    """列出攝影機頻道（含告警設定）。"""
    configs = get_channel_alarm_configs()
    return jsonify(configs)


@api_bp.route("/api/stats")
def get_stats():
    """取得統計數據。"""
    total = MediaFile.query.count()
    images = MediaFile.query.filter_by(media_type="image").count()
    videos = MediaFile.query.filter_by(media_type="video").count()
    starred = MediaFile.query.filter_by(is_starred=True).count()

    # 各頻道統計
    channel_stats = (
        db.session.query(MediaFile.channel_id, func.count(MediaFile.id))
        .group_by(MediaFile.channel_id)
        .all()
    )

    # 各類型統計
    type_stats = (
        db.session.query(MediaFile.capture_type, func.count(MediaFile.id))
        .group_by(MediaFile.capture_type)
        .all()
    )

    return jsonify({
        "total": total,
        "images": images,
        "videos": videos,
        "starred": starred,
        "by_channel": {str(ch): cnt for ch, cnt in channel_stats},
        "by_type": {t: cnt for t, cnt in type_stats},
    })


@api_bp.route("/api/system/scan", methods=["POST"])
def trigger_scan():
    """觸發目錄重新掃描。"""
    result = scan_svms_directories()
    return jsonify(result)


@api_bp.route("/api/system/status")
def system_status():
    """回傳各子系統連線狀態。

    回傳格式：
    {
        "svms_http":    bool,   # SVMS HTTP API (port 80) 是否可達
        "mqtt":         bool,   # MQTT subscriber 是否連線中
        "file_watcher": bool,   # watchdog file watcher 是否運行中
        "media_count":  int,    # 已索引媒體總數
        "active_streams": [int] # 目前正在串流的頻道 ID 列表
    }
    """
    # SVMS HTTP API
    svms_http_ok = svms_http_test()

    # MQTT 狀態 — 從 app 全域取得
    try:
        from app import mqtt_subscriber
        mqtt_ok = bool(getattr(mqtt_subscriber, "connected", False))
    except Exception:
        mqtt_ok = False

    # File watcher 狀態
    try:
        from app import file_watcher_observer
        fw_ok = (
            file_watcher_observer is not None
            and file_watcher_observer.is_alive()
        )
    except Exception:
        fw_ok = False

    media_count = MediaFile.query.count()
    active = get_active_streams()

    return jsonify({
        "svms_http":      svms_http_ok,
        "mqtt":           mqtt_ok,
        "file_watcher":   fw_ok,
        "media_count":    media_count,
        "active_streams": active,
    })
