# modules/media_parser.py
# -------------------------------
# SVMS 檔案命名規則解析器
# -------------------------------

import re
from datetime import datetime
from dataclasses import dataclass


@dataclass
class ParsedMediaFile:
    group_dev_id: int
    channel_id: int
    device_id: str
    direction: str
    capture_hash: str
    captured_at: datetime
    extension: str


def parse_svms_filename(filename: str) -> ParsedMediaFile:
    """解析 SVMS 檔案命名規則。

    格式: {group}_{channel}_{deviceID}_{direction}_{hash}_{YYYYMMDDHHmmss}.{ext}
    範例: 0_2_H7GTA3CL8PVV7D6S111A_IN_15f23df379f0480fa27a96af3dc3fc1a_20260207110644.png
          0_1_H7GTA3CL8PVV7D6S111A_203_187eb008b6e34a8c8ac338cf3fa0fcae_20260222095826.rf
    """
    pattern = r"^(\d+)_(\d+)_([A-Za-z0-9]+)_([A-Za-z0-9]+)_([a-f0-9]+)_(\d{14})\.(png|rf)$"
    match = re.match(pattern, filename)
    if not match:
        raise ValueError(f"Cannot parse SVMS filename: {filename}")

    return ParsedMediaFile(
        group_dev_id=int(match.group(1)),
        channel_id=int(match.group(2)),
        device_id=match.group(3),
        direction=match.group(4),
        capture_hash=match.group(5),
        captured_at=datetime.strptime(match.group(6), "%Y%m%d%H%M%S"),
        extension=match.group(7),
    )


def determine_capture_type(relative_path: str) -> str:
    """根據目錄路徑判斷擷取類型。"""
    path_lower = relative_path.lower().replace("\\", "/")
    if "manual capture" in path_lower:
        return "manual_capture"
    elif "alarm capture" in path_lower:
        return "alarm_capture"
    elif "download capture" in path_lower:
        return "download_capture"
    elif "manual record" in path_lower:
        return "manual_record"
    elif "alarm record" in path_lower:
        return "alarm_record"
    elif "download record" in path_lower:
        return "download_record"
    return "unknown"


def determine_media_type(extension: str) -> str:
    """根據副檔名判斷媒體類型。"""
    if extension.lower() == "png":
        return "image"
    elif extension.lower() == "rf":
        return "video"
    return "unknown"
