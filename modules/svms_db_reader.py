# modules/svms_db_reader.py
# -------------------------------
# 唯讀存取 SVMS SQLite 資料庫
# -------------------------------

import sqlite3
import logging
import os
from config import SVMS_LOCAL_DB, SVMS_ALARM_DB

logger = logging.getLogger(__name__)


def _get_readonly_connection(db_path: str) -> sqlite3.Connection:
    """建立唯讀 SQLite 連線。"""
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"SVMS database not found: {db_path}")
    uri = f"file:{db_path}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def get_manual_records():
    """從 Local.db 讀取手動錄影紀錄。"""
    try:
        conn = _get_readonly_connection(SVMS_LOCAL_DB)
        cursor = conn.execute(
            "SELECT ID, GroupDevId, ChannelId, filePath, StartTime, EndTime, "
            "SaveStartTime, SaveTime FROM TLocalManualRecordFileInfo"
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except Exception as e:
        logger.error(f"Failed to read manual records: {e}")
        return []


def get_alarm_records():
    """從 Local.db 讀取告警錄影紀錄。"""
    try:
        conn = _get_readonly_connection(SVMS_LOCAL_DB)
        cursor = conn.execute(
            "SELECT ID, GroupDevId, ChannelId, filePath, StartTime, EndTime, "
            "AlarmType, SaveStartTime, SaveTime FROM TLocalAlarmRecordFileInfo"
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except Exception as e:
        logger.error(f"Failed to read alarm records: {e}")
        return []


def get_scheduled_records():
    """從 Local.db 讀取排程錄影紀錄。"""
    try:
        conn = _get_readonly_connection(SVMS_LOCAL_DB)
        cursor = conn.execute(
            "SELECT ID, GroupDevId, ChannelId, Factory, filePath, "
            "SaveTime, StartTime, EndTime, SaveStartTime "
            "FROM TLocalRecordFileInfo"
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except Exception as e:
        logger.error(f"Failed to read scheduled records: {e}")
        return []


def get_channel_alarm_configs():
    """從 Alarm.db 讀取各頻道告警設定。"""
    try:
        conn = _get_readonly_connection(SVMS_ALARM_DB)
        cursor = conn.execute(
            "SELECT ID, ChannelID, AlarmType, IntelligentBit, AIBit, "
            "AIFDAlarm, AILPDAlarm, ScheduleID, isChannel, AlarmLevel "
            "FROM TChannelAlarmConfig"
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except Exception as e:
        logger.error(f"Failed to read alarm configs: {e}")
        return []


def get_alarm_logs():
    """從 Alarm.db 讀取告警日誌。"""
    try:
        conn = _get_readonly_connection(SVMS_ALARM_DB)
        cursor = conn.execute(
            "SELECT ID, UserID, GroupID, GroupDeviceID, GroupChannelID, "
            "HappenTime, LogType, Content, Comment "
            "FROM TAlarmLog ORDER BY HappenTime DESC LIMIT 100"
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except Exception as e:
        logger.error(f"Failed to read alarm logs: {e}")
        return []


def get_operation_logs():
    """從 Alarm.db 讀取操作日誌。"""
    try:
        conn = _get_readonly_connection(SVMS_ALARM_DB)
        cursor = conn.execute(
            "SELECT ID, UserID, HappenTime, LogType, Content, Comment, "
            "UserName, GroupName, ChannelName, DeviceName "
            "FROM TOperationLog ORDER BY HappenTime DESC LIMIT 100"
        )
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except Exception as e:
        logger.error(f"Failed to read operation logs: {e}")
        return []


def get_alarm_schedules():
    """從 Alarm.db 讀取告警排程。"""
    try:
        conn = _get_readonly_connection(SVMS_ALARM_DB)
        cursor = conn.execute("SELECT * FROM TAlarmSchedule")
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return rows
    except Exception as e:
        logger.error(f"Failed to read alarm schedules: {e}")
        return []
