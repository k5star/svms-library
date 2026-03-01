# app.py
# -------------------------------
# SVMS Media Library - Flask Application
# -------------------------------

from flask import Flask
from flask_cors import CORS
from flask_socketio import SocketIO
from models import db
from routes import register_routes
from modules.file_scanner import scan_svms_directories
from modules.thumbnail_generator import generate_all_thumbnails
from modules.file_watcher import start_file_watcher
from modules.mqtt_subscriber import SVMSMqttSubscriber
import config
import logging
import atexit

# -------------------------------
# Flask Application Factory
# -------------------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["SQLALCHEMY_DATABASE_URI"] = config.SQLALCHEMY_DATABASE_URI
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = config.SQLALCHEMY_TRACK_MODIFICATIONS

CORS(app)
db.init_app(app)
socketio = SocketIO(app, cors_allowed_origins="*")

logging.basicConfig(
    filename=config.LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
logging.getLogger().addHandler(console_handler)

logger = logging.getLogger(__name__)

# Register routes
register_routes(app)

# Global references for cleanup & status checks
_file_observer = None
_mqtt_subscriber = None

# Public aliases used by /api/system/status
file_watcher_observer = None
mqtt_subscriber = None


# -------------------------------
# Startup initialization
# -------------------------------
def initialize():
    """Application startup: create tables, scan files, start watchers."""
    global _file_observer, _mqtt_subscriber, file_watcher_observer, mqtt_subscriber

    with app.app_context():
        import models.media  # noqa: F401

        db.create_all()
        logger.info("Database initialized")

        # Initial scan of SVMS directories
        logger.info("Scanning SVMS directories...")
        result = scan_svms_directories()
        logger.info(f"Scan result: {result}")

        # Generate thumbnails for images
        logger.info("Generating thumbnails...")
        count = generate_all_thumbnails()
        logger.info(f"Generated {count} thumbnails")

    # Start file watcher for real-time new file detection
    # 傳入 socketio 讓 file_watcher 偵測到新截圖時能即時推播 WebSocket
    _file_observer = start_file_watcher(app, config.SVMS_ALL_DIRS, socketio=socketio)
    file_watcher_observer = _file_observer

    # Start MQTT subscriber for alarm events
    _mqtt_subscriber = SVMSMqttSubscriber(app, socketio)
    _mqtt_subscriber.start()
    mqtt_subscriber = _mqtt_subscriber


def cleanup():
    """Cleanup on shutdown."""
    global _file_observer, _mqtt_subscriber
    if _file_observer:
        _file_observer.stop()
    if _mqtt_subscriber:
        _mqtt_subscriber.stop()
    from modules.rtsp_proxy import stop_all_streams
    stop_all_streams()


atexit.register(cleanup)


if __name__ == "__main__":
    initialize()
    logger.info(f"Starting SVMS Media Library on port {config.FLASK_PORT}")
    logger.info(f"Open http://localhost:{config.FLASK_PORT} in your browser")
    socketio.run(
        app,
        host="0.0.0.0",
        port=config.FLASK_PORT,
        debug=config.FLASK_DEBUG,
        use_reloader=False,
        allow_unsafe_werkzeug=True,
    )
