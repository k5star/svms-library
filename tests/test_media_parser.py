"""tests/test_media_parser.py - Media parser unit tests."""

import pytest
from datetime import datetime
from modules.media_parser import (
    parse_svms_filename,
    determine_capture_type,
    determine_media_type,
)


class TestParseSvmsFilename:
    def test_parse_png_in(self):
        result = parse_svms_filename(
            "0_2_H7GTA3CL8PVV7D6S111A_IN_15f23df379f0480fa27a96af3dc3fc1a_20260207110644.png"
        )
        assert result.group_dev_id == 0
        assert result.channel_id == 2
        assert result.device_id == "H7GTA3CL8PVV7D6S111A"
        assert result.direction == "IN"
        assert result.capture_hash == "15f23df379f0480fa27a96af3dc3fc1a"
        assert result.captured_at == datetime(2026, 2, 7, 11, 6, 44)
        assert result.extension == "png"

    def test_parse_rf_numeric_direction(self):
        result = parse_svms_filename(
            "0_1_H7GTA3CL8PVV7D6S111A_203_187eb008b6e34a8c8ac338cf3fa0fcae_20260222095826.rf"
        )
        assert result.group_dev_id == 0
        assert result.channel_id == 1
        assert result.direction == "203"
        assert result.extension == "rf"
        assert result.captured_at == datetime(2026, 2, 22, 9, 58, 26)

    def test_parse_out_direction(self):
        result = parse_svms_filename(
            "0_1_H7GTA3CL8PVV7D6S111A_OUT_abc123def456789012345678abcdef01_20260111143000.png"
        )
        assert result.direction == "OUT"

    def test_invalid_filename(self):
        with pytest.raises(ValueError):
            parse_svms_filename("random_file.txt")

    def test_invalid_extension(self):
        with pytest.raises(ValueError):
            parse_svms_filename(
                "0_2_H7GTA3CL8PVV7D6S111A_IN_abcdef1234567890abcdef1234567890_20260207110644.jpg"
            )


class TestDetermineCaptureType:
    def test_manual_capture(self):
        assert determine_capture_type("picture\\Manual Capture\\20260207\\file.png") == "manual_capture"

    def test_alarm_capture(self):
        assert determine_capture_type("picture/Alarm Capture/20260207/file.png") == "alarm_capture"

    def test_manual_record(self):
        assert determine_capture_type("video\\Manual Record\\20260222\\file.rf") == "manual_record"

    def test_alarm_record(self):
        assert determine_capture_type("video/Alarm Record/20260222/file.rf") == "alarm_record"

    def test_download_capture(self):
        assert determine_capture_type("picture/Download Capture/file.png") == "download_capture"

    def test_unknown(self):
        assert determine_capture_type("some/other/path/file.png") == "unknown"


class TestDetermineMediaType:
    def test_png(self):
        assert determine_media_type("png") == "image"

    def test_rf(self):
        assert determine_media_type("rf") == "video"

    def test_unknown(self):
        assert determine_media_type("mp4") == "unknown"
