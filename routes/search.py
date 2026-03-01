# routes/search.py
# -------------------------------
# AI 搜尋: 車牌 / 人臉辨識
# -------------------------------

from flask import Blueprint, render_template, request, jsonify
from models.media import MediaFile, AlarmEvent
from modules.svms_db_reader import get_channel_alarm_configs
from sqlalchemy import desc, or_

search_bp = Blueprint("search", __name__)


@search_bp.route("/search")
def search_page():
    """搜尋頁面。"""
    configs = get_channel_alarm_configs()
    # 找出啟用了 AI 功能的頻道
    ai_channels = []
    for ch in configs:
        ai_info = {"channel_id": ch["ChannelID"]}
        if ch.get("AILPDAlarm"):
            ai_info["lpd"] = True
        if ch.get("AIFDAlarm"):
            ai_info["fd"] = True
        if ch.get("AIBit"):
            ai_info["ai_bit"] = ch["AIBit"]
        ai_channels.append(ai_info)

    return render_template("search/index.html", ai_channels=ai_channels)


@search_bp.route("/api/search/plate")
def search_plate():
    """搜尋車牌相關的媒體和事件。"""
    plate = request.args.get("plate", "").strip().upper()
    if not plate:
        return jsonify({"error": "plate parameter required"}), 400

    # 搜尋告警事件中包含車牌的紀錄
    alarms = AlarmEvent.query.filter(
        or_(
            AlarmEvent.alarm_type == "lpd",
            AlarmEvent.alarm_type.ilike("%plate%"),
            AlarmEvent.description.ilike(f"%{plate}%"),
            AlarmEvent.raw_payload.ilike(f"%{plate}%"),
        )
    ).order_by(desc(AlarmEvent.occurred_at)).limit(50).all()

    # 搜尋媒體備註中包含車牌的檔案
    media = MediaFile.query.filter(
        MediaFile.notes.ilike(f"%{plate}%")
    ).order_by(desc(MediaFile.captured_at)).limit(50).all()

    return jsonify({
        "plate": plate,
        "alarms": [a.to_dict() for a in alarms],
        "media": [m.to_dict() for m in media],
    })


@search_bp.route("/api/search/face")
def search_face():
    """搜尋人臉偵測相關事件。"""
    channel = request.args.get("channel")
    date_from = request.args.get("date_from")
    date_to = request.args.get("date_to")

    query = AlarmEvent.query.filter(
        or_(
            AlarmEvent.alarm_type == "fd",
            AlarmEvent.alarm_type.ilike("%face%"),
        )
    )

    if channel:
        query = query.filter(AlarmEvent.channel_id == int(channel))
    if date_from:
        query = query.filter(AlarmEvent.occurred_at >= date_from)
    if date_to:
        query = query.filter(AlarmEvent.occurred_at <= date_to + " 23:59:59")

    alarms = query.order_by(desc(AlarmEvent.occurred_at)).limit(100).all()

    return jsonify({
        "events": [a.to_dict() for a in alarms],
        "total": len(alarms),
    })
