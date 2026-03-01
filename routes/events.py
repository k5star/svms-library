# routes/events.py
# -------------------------------
# 告警事件時間線
# -------------------------------

from flask import Blueprint, render_template, request, jsonify
from models.media import AlarmEvent
from sqlalchemy import desc

events_bp = Blueprint("events", __name__)


@events_bp.route("/events")
def timeline():
    """告警事件時間線頁面。"""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 50, type=int)

    query = AlarmEvent.query

    channel = request.args.get("channel")
    if channel:
        query = query.filter(AlarmEvent.channel_id == int(channel))

    alarm_type = request.args.get("alarm_type")
    if alarm_type:
        query = query.filter(AlarmEvent.alarm_type == alarm_type)

    date_from = request.args.get("date_from")
    if date_from:
        query = query.filter(AlarmEvent.occurred_at >= date_from)

    date_to = request.args.get("date_to")
    if date_to:
        query = query.filter(AlarmEvent.occurred_at <= date_to + " 23:59:59")

    pagination = query.order_by(desc(AlarmEvent.occurred_at)).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return render_template(
        "events/timeline.html",
        alarms=pagination.items,
        pagination=pagination,
    )


@events_bp.route("/api/alarms")
def list_alarms():
    """告警事件 JSON API。"""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 50, type=int)

    query = AlarmEvent.query.order_by(desc(AlarmEvent.occurred_at))
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "items": [a.to_dict() for a in pagination.items],
        "total": pagination.total,
        "page": page,
        "has_next": pagination.has_next,
    })


@events_bp.route("/api/alarms/<int:alarm_id>/acknowledge", methods=["POST"])
def acknowledge_alarm(alarm_id):
    """確認告警事件。"""
    from models import db
    alarm = AlarmEvent.query.get_or_404(alarm_id)
    alarm.acknowledged = True
    db.session.commit()
    return jsonify(alarm.to_dict())
