# modules/thumbnail_generator.py
# -------------------------------
# 縮圖產生器
# -------------------------------

import os
import logging
from PIL import Image
from models import db
from models.media import MediaFile
from config import THUMBNAIL_DIR, THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT

logger = logging.getLogger(__name__)


def generate_thumbnail(media_file: MediaFile) -> str | None:
    """為圖片類型的媒體檔案產生縮圖。影片已有 SVMS 配對的 .png。"""
    if media_file.media_type != "image":
        return media_file.thumbnail_path

    if media_file.thumbnail_path and os.path.exists(media_file.thumbnail_path):
        return media_file.thumbnail_path

    try:
        source_path = media_file.file_path
        if not os.path.exists(source_path):
            logger.warning(f"Source file not found: {source_path}")
            return None

        thumb_filename = f"thumb_{media_file.id}_{media_file.file_name}"
        thumb_path = os.path.join(THUMBNAIL_DIR, thumb_filename)

        with Image.open(source_path) as img:
            # 更新原始尺寸
            media_file.width = img.width
            media_file.height = img.height

            img.thumbnail((THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT), Image.LANCZOS)
            img.save(thumb_path, "PNG", optimize=True)

        media_file.thumbnail_path = thumb_path
        db.session.commit()
        return thumb_path

    except Exception as e:
        logger.error(f"Failed to generate thumbnail for {media_file.file_name}: {e}")
        return None


def generate_all_thumbnails():
    """為所有缺少縮圖的圖片檔案產生縮圖。"""
    media_files = MediaFile.query.filter(
        MediaFile.media_type == "image",
        MediaFile.thumbnail_path.is_(None),
    ).all()

    count = 0
    for mf in media_files:
        if generate_thumbnail(mf):
            count += 1

    logger.info(f"Generated {count} thumbnails")
    return count
