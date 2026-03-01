# modules/database.py
# -------------------------------
# 資料庫初始化
# -------------------------------

from models import db


def init_db(app):
    db.init_app(app)
    with app.app_context():
        db.create_all()
