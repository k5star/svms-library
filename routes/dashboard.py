# routes/dashboard.py
# -------------------------------
# 首頁儀表板
# -------------------------------

from flask import Blueprint, render_template
from models.media import MediaFile, AlarmEvent
from sqlalchemy import func

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    """首頁儀表板。"""
    total_media = MediaFile.query.count()
    total_images = MediaFile.query.filter_by(media_type="image").count()
    total_videos = MediaFile.query.filter_by(media_type="video").count()
    total_starred = MediaFile.query.filter_by(is_starred=True).count()
    total_alarms = AlarmEvent.query.count()

    # 最近的媒體檔案
    recent_media = (
        MediaFile.query.order_by(MediaFile.captured_at.desc()).limit(12).all()
    )

    # 最近的告警
    recent_alarms = (
        AlarmEvent.query.order_by(AlarmEvent.occurred_at.desc()).limit(10).all()
    )

    return render_template(
        "dashboard/index.html",
        total_media=total_media,
        total_images=total_images,
        total_videos=total_videos,
        total_starred=total_starred,
        total_alarms=total_alarms,
        recent_media=recent_media,
        recent_alarms=recent_alarms,
    )
