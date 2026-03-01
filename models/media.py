from datetime import datetime
from models import db


class MediaFile(db.Model):
    __tablename__ = "media_files"

    id = db.Column(db.Integer, primary_key=True)
    file_path = db.Column(db.String(500), unique=True, nullable=False, index=True)
    file_name = db.Column(db.String(200), nullable=False)
    file_size = db.Column(db.Integer)

    # SVMS 檔名解析欄位
    group_dev_id = db.Column(db.Integer, default=0)
    channel_id = db.Column(db.Integer, nullable=False, index=True)
    device_id = db.Column(db.String(50), nullable=False, index=True)
    direction = db.Column(db.String(10))
    capture_hash = db.Column(db.String(40))
    captured_at = db.Column(db.DateTime, nullable=False, index=True)

    # 分類
    media_type = db.Column(db.String(10))  # image / video
    capture_type = db.Column(db.String(20))  # manual_capture / alarm_capture / manual_record / alarm_record ...
    file_format = db.Column(db.String(10))  # png / rf

    # 處理狀態
    thumbnail_path = db.Column(db.String(500))
    converted_path = db.Column(db.String(500))
    conversion_status = db.Column(db.String(20), default="pending")

    # 圖片/影片資訊
    width = db.Column(db.Integer)
    height = db.Column(db.Integer)
    duration_seconds = db.Column(db.Float)

    # SVMS 資料庫交叉參照
    svms_record_id = db.Column(db.Integer)
    svms_start_time = db.Column(db.DateTime)
    svms_end_time = db.Column(db.DateTime)

    # 使用者標註
    is_starred = db.Column(db.Boolean, default=False)
    is_archived = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tags = db.relationship("Tag", secondary="media_file_tags", back_populates="media_files")

    def to_dict(self):
        return {
            "id": self.id,
            "file_name": self.file_name,
            "file_size": self.file_size,
            "channel_id": self.channel_id,
            "device_id": self.device_id,
            "direction": self.direction,
            "captured_at": self.captured_at.isoformat() if self.captured_at else None,
            "media_type": self.media_type,
            "capture_type": self.capture_type,
            "file_format": self.file_format,
            "thumbnail_path": self.thumbnail_path,
            "converted_path": self.converted_path,
            "conversion_status": self.conversion_status,
            "width": self.width,
            "height": self.height,
            "duration_seconds": self.duration_seconds,
            "is_starred": self.is_starred,
            "notes": self.notes,
            "tags": [t.to_dict() for t in self.tags],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<MediaFile {self.file_name} ch{self.channel_id}>"


class Tag(db.Model):
    __tablename__ = "tags"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    color = db.Column(db.String(7), default="#3B82F6")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    media_files = db.relationship("MediaFile", secondary="media_file_tags", back_populates="tags")

    def to_dict(self):
        return {"id": self.id, "name": self.name, "color": self.color}

    def __repr__(self):
        return f"<Tag {self.name}>"


class MediaFileTag(db.Model):
    __tablename__ = "media_file_tags"
    media_file_id = db.Column(db.Integer, db.ForeignKey("media_files.id"), primary_key=True)
    tag_id = db.Column(db.Integer, db.ForeignKey("tags.id"), primary_key=True)


class AlarmEvent(db.Model):
    __tablename__ = "alarm_events"

    id = db.Column(db.Integer, primary_key=True)
    channel_id = db.Column(db.Integer, nullable=False, index=True)
    device_id = db.Column(db.String(50))
    alarm_type = db.Column(db.String(50))
    severity = db.Column(db.String(20))
    occurred_at = db.Column(db.DateTime, nullable=False, index=True)
    description = db.Column(db.Text)
    mqtt_topic = db.Column(db.String(100))
    raw_payload = db.Column(db.Text)
    acknowledged = db.Column(db.Boolean, default=False)

    media_file_id = db.Column(db.Integer, db.ForeignKey("media_files.id"))
    media_file = db.relationship("MediaFile")

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "channel_id": self.channel_id,
            "alarm_type": self.alarm_type,
            "severity": self.severity,
            "occurred_at": self.occurred_at.isoformat() if self.occurred_at else None,
            "description": self.description,
            "acknowledged": self.acknowledged,
            "media_file_id": self.media_file_id,
        }

    def __repr__(self):
        return f"<AlarmEvent ch{self.channel_id} {self.alarm_type}>"
