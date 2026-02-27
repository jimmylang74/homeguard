"""
Tests for PTZ Control.
"""

import pytest
from unittest.mock import Mock, MagicMock

from packages.camera.ptz_controller import PTZController, TargetPosition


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

    def test_ptz_enabled(self, mock_onvif_client):
        """Test PTZ is enabled."""
        controller = PTZController(mock_onvif_client)
        
        assert controller.enabled is True

    def test_ptz_disabled(self, mock_onvif_client):
        """Test PTZ can be disabled."""
        mock_onvif_client.config.onvif.ptz = False
        
        controller = PTZController(mock_onvif_client)
        
        assert controller.enabled is False

    def test_calculate_move_center(self, mock_onvif_client):
        """Test move calculation at center."""
        controller = PTZController(mock_onvif_client, 1920, 1080)
        
        target = TargetPosition(
            x=910, y=490, width=100, height=100,
            center_x=960, center_y=540
        )
        
        pan, tilt, zoom = controller.calculate_ptz_move(target)
        
        assert abs(pan) < 0.1
        assert abs(tilt) < 0.1

    def test_calculate_move_left(self, mock_onvif_client):
        """Test move calculation when target is left."""
        controller = PTZController(mock_onvif_client, 1920, 1080)
        
        target = TargetPosition(
            x=100, y=540, width=100, height=100,
            center_x=150, center_y=540
        )
        
        pan, tilt, zoom = controller.calculate_ptz_move(target)
        
        assert pan < -0.1

    def test_calculate_move_right(self, mock_onvif_client):
        """Test move calculation when target is right."""
        controller = PTZController(mock_onvif_client, 1920, 1080)
        
        target = TargetPosition(
            x=1800, y=540, width=100, height=100,
            center_x=1850, center_y=540
        )
        
        pan, tilt, zoom = controller.calculate_ptz_move(target)
        
        assert pan > 0.1

    def test_calculate_move_up(self, mock_onvif_client):
        """Test move calculation when target is up."""
        controller = PTZController(mock_onvif_client, 1920, 1080)
        
        target = TargetPosition(
            x=960, y=100, width=100, height=100,
            center_x=960, center_y=150
        )
        
        pan, tilt, zoom = controller.calculate_ptz_move(target)
        
        assert tilt < -0.1

    def test_calculate_move_down(self, mock_onvif_client):
        """Test move calculation when target is down."""
        controller = PTZController(mock_onvif_client, 1920, 1080)
        
        target = TargetPosition(
            x=960, y=980, width=100, height=100,
            center_x=960, center_y=1030
        )
        
        pan, tilt, zoom = controller.calculate_ptz_move(target)
        
        assert tilt > 0.1

    def test_stop_tracking(self, mock_onvif_client):
        """Test stopping PTZ."""
        controller = PTZController(mock_onvif_client)
        
        controller.stop_tracking()
        
        mock_onvif_client.stop_ptz.assert_called_once()

    def test_threshold_setting(self, mock_onvif_client):
        """Test threshold setting."""
        controller = PTZController(mock_onvif_client)
        
        controller.set_threshold(0.2)
        
        assert controller.center_threshold == 0.2

    def test_speed_range_setting(self, mock_onvif_client):
        """Test speed range setting."""
        controller = PTZController(mock_onvif_client)
        
        controller.set_speed_range(0.2, 0.8)
        
        assert controller.min_speed == 0.2
        assert controller.max_speed == 0.8
