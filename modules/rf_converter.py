# modules/rf_converter.py
# -------------------------------
# .rf (ALRS) 影片格式轉換為 MP4
# -------------------------------

import os
import subprocess
import tempfile
import logging
from models import db
from models.media import MediaFile
from config import CONVERTED_DIR, FFMPEG_PATH

logger = logging.getLogger(__name__)

ALRS_MAGIC = b"ALRSFile"
RSFM_MARKER = b"RSFm"
NAL_START_CODE = b"\x00\x00\x00\x01"
ALRS_HEADER_SIZE = 56


def extract_h264_from_rf(rf_path: str) -> bytes:
    """從 .rf (ALRS) 容器中擷取原始 H.264 位元串流。

    .rf 格式結構:
    - ALRSFile header (56 bytes)
    - RSFm 框架標記 (每幀 40 bytes header)
    - H.264 NAL 單元 (SPS + PPS + IDR)
    """
    with open(rf_path, "rb") as f:
        data = f.read()

    if data[:8] != ALRS_MAGIC:
        raise ValueError(f"Not an ALRS file: {rf_path}")

    h264_chunks = []
    i = ALRS_HEADER_SIZE

    while i < len(data) - 4:
        if data[i : i + 4] == NAL_START_CODE:
            # 找下一個 NAL start code 或 RSFm 標記
            next_nal = data.find(NAL_START_CODE, i + 4)
            next_rsfm = data.find(RSFM_MARKER, i + 4)

            if next_nal == -1 and next_rsfm == -1:
                h264_chunks.append(data[i:])
                break
            elif next_rsfm != -1 and (next_nal == -1 or next_rsfm < next_nal):
                h264_chunks.append(data[i:next_rsfm])
                i = next_rsfm + 40  # 跳過 RSFm header
            else:
                h264_chunks.append(data[i:next_nal])
                i = next_nal
        elif data[i : i + 4] == RSFM_MARKER:
            i += 40  # 跳過 RSFm header
        else:
            i += 1

    return b"".join(h264_chunks)


def convert_rf_to_mp4(rf_path: str, output_path: str) -> bool:
    """將 .rf 檔案轉換為 MP4。

    步驟:
    1. 擷取原始 H.264 NAL stream
    2. FFmpeg 包裝為 MP4 容器（-c:v copy 不重新編碼）
    """
    try:
        h264_data = extract_h264_from_rf(rf_path)
        if not h264_data:
            logger.error(f"No H.264 data extracted from: {rf_path}")
            return False

        # 寫入暫時 H.264 檔案
        with tempfile.NamedTemporaryFile(suffix=".h264", delete=False) as tmp:
            tmp.write(h264_data)
            h264_path = tmp.name

        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            cmd = [
                FFMPEG_PATH, "-y",
                "-f", "h264",
                "-i", h264_path,
                "-c:v", "copy",
                "-movflags", "+faststart",
                output_path,
            ]
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=30
            )
            if result.returncode != 0:
                logger.error(f"FFmpeg failed: {result.stderr}")
                return False
            return True
        finally:
            os.unlink(h264_path)

    except Exception as e:
        logger.error(f"Failed to convert {rf_path}: {e}")
        return False


def convert_media_file(media_file: MediaFile) -> bool:
    """轉換單一 MediaFile 的 .rf 為 MP4。"""
    if media_file.file_format != "rf":
        return False

    if media_file.conversion_status == "completed" and media_file.converted_path:
        if os.path.exists(media_file.converted_path):
            return True

    output_filename = f"{media_file.id}_{os.path.splitext(media_file.file_name)[0]}.mp4"
    output_path = os.path.join(CONVERTED_DIR, output_filename)

    media_file.conversion_status = "processing"
    db.session.commit()

    success = convert_rf_to_mp4(media_file.file_path, output_path)

    if success:
        media_file.converted_path = output_path
        media_file.conversion_status = "completed"
    else:
        media_file.conversion_status = "failed"

    db.session.commit()
    return success


def convert_all_pending():
    """轉換所有待處理的 .rf 檔案。"""
    pending = MediaFile.query.filter(
        MediaFile.file_format == "rf",
        MediaFile.conversion_status == "pending",
    ).all()

    success_count = 0
    for mf in pending:
        if convert_media_file(mf):
            success_count += 1

    logger.info(f"Converted {success_count}/{len(pending)} videos")
    return success_count
