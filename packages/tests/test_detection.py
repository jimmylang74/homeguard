"""
Tests for Detection Module.
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock

from packages.detection.motion_detector import MotionDetector, MotionResult
from packages.detection.face_detector import FaceDetector, FaceDetection
from packages.detection.yolo_detector import YOLODetector, Detection


class TestMotionDetector:
    """Test Motion Detector."""

    @pytest.fixture
    def sample_frame(self):
        """Create sample frame."""
        return np.random.randint(0, 255, (1080, 1920, 3), dtype=np.uint8)

    def test_motion_detector_initialization(self):
        """Test motion detector initialization."""
        detector = MotionDetector(threshold=30, min_area=500)
        
        assert detector.threshold == 30
        assert detector.min_area == 500

    def test_first_frame_no_motion(self, sample_frame):
        """Test first frame returns no motion."""
        detector = MotionDetector()
        
        result = detector.detect(sample_frame)
        
        assert isinstance(result, MotionResult)
        assert result.has_motion is False
        assert len(result.motion_regions) == 0

    def test_reset(self, sample_frame):
        """Test detector reset."""
        detector = MotionDetector()
        
        detector.detect(sample_frame)
        detector.reset()
        
        assert detector.previous_frame is None


class TestFaceDetector:
    """Test Face Detector."""

    def test_face_detector_initialization(self):
        """Test face detector initialization."""
        detector = FaceDetector(confidence=0.7, min_face_size=80)
        
        assert detector.confidence == 0.7
        assert detector.min_face_size == 80

    def test_check_frontal_symmetric(self):
        """Test frontal check with symmetric face."""
        detector = FaceDetector()
        
        face = np.ones((100, 80, 3), dtype=np.uint8) * 200
        
        result = detector._check_frontal(face, 0, 0, 80, 100)
        
        assert isinstance(result, bool)


class TestYOLODetector:
    """Test YOLO Detector."""

    def test_yolo_detector_initialization(self):
        """Test YOLO detector initialization."""
        detector = YOLODetector(model_name="yolov8n.pt", confidence=0.5)
        
        assert detector.confidence == 0.5
        assert detector.model_name == "yolov8n.pt"
        assert detector._initialized is False

    @patch('homeguard.detection.yolo_detector.YOLO')
    def test_initialize(self, mock_yolo):
        """Test detector initialization."""
        mock_model = Mock()
        mock_yolo.return_value = mock_model
        
        detector = YOLODetector()
        result = detector.initialize()
        
        assert result is True
        assert detector._initialized is True

    def test_detection_dataclass(self):
        """Test Detection dataclass."""
        detection = Detection(
            class_id=0,
            class_name="person",
            confidence=0.95,
            bbox=(100, 100, 200, 300),
            center=(150, 200)
        )
        
        assert detection.class_id == 0
        assert detection.class_name == "person"
        assert detection.confidence == 0.95
