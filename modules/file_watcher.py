# modules/file_watcher.py
# -------------------------------
# watchdog 即時監控 SVMS 媒體目錄
# 新檔案偵測後透過 WebSocket 通知前端即時更新
# -------------------------------

import os
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from models import db
from models.media import MediaFile
from modules.media_parser import (
    parse_svms_filename,
    determine_capture_type,
    determine_media_type,
)
from config import SVMS_MEDIA_ROOT

logger = logging.getLogger(__name__)


class SVMSMediaHandler(FileSystemEventHandler):
    """處理 SVMS 媒體目錄中的新檔案，並透過 WebSocket 推播更新通知。"""

    def __init__(self, app, socketio=None):
        self.app = app
        self.socketio = socketio

    def on_created(self, event):
        if event.is_directory:
            return

        ext = os.path.splitext(event.src_path)[1].lower()
        if ext not in (".png", ".rf"):
            return

        filename = os.path.basename(event.src_path)
        logger.info(f"New file detected: {filename}")

        with self.app.app_context():
            # 避免重複
            existing = MediaFile.query.filter_by(file_path=event.src_path).first()
            if existing:
                return

            try:
                parsed = parse_svms_filename(filename)
            except ValueError:
                logger.debug(f"Skipping unparseable file: {filename}")
                return

            relative_path = os.path.relpath(event.src_path, SVMS_MEDIA_ROOT)
            capture_type = determine_capture_type(relative_path)
            media_type = determine_media_type(parsed.extension)

            thumbnail_path = None
            if media_type == "video":
                png_companion = event.src_path.replace(".rf", ".png")
                if os.path.exists(png_companion):
                    thumbnail_path = png_companion
            elif media_type == "image":
                # 圖片本身即是縮圖
                thumbnail_path = event.src_path

            file_size = os.path.getsize(event.src_path)

            media_file = MediaFile(
                file_path=event.src_path,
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
            db.session.commit()
            logger.info(f"Indexed new file: {filename} (id={media_file.id})")

            # --- WebSocket 即時推播 ---
            # 通知前端「某頻道有新截圖」，Live 監視器立即刷新
            if self.socketio:
                try:
                    payload = {
                        "id":           media_file.id,
                        "channel_id":   parsed.channel_id,
                        "media_type":   media_type,
                        "capture_type": capture_type,
                        "captured_at":  str(parsed.captured_at),
                        # 讓前端直接呼叫 latest 端點刷新截圖
                        "latest_url":   f"/stream/{parsed.channel_id}/latest",
                    }
                    self.socketio.emit("new_media", payload, namespace="/")
                    logger.debug(
                        f"WebSocket new_media emitted: ch={parsed.channel_id}, type={media_type}"
                    )
                except Exception as ws_err:
                    logger.warning(f"WebSocket emit failed: {ws_err}")


def start_file_watcher(app, directories, socketio=None):
    """啟動 watchdog observer 監控 SVMS 目錄。

    Args:
        app:       Flask app instance
        directories: 要監控的目錄列表
        socketio:  Flask-SocketIO instance（可選，用於 WebSocket 推播）
    """
    handler = SVMSMediaHandler(app, socketio=socketio)
    observer = Observer()

    watched = 0
    for directory in directories:
        if os.path.exists(directory):
            observer.schedule(handler, directory, recursive=True)
            watched += 1
            logger.info(f"Watching: {directory}")
        else:
            logger.warning(f"Directory not found, skipping: {directory}")

    if watched > 0:
        observer.start()
        logger.info(f"File watcher started, monitoring {watched} directories")
    else:
        logger.warning("No directories to watch")

    return observer
