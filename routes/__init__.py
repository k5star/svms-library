# routes/__init__.py
# -------------------------------
# Blueprint 註冊
# -------------------------------


def register_routes(app):
    from routes.gallery import gallery_bp
    from routes.media_api import api_bp
    from routes.dashboard import dashboard_bp
    from routes.events import events_bp
    from routes.stream import stream_bp
    from routes.search import search_bp
    from routes.parkyard import parkyard_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(gallery_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(stream_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(parkyard_bp)
