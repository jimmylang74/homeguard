"""
Tests for Configuration Module.
"""

import os
import tempfile
import pytest
import yaml

from packages.config.config_manager import (
    ConfigManager,
    AppConfig,
    CameraConfig,
    ONVIFConfig,
    PollingConfig,
    DetectionConfig,
    RecordingConfig,
    FaceCaptureConfig
)


class TestConfigManager:
    """Test configuration manager."""

    def test_load_default_config(self):
        """Test loading default configuration."""
        config = ConfigManager("/nonexistent/config.yaml")
        result = config.load()
        
        assert isinstance(result, AppConfig)
        assert result.system.log_level == "INFO"

    def test_parse_camera_config(self):
        """Test parsing camera configuration."""
        config_data = {
            "system": {"log_level": "INFO"},
            "global": {},
            "cameras": [
                {
                    "id": "test_camera",
                    "name": "Test Camera",
                    "ip": "192.168.1.100",
                    "port": 8080,
                    "username": "admin",
                    "password": "admin123"
                }
            ]
        }
        
        manager = ConfigManager.__new__(ConfigManager)
        manager.config_path = "test.yaml"
        result = manager._parse_config(config_data)
        
        assert len(result.cameras) == 1
        assert result.cameras[0].id == "test_camera"
        assert result.cameras[0].ip == "192.168.1.100"

    def test_onvif_config_parsing(self):
        """Test ONVIF configuration parsing."""
        config_data = {
            "system": {"log_level": "INFO"},
            "global": {},
            "cameras": [
                {
                    "id": "test_camera",
                    "name": "Test",
                    "ip": "192.168.1.100",
                    "onvif": {
                        "enabled": True,
                        "profile_s": True,
                        "ptz": True
                    }
                }
            ]
        }
        
        manager = ConfigManager.__new__(ConfigManager)
        manager.config_path = "test.yaml"
        result = manager._parse_config(config_data)
        
        assert result.cameras[0].onvif.enabled is True
        assert result.cameras[0].onvif.profile_s is True
        assert result.cameras[0].onvif.ptz is True

    def test_polling_config_parsing(self):
        """Test polling configuration parsing."""
        config_data = {
            "system": {"log_level": "INFO"},
            "global": {},
            "cameras": [
                {
                    "id": "test_camera",
                    "name": "Test",
                    "ip": "192.168.1.100",
                    "polling": {
                        "enabled": True,
                        "fps": 10,
                        "motion_threshold": 50
                    }
                }
            ]
        }
        
        manager = ConfigManager.__new__(ConfigManager)
        manager.config_path = "test.yaml"
        result = manager._parse_config(config_data)
        
        assert result.cameras[0].polling.enabled is True
        assert result.cameras[0].polling.fps == 10
        assert result.cameras[0].polling.motion_threshold == 50

    def test_default_values(self):
        """Test default configuration values."""
        config_data = {
            "system": {},
            "global": {},
            "cameras": [
                {
                    "id": "test_camera",
                    "name": "Test",
                    "ip": "192.168.1.100"
                }
            ]
        }
        
        manager = ConfigManager.__new__(ConfigManager)
        manager.config_path = "test.yaml"
        result = manager._parse_config(config_data)
        
        assert result.system.log_level == "INFO"
        assert result.cameras[0].port == 8080
        assert result.cameras[0].onvif.enabled is True

    def test_create_sample_config(self):
        """Test creating sample configuration."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.yaml') as f:
            temp_path = f.name
        
        try:
            ConfigManager.create_sample_config(temp_path)
            
            assert os.path.exists(temp_path)
            
            with open(temp_path, 'r') as f:
                loaded = yaml.safe_load(f)
            
            assert "cameras" in loaded
            assert len(loaded["cameras"]) > 0
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
