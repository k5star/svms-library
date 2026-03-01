# modules/file_scanner.py
# -------------------------------
# 初始掃描 SVMS 媒體目錄
# -------------------------------

import os
import logging
from models import db
from models.media import MediaFile
from modules.media_parser import (
    parse_svms_filename,
    determine_capture_type,
    determine_media_type,
)
from config import SVMS_ALL_DIRS, SVMS_MEDIA_ROOT

logger = logging.getLogger(__name__)


def scan_svms_directories():
    """掃描所有 SVMS 媒體目錄，索引新檔案。"""
    new_count = 0
    skip_count = 0
    error_count = 0

    for base_dir in SVMS_ALL_DIRS:
        if not os.path.exists(base_dir):
            logger.warning(f"Directory not found: {base_dir}")
            continue

        for root, _dirs, files in os.walk(base_dir):
            for filename in files:
                ext = os.path.splitext(filename)[1].lower()
                if ext not in (".png", ".rf"):
                    continue

                file_path = os.path.join(root, filename)

                # 跳過已索引的檔案
                existing = MediaFile.query.filter_by(file_path=file_path).first()
                if existing:
                    skip_count += 1
                    continue

                try:
                    parsed = parse_svms_filename(filename)
                except ValueError:
                    # 影片的配對 .png 縮圖有時檔名格式不同，跳過
                    logger.debug(f"Skipping unparseable file: {filename}")
                    error_count += 1
                    continue

                relative_path = os.path.relpath(file_path, SVMS_MEDIA_ROOT)
                capture_type = determine_capture_type(relative_path)
                media_type = determine_media_type(parsed.extension)

                # 影片的配對 .png 縮圖
                thumbnail_path = None
                if media_type == "video":
                    png_companion = file_path.replace(".rf", ".png")
                    if os.path.exists(png_companion):
                        thumbnail_path = png_companion

                file_size = os.path.getsize(file_path)

                media_file = MediaFile(
                    file_path=file_path,
                    file_name=filename,
                    file_size=file_size,
                    group_dev_id=parsed.group_dev_id,
                    channel_id=parsed.channel_id,
                    device_id=parsed.device_id,
                    direction=parsed.direction,
                    capture_hash=parsed.capture_hash,
                    captured_at=parsed.captured_at,
                    media_type=media_type,
                    capture_type=capture_type,
                    file_format=parsed.extension,
                    thumbnail_path=thumbnail_path,
                    conversion_status="pending" if media_type == "video" else "not_needed",
                )
                db.session.add(media_file)
                new_count += 1

    db.session.commit()
    logger.info(f"Scan complete: {new_count} new, {skip_count} skipped, {error_count} errors")
    return {"new": new_count, "skipped": skip_count, "errors": error_count}
