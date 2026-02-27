"""
Integration Tests.
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock

from packages.core.pipeline import DetectionPipeline, PipelineResult
from packages.detection.yolo_detector import Detection
from packages.detection.face_detector import FaceDetection


class TestDetectionPipeline:
    """Test Detection Pipeline."""

    @pytest.fixture
    def mock_components(self):
        """Create mock pipeline components."""
        yolo = Mock()
        yolo.detect_persons = Mock(return_value=[])
        
        face = Mock()
        face.detect = Mock(return_value=[])
        
        motion = Mock()
        motion.detect = Mock(return_value=None)
        
        overlay = Mock()
        overlay.render_all = Mock(side_effect=lambda frame, **kwargs: frame)
        
        return {
            'yolo': yolo,
            'face': face,
            'motion': motion,
            'overlay': overlay
        }

    def test_pipeline_initialization(self, mock_components):
        """Test pipeline initialization."""
        pipeline = DetectionPipeline(
            camera_id="test",
            yolo_detector=mock_components['yolo'],
            face_detector=mock_components['face'],
            motion_detector=mock_components['motion'],
            overlay_renderer=mock_components['overlay']
        )
        
        assert pipeline.camera_id == "test"
        assert pipeline.yolo_detector == mock_components['yolo']

    def test_process_frame_empty(self, mock_components):
        """Test processing frame with no detections."""
        pipeline = DetectionPipeline(
            camera_id="test",
            yolo_detector=mock_components['yolo'],
            face_detector=mock_components['face'],
            motion_detector=mock_components['motion'],
            overlay_renderer=mock_components['overlay']
        )
        
        frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
        result = pipeline.process_frame(frame)
        
        assert isinstance(result, PipelineResult)
        assert result.has_persons is False

    def test_process_frame_with_person(self, mock_components):
        """Test processing frame with person detection."""
        person_detection = Detection(
            class_id=0,
            class_name="person",
            confidence=0.95,
            bbox=(100, 100, 300, 400),
            center=(200, 250)
        )
        mock_components['yolo'].detect_persons = Mock(return_value=[person_detection])
        
        pipeline = DetectionPipeline(
            camera_id="test",
            yolo_detector=mock_components['yolo'],
            face_detector=mock_components['face'],
            overlay_renderer=mock_components['overlay']
        )
        
        frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
        result = pipeline.process_frame(frame)
        
        assert result.has_persons is True
        assert len(result.persons) == 1


class TestIntegration:
    """Integration tests."""

    def test_full_detection_flow(self):
        """Test full detection flow."""
        from packages.camera.ptz_controller import TargetPosition
        from packages.process.tracking import TargetTracker
        
        tracker = TargetTracker()
        
        detection1 = Detection(
            class_id=0, class_name="person", confidence=0.9,
            bbox=(100, 100, 200, 300), center=(150, 200)
        )
        
        tracklets = tracker.update([detection1])
        
        assert len(tracklets) == 1
        assert tracklets[0].track_id == 0
