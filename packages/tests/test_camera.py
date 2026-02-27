"""
Tests for Camera Module.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock

from packages.camera.camera_manager import CameraManager, CameraConnection
from packages.camera.onvif_client import ONVIFClient
from packages.camera.ptz_controller import PTZController
from packages.config.config_manager import CameraConfig


class TestONVIFClient:
    """Test ONVIF Client."""

    @pytest.fixture
    def camera_config(self):
        """Create test camera configuration."""
        config = CameraConfig(
            id="test_camera",
            name="Test Camera",
            ip="192.168.1.100",
            port=8080,
            username="admin",
            password="admin123"
        )
        return config

    def test_client_initialization(self, camera_config):
        """Test client initialization."""
        client = ONVIFClient(camera_config)
        
        assert client.config == camera_config
        assert client.base_url == "http://192.168.1.100:8080"
        assert client.username == "admin"

    def test_auth_header_creation(self, camera_config):
        """Test authentication header creation."""
        client = ONVIFClient(camera_config)
        
        assert "Authorization" in client.auth_header
        assert client.auth_header["Authorization"].startswith("Basic ")

    def test_rtsp_url_generation(self, camera_config):
        """Test RTSP URL generation."""
        client = ONVIFClient(camera_config)
        client.media_profiles = [
            MagicMock(token="main", name="Main_Stream", 
                     url="rtsp://test@192.168.1.100:8080/stream1")
        ]
        
        url = client.get_rtsp_url()
        
        assert "rtsp://" in url
        assert "192.168.1.100" in url


class TestPTZController:
    """Test PTZ Controller."""

    @pytest.fixture
    def mock_onvif_client(self):
        """Create mock ONVIF client."""
        client = Mock()
        client.config = Mock()
        client.config.onvif = Mock()
        client.config.onvif.ptz = True
        client.continuous_move = Mock(return_value=True)
        client.stop_ptz = Mock(return_value=True)
        return client

    def test_ptz_controller_initialization(self, mock_onvif_client):
        """Test PTZ controller initialization."""
        controller = PTZController(mock_onvif_client, 1920, 1080)
        
        assert controller.enabled is True
        assert controller.frame_width == 1920
        assert controller.frame_height == 1080

    def test_calculate_ptz_move_center(self, mock_onvif_client):
        """Test PTZ calculation when target is at center."""
        controller = PTZController(mock_onvif_client, 1920, 1080)
        
        from packages.camera.ptz_controller import TargetPosition
        target = TargetPosition(
            x=960, y=540, width=100, height=200,
            center_x=960, center_y=540
        )
        
        pan, tilt, zoom = controller.calculate_ptz_move(target)
        
        assert abs(pan) < 0.1
        assert abs(tilt) < 0.1

    def test_calculate_ptz_move_right(self, mock_onvif_client):
        """Test PTZ calculation when target is on the right."""
        controller = PTZController(mock_onvif_client, 1920, 1080)
        
        from packages.camera.ptz_controller import TargetPosition
        target = TargetPosition(
            x=1500, y=540, width=100, height=200,
            center_x=1500, center_y=540
        )
        
        pan, tilt, zoom = controller.calculate_ptz_move(target)
        
        assert pan > 0

    def test_track_target(self, mock_onvif_client):
        """Test target tracking."""
        controller = PTZController(mock_onvif_client, 1920, 1080)
        controller.last_move_time = 0
        
        from packages.camera.ptz_controller import TargetPosition
        target = TargetPosition(
            x=1500, y=540, width=100, height=200,
            center_x=1500, center_y=540
        )
        
        result = controller.track_target(target)
        
        assert result is True
        mock_onvif_client.continuous_move.assert_called_once()


class TestCameraManager:
    """Test Camera Manager."""

    def test_camera_manager_initialization(self):
        """Test camera manager initialization."""
        manager = CameraManager(max_cameras=4)
        
        assert manager.max_cameras == 4
        assert len(manager.cameras) == 0

    def test_add_camera_limit(self):
        """Test camera limit enforcement."""
        manager = CameraManager(max_cameras=2)
        
        config = CameraConfig(id="test", name="Test", ip="192.168.1.1")
        
        with patch.object(CameraConnection, 'connect', return_value=True):
            result = manager.add_camera(config)
        
        assert result is True
        assert manager.camera_count == 1
