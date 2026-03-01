# routes/parkyard.py
# -------------------------------
# Parkyard 停車場系統整合
# -------------------------------

import os
import sqlite3
import logging
from flask import Blueprint, render_template, jsonify, request
from config import PARKYARD_DB_PATH

logger = logging.getLogger(__name__)
parkyard_bp = Blueprint("parkyard", __name__)


def _get_parkyard_connection():
    """唯讀連接 parkyard SQLite 資料庫。"""
    if not os.path.exists(PARKYARD_DB_PATH):
        raise FileNotFoundError(f"Parkyard database not found: {PARKYARD_DB_PATH}")
    uri = f"file:{PARKYARD_DB_PATH}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@parkyard_bp.route("/parkyard")
def parkyard_dashboard():
    """停車場整合儀表板。"""
    stats = get_parkyard_stats()
    recent = get_recent_parking_records(limit=20)
    return render_template(
        "parkyard/index.html",
        stats=stats,
        recent_records=recent,
    )


@parkyard_bp.route("/api/parkyard/records")
def parkyard_records():
    """停車紀錄 JSON API。"""
    plate = request.args.get("plate", "")
    status = request.args.get("status", "")
    limit = request.args.get("limit", 50, type=int)

    records = get_recent_parking_records(
        plate=plate, status=status, limit=limit
    )
    return jsonify(records)


@parkyard_bp.route("/api/parkyard/stats")
def parkyard_stats_api():
    """停車場統計數據。"""
    return jsonify(get_parkyard_stats())


@parkyard_bp.route("/api/parkyard/plate/<plate_no>")
def plate_history(plate_no):
    """查詢指定車牌的停車歷史。"""
    try:
        conn = _get_parkyard_connection()
        cursor = conn.execute(
            "SELECT pr.*, pay.method, pay.amount, pay.status as pay_status, pay.paid_at "
            "FROM parking_records pr "
            "LEFT JOIN payment_records pay ON pr.payment_id = pay.id "
            "WHERE pr.plate_no = ? "
            "ORDER BY pr.checkin_time DESC LIMIT 50",
            (plate_no.upper(),),
        )
        records = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify({"plate_no": plate_no, "records": records})
    except FileNotFoundError:
        return jsonify({"error": "Parkyard database not available"}), 503
    except Exception as e:
        logger.error(f"Plate history error: {e}")
        return jsonify({"error": str(e)}), 500


def get_parkyard_stats():
    """取得停車場統計數據。"""
    try:
        conn = _get_parkyard_connection()
        stats = {}

        row = conn.execute(
            "SELECT COUNT(*) as total FROM parking_records"
        ).fetchone()
        stats["total_records"] = row["total"] if row else 0

        row = conn.execute(
            "SELECT COUNT(*) as active FROM parking_records WHERE status = 'IN_PROGRESS'"
        ).fetchone()
        stats["active_parking"] = row["active"] if row else 0

        row = conn.execute(
            "SELECT COUNT(*) as completed FROM parking_records WHERE status = 'COMPLETED'"
        ).fetchone()
        stats["completed_parking"] = row["completed"] if row else 0

        row = conn.execute(
            "SELECT SUM(amount) as total_revenue FROM payment_records WHERE status = 'PAID'"
        ).fetchone()
        stats["total_revenue"] = row["total_revenue"] if row and row["total_revenue"] else 0

        conn.close()
        return stats
    except FileNotFoundError:
        return {"error": "Parkyard database not available"}
    except Exception as e:
        logger.error(f"Parkyard stats error: {e}")
        return {"error": str(e)}


def get_recent_parking_records(plate="", status="", limit=50):
    """取得最近的停車紀錄。"""
    try:
        conn = _get_parkyard_connection()
        query = (
            "SELECT pr.*, pay.method, pay.amount, pay.status as pay_status "
            "FROM parking_records pr "
            "LEFT JOIN payment_records pay ON pr.payment_id = pay.id "
            "WHERE 1=1 "
        )
        params = []

        if plate:
            query += "AND pr.plate_no LIKE ? "
            params.append(f"%{plate.upper()}%")
        if status:
            query += "AND pr.status = ? "
            params.append(status)

        query += "ORDER BY pr.checkin_time DESC LIMIT ?"
        params.append(limit)

        cursor = conn.execute(query, params)
        records = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return records
    except FileNotFoundError:
        return []
    except Exception as e:
        logger.error(f"Parkyard records error: {e}")
        return []
