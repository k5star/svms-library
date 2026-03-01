# modules/mqtt_subscriber.py
# -------------------------------
# MQTT 告警訂閱 (擴展 parkyard 模式)
# -------------------------------

import json
import logging
from datetime import datetime
import paho.mqtt.client as mqtt
from models import db
from models.media import AlarmEvent
from config import MQTT_BROKER, MQTT_PORT

logger = logging.getLogger(__name__)

ALARM_TOPICS = [
    ("parking/status", 0),
    ("parking/gate/#", 0),
    ("svms/alarm/#", 0),
    ("svms/event/#", 0),
]


class SVMSMqttSubscriber:
    """MQTT 訂閱器: 接收告警事件並儲存到資料庫。"""

    def __init__(self, app, socketio=None):
        self.app = app
        self.socketio = socketio
        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id="svms-library",
        )
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect
        self.connected = False

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            logger.info(f"MQTT connected to {MQTT_BROKER}:{MQTT_PORT}")
            self.connected = True
            for topic, qos in ALARM_TOPICS:
                client.subscribe(topic, qos)
                logger.info(f"Subscribed to: {topic}")
        else:
            logger.error(f"MQTT connection failed: {reason_code}")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        self.connected = False
        logger.warning(f"MQTT disconnected: {reason_code}")

    def _on_message(self, client, userdata, msg):
        logger.info(f"MQTT message: {msg.topic} -> {msg.payload}")

        with self.app.app_context():
            try:
                payload_str = msg.payload.decode("utf-8", errors="replace")

                # 嘗試解析 JSON payload
                try:
                    payload_data = json.loads(payload_str)
                except (json.JSONDecodeError, ValueError):
                    payload_data = {"raw": payload_str}

                # 建立告警事件
                alarm = AlarmEvent(
                    channel_id=payload_data.get("channel_id", 0),
                    device_id=payload_data.get("device_id", ""),
                    alarm_type=self._extract_alarm_type(msg.topic, payload_data),
                    severity=payload_data.get("severity", "medium"),
                    occurred_at=datetime.utcnow(),
                    description=payload_data.get("description", payload_str),
                    mqtt_topic=msg.topic,
                    raw_payload=payload_str,
                )
                db.session.add(alarm)
                db.session.commit()

                # 透過 WebSocket 推送到前端
                if self.socketio:
                    self.socketio.emit("alarm", alarm.to_dict(), namespace="/")

            except Exception as e:
                logger.error(f"Error processing MQTT message: {e}")

    def _extract_alarm_type(self, topic, payload_data):
        """從 topic 或 payload 提取告警類型。"""
        if "alarm_type" in payload_data:
            return payload_data["alarm_type"]
        parts = topic.split("/")
        if len(parts) >= 3:
            return parts[2]
        if "gate" in topic:
            return "gate"
        return "unknown"

    def start(self):
        """啟動 MQTT 連線（失敗時於背景重試，不阻擋 app 啟動）。"""
        import threading

        def _connect_with_retry():
            import time
            for attempt in range(1, 6):
                try:
                    self.client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
                    self.client.loop_start()
                    logger.info("MQTT subscriber started")
                    return
                except Exception as e:
                    wait = attempt * 10
                    logger.warning(
                        f"MQTT connect attempt {attempt}/5 failed: {e}. "
                        f"Retrying in {wait}s..."
                    )
                    time.sleep(wait)
            logger.error("MQTT subscriber failed after 5 attempts. Will not retry.")

        threading.Thread(target=_connect_with_retry, daemon=True).start()

    def stop(self):
        """停止 MQTT 連線。"""
        self.client.loop_stop()
        self.client.disconnect()
        logger.info("MQTT subscriber stopped")
