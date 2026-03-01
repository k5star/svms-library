# routes/gallery.py
# -------------------------------
# Gallery 影像瀏覽頁面
# -------------------------------

from flask import Blueprint, render_template, request
from models.media import MediaFile, Tag
from sqlalchemy import desc

gallery_bp = Blueprint("gallery", __name__)


@gallery_bp.route("/gallery")
def index():
    """Gallery 主頁面。"""
    # 取得篩選參數
    channels = sorted(
        set(
            r[0]
            for r in MediaFile.query.with_entities(MediaFile.channel_id)
            .distinct()
            .all()
        )
    )
    directions = sorted(
        set(
            r[0]
            for r in MediaFile.query.with_entities(MediaFile.direction)
            .distinct()
            .all()
            if r[0]
        )
    )
    capture_types = sorted(
        set(
            r[0]
            for r in MediaFile.query.with_entities(MediaFile.capture_type)
            .distinct()
            .all()
            if r[0]
        )
    )
    tags = Tag.query.order_by(Tag.name).all()

    return render_template(
        "gallery/index.html",
        channels=channels,
        directions=directions,
        capture_types=capture_types,
        tags=tags,
    )


@gallery_bp.route("/gallery/<int:media_id>")
def detail(media_id):
    """單一媒體詳情頁面。"""
    media = MediaFile.query.get_or_404(media_id)
    # 取得前後項目
    prev_media = (
        MediaFile.query.filter(MediaFile.captured_at < media.captured_at)
        .order_by(desc(MediaFile.captured_at))
        .first()
    )
    next_media = (
        MediaFile.query.filter(MediaFile.captured_at > media.captured_at)
        .order_by(MediaFile.captured_at)
        .first()
    )
    return render_template(
        "gallery/detail.html",
        media=media,
        prev_media=prev_media,
        next_media=next_media,
    )


@gallery_bp.route("/gallery/grid")
def grid_partial():
    """HTMX 片段: 媒體網格（支援無限捲動）。"""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 50, type=int)

    query = _build_filter_query(request.args)
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return render_template(
        "partials/media_grid.html",
        media_files=pagination.items,
        page=page,
        has_next=pagination.has_next,
    )


def _build_filter_query(args):
    """根據篩選參數建立查詢。"""
    query = MediaFile.query

    # 媒體類型
    media_type = args.get("media_type")
    if media_type:
        query = query.filter(MediaFile.media_type == media_type)

    # 擷取類型
    capture_type = args.get("capture_type")
    if capture_type:
        query = query.filter(MediaFile.capture_type == capture_type)

    # 頻道
    channel = args.get("channel")
    if channel:
        channels = [int(c) for c in channel.split(",")]
        query = query.filter(MediaFile.channel_id.in_(channels))

    # 方向
    direction = args.get("direction")
    if direction:
        query = query.filter(MediaFile.direction == direction)

    # 日期範圍
    date_from = args.get("date_from")
    if date_from:
        query = query.filter(MediaFile.captured_at >= date_from)

    date_to = args.get("date_to")
    if date_to:
        query = query.filter(MediaFile.captured_at <= date_to + " 23:59:59")

    # 星號
    if args.get("starred") == "true":
        query = query.filter(MediaFile.is_starred.is_(True))

    # 標籤
    tag = args.get("tag")
    if tag:
        query = query.join(MediaFile.tags).filter(Tag.name == tag)

    # 排序
    sort = args.get("sort", "captured_at")
    order = args.get("order", "desc")
    sort_col = getattr(MediaFile, sort, MediaFile.captured_at)
    query = query.order_by(desc(sort_col) if order == "desc" else sort_col)

    return query
