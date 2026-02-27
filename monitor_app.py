"""
Real-time Monitoring Web Application.
Provides:
1. Real-time video streaming with face recognition
2. Local video recording
3. Multi-camera support
"""

import base64
import io
import os
import sys
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import yaml
from flask import Flask, jsonify, render_template, request, Response

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from packages.camera.camera_manager import CameraConnection
from packages.config.config_manager import CameraConfig, ConfigManager
from packages.core.monitor import HomeGuardMonitor
from packages.core.pipeline import DetectionPipeline
from packages.detection.face_detector import FaceDetector
from packages.detection.face_processor import FaceProcessor
from packages.detection.yolo_detector import YOLODetector
from packages.process.overlay_renderer import OverlayRenderer
from packages.storage.face_database import FaceDatabase
from packages.storage.recording_service import RecordingService

app = Flask(__name__)
app.config["SECRET_KEY"] = "homeguard-monitor-secret"

# Global state
_monitor = None
_camera_configs = {}
_frame_buffers = {}
_frame_locks = {}
_recording_services = {}
_face_database = None


def get_face_database():
    """Get face database singleton."""
    global _face_database
    if _face_database is None:
        _face_database = FaceDatabase()
    return _face_database


def load_config():
    """Load camera configuration."""
    config_path = os.environ.get("HOMEGUARD_CONFIG", "/workspace/homeguard/config.yaml")
    
    if not os.path.exists(config_path):
        return []
    
    with open(config_path, "r") as f:
        config_data = yaml.safe_load(f)
    
    return config_data.get("cameras", [])


def get_camera_config(camera_id: str):
    """Get camera config by ID."""
    cameras = load_config()
    
    for cam in cameras:
        if cam.get("id") == camera_id:
            return cam
    
    return None


def create_camera_connection(camera_id: str) -> CameraConnection:
    """Create camera connection from config."""
    cam_data = get_camera_config(camera_id)
    
    if not cam_data:
        raise ValueError(f"Camera not found: {camera_id}")
    
    config = CameraConfig(
        id=cam_data["id"],
        name=cam_data["name"],
        ip=cam_data["ip"],
        port=cam_data["port"],
        username=cam_data.get("username", "admin"),
        password=cam_data.get("password", "admin")
    )
    
    return CameraConnection(config)


class VideoStreamProcessor:
    """Process video stream with detection and recognition."""
    
    def __init__(self, camera_id: str):
        self.camera_id = camera_id
        self.camera_connection = None
        self.running = False
        self.thread = None
        
        # Detection components
        self.yolo_detector = None
        self.face_detector = None
        self.face_processor = None
        self.overlay_renderer = OverlayRenderer()
        
        # Database
        self.face_database = get_face_database()
        self._known_embeddings = []
        self._known_names = []
        
        # Recording
        self.recording_service = None
        self.is_recording = False
        self.record_all = True  # Record everything by default
        
        # Frame buffer for streaming
        self.latest_frame = None
        self.latest_frame_time = 0
        self.frame_lock = threading.Lock()
        
        self._load_known_faces()
    
    def _load_known_faces(self):
        """Load known faces from database."""
        try:
            self._known_embeddings, self._known_names = self.face_database.get_all_embeddings()
            print(f"Loaded {len(self._known_embeddings)} known faces")
        except Exception as e:
            print(f"Failed to load known faces: {e}")
    
    def initialize(self):
        """Initialize detection components."""
        try:
            # Create camera connection
            self.camera_connection = create_camera_connection(self.camera_id)
            
            if not self.camera_connection.connect():
                print(f"Failed to connect to camera: {self.camera_id}")
                return False
            
            # Initialize YOLO detector
            self.yolo_detector = YOLODetector(confidence=0.5)
            self.yolo_detector.initialize()
            
            # Initialize face detector
            self.face_detector = FaceDetector(confidence=0.7, min_face_size=80)
            self.face_detector.initialize()
            
            # Initialize face processor
            self.face_processor = FaceProcessor()
            self.face_processor.initialize()
            
            # Initialize recording service
            output_dir = "/var/lib/homeguard/recordings"
            os.makedirs(output_dir, exist_ok=True)
            
            self.recording_service = RecordingService(
                output_dir=output_dir,
                pre_buffer_seconds=0,
                post_buffer_seconds=10,
                fps=25
            )
            
            print(f"Initialized processor for camera: {self.camera_id}")
            return True
            
        except Exception as e:
            print(f"Failed to initialize processor: {e}")
            return False
    
    def start(self):
        """Start processing video."""
        if self.running:
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._process_loop, daemon=True)
        self.thread.start()
    
    def stop(self):
        """Stop processing."""
        self.running = False
        
        if self.is_recording:
            self.stop_recording()
        
        if self.thread:
            self.thread.join(timeout=2)
        
        if self.camera_connection:
            self.camera_connection.disconnect()
    
    def _process_loop(self):
        """Main processing loop."""
        while self.running:
            try:
                # Get snapshot from camera
                snapshot = self.camera_connection.onvif_client.get_snapshot()
                
                if snapshot is None:
                    time.sleep(0.5)
                    continue
                
                # Process frame with detection
                processed_frame = self._process_frame(snapshot)
                
                # Store latest frame
                with self.frame_lock:
                    self.latest_frame = processed_frame
                    self.latest_frame_time = time.time()
                
                # Handle recording
                if self.record_all and not self.is_recording:
                    self.start_recording()
                
                if self.is_recording and self.recording_service:
                    h, w = snapshot.shape[:2]
                    if self.camera_id not in self.recording_service.active_recorders:
                        self.recording_service.start_recording(self.camera_id, w, h)
                    self.recording_service.write_frame(self.camera_id, snapshot)
                    self.recording_service.schedule_stop(self.camera_id, 10)
                
                # Small delay to prevent overwhelming
                time.sleep(0.03)  # ~30 FPS max
                
            except Exception as e:
                print(f"Error in process loop: {e}")
                time.sleep(1)
    
    def _process_frame(self, frame: np.ndarray) -> np.ndarray:
        """Process a single frame."""
        # Detect persons
        persons = self.yolo_detector.detect_persons(frame)
        
        # Detect faces
        faces = []
        if persons:
            for person in persons:
                x1, y1, x2, y2 = person.bbox
                person_roi = frame[y1:y2, x1:x2]
                
                if person_roi.size > 0:
                    person_faces = self.face_detector.detect(person_roi)
                    
                    for pf in person_faces:
                        if pf.is_frontal:
                            adjusted_bbox = (
                                pf.bbox[0] + x1,
                                pf.bbox[1] + y1,
                                pf.bbox[2] + x1,
                                pf.bbox[3] + y1
                            )
                            
                            # Try to recognize
                            face_image = self.face_processor.extract_face_from_bbox(frame, adjusted_bbox)
                            
                            name = "Unknown"
                            color = (0, 165, 255)  # Orange for unknown
                            
                            if face_image is not None:
                                embedding = self.face_processor.extract_face_embedding(face_image)
                                
                                if embedding is not None:
                                    matched_name, distance = self.face_processor.find_best_match(
                                        embedding,
                                        self._known_embeddings,
                                        self._known_names
                                    )
                                    
                                    if matched_name is not None:
                                        name = matched_name
                                        color = (0, 255, 255)  # Yellow for recognized
                            
                            # Draw box with name
                            cv2.rectangle(frame, (adjusted_bbox[0], adjusted_bbox[1]), 
                                        (adjusted_bbox[2], adjusted_bbox[3]), color, 2)
                            
                            # Draw name
                            cv2.putText(frame, name, (adjusted_bbox[0], adjusted_bbox[1] - 10),
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        # Add timestamp
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, timestamp, (10, frame.shape[0] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return frame
    
    def get_frame(self) -> np.ndarray:
        """Get latest frame."""
        with self.frame_lock:
            return self.latest_frame
    
    def start_recording(self):
        """Start recording."""
        if not self.is_recording:
            self.is_recording = True
            print(f"Started recording: {self.camera_id}")
    
    def stop_recording(self):
        """Stop recording."""
        if self.is_recording and self.recording_service:
            self.recording_service.stop_recording(self.camera_id)
            self.is_recording = False
            print(f"Stopped recording: {self.camera_id}")


# Global processors
_processors = {}


def get_processor(camera_id: str) -> VideoStreamProcessor:
    """Get or create video processor."""
    global _processors
    
    if camera_id not in _processors:
        _processors[camera_id] = VideoStreamProcessor(camera_id)
    
    return _processors[camera_id]


def generate_frames(camera_id: str):
    """Generate video frames for streaming."""
    processor = get_processor(camera_id)
    
    if not processor.camera_connection:
        if not processor.initialize():
            return
    
    processor.start()
    
    while True:
        frame = processor.get_frame()
        
        if frame is None:
            time.sleep(0.1)
            continue
        
        # Encode to JPEG
        _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        frame_bytes = buffer.tobytes()
        
        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n")


# Routes
@app.route("/")
def index():
    """Main page."""
    return render_template("monitor_index.html")


@app.route("/api/cameras", methods=["GET"])
def get_cameras():
    """Get list of cameras."""
    try:
        cameras = load_config()
        
        camera_list = []
        for cam in cameras:
            camera_list.append({
                "id": cam.get("id"),
                "name": cam.get("name"),
                "ip": cam.get("ip"),
                "port": cam.get("port")
            })
        
        return jsonify({"cameras": camera_list})
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cameras/<camera_id>/status", methods=["GET"])
def get_camera_status(camera_id: str):
    """Get camera status."""
    try:
        processor = get_processor(camera_id)
        
        return jsonify({
            "camera_id": camera_id,
            "running": processor.running if processor.camera_connection else False,
            "recording": processor.is_recording,
            "known_faces": len(processor._known_embeddings)
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cameras/<camera_id>/start", methods=["POST"])
def start_camera(camera_id: str):
    """Start camera processing."""
    try:
        processor = get_processor(camera_id)
        
        if not processor.camera_connection:
            if not processor.initialize():
                return jsonify({"error": "Failed to initialize camera"}), 500
        
        processor.start()
        
        return jsonify({"success": True, "camera_id": camera_id})
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cameras/<camera_id>/stop", methods=["POST"])
def stop_camera(camera_id: str):
    """Stop camera processing."""
    try:
        processor = get_processor(camera_id)
        processor.stop()
        
        return jsonify({"success": True})
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cameras/<camera_id>/record/start", methods=["POST"])
def start_recording(camera_id: str):
    """Start recording."""
    try:
        processor = get_processor(camera_id)
        processor.start_recording()
        
        return jsonify({"success": True})
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cameras/<camera_id>/record/stop", methods=["POST"])
def stop_recording(camera_id: str):
    """Stop recording."""
    try:
        processor = get_processor(camera_id)
        processor.stop_recording()
        
        return jsonify({"success": True})
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cameras/<camera_id>/stream")
def video_stream(camera_id: str):
    """Video stream endpoint."""
    return Response(
        generate_frames(camera_id),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


def create_monitor_templates():
    """Create HTML template for monitor."""
    templates_dir = Path("templates")
    templates_dir.mkdir(exist_ok=True)

    html_content = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HomeGuard - Real-time Monitor</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #1a1a1a; color: #fff; }
        .header { background: #2d2d2d; padding: 15px 20px; display: flex; justify-content: space-between; align-items: center; }
        .header h1 { font-size: 20px; color: #fff; }
        .header .status { display: flex; gap: 20px; align-items: center; }
        
        .main { display: flex; height: calc(100vh - 60px); }
        .sidebar { width: 250px; background: #2d2d2d; padding: 15px; overflow-y: auto; }
        .sidebar h3 { margin-bottom: 15px; font-size: 14px; color: #888; text-transform: uppercase; }
        
        .camera-list { list-style: none; }
        .camera-item { padding: 12px; margin-bottom: 8px; background: #3d3d3d; border-radius: 6px; cursor: pointer; transition: background 0.2s; }
        .camera-item:hover { background: #4d4d4d; }
        .camera-item.active { background: #007bff; }
        .camera-item .name { font-weight: 500; margin-bottom: 5px; }
        .camera-item .ip { font-size: 12px; color: #888; }
        
        .content { flex: 1; padding: 20px; display: flex; flex-direction: column; }
        .video-container { flex: 1; background: #000; border-radius: 8px; overflow: hidden; display: flex; align-items: center; justify-content: center; }
        .video-container img { max-width: 100%; max-height: 100%; }
        
        .controls { margin-top: 15px; display: flex; gap: 10px; }
        .btn { padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; font-size: 14px; }
        .btn-primary { background: #007bff; color: white; }
        .btn-primary:hover { background: #0056b3; }
        .btn-danger { background: #dc3545; color: white; }
        .btn-danger:hover { background: #c82333; }
        .btn-success { background: #28a745; color: white; }
        .btn-success:hover { background: #218838; }
        
        .no-camera { color: #888; font-size: 18px; }
        
        .recording-indicator { display: none; color: #dc3545; font-weight: bold; }
        .recording-indicator.active { display: inline; }
    </style>
</head>
<body>
    <div class="header">
        <h1>HomeGuard - Real-time Monitor</h1>
        <div class="status">
            <span id="face-count">Known Faces: 0</span>
            <span class="recording-indicator" id="recording-indicator">● REC</span>
        </div>
    </div>
    
    <div class="main">
        <div class="sidebar">
            <h3>Cameras</h3>
            <ul class="camera-list" id="camera-list"></ul>
        </div>
        
        <div class="content">
            <div class="video-container">
                <img id="video-stream" src="" alt="Select a camera">
                <span class="no-camera" id="no-camera" style="display: none;">Select a camera to view</span>
            </div>
            
            <div class="controls">
                <button class="btn btn-primary" id="btn-start" onclick="startCamera()">Start</button>
                <button class="btn btn-danger" id="btn-stop" onclick="stopCamera()">Stop</button>
                <button class="btn btn-success" id="btn-record" onclick="toggleRecording()">Start Recording</button>
            </div>
        </div>
    </div>
    
    <script>
        let currentCamera = null;
        
        async function loadCameras() {
            try {
                const res = await fetch('/api/cameras');
                const data = await res.json();
                
                const list = document.getElementById('camera-list');
                list.innerHTML = '';
                
                data.cameras.forEach(cam => {
                    const li = document.createElement('li');
                    li.className = 'camera-item';
                    li.dataset.id = cam.id;
                    li.innerHTML = '<div class="name">' + cam.name + '</div><div class="ip">' + cam.ip + ':' + cam.port + '</div>';
                    li.onclick = () => selectCamera(cam.id);
                    list.appendChild(li);
                });
            } catch (e) {
                console.error(e);
            }
        }
        
        function selectCamera(cameraId) {
            currentCamera = cameraId;
            
            // Update UI
            document.querySelectorAll('.camera-item').forEach(item => {
                item.classList.remove('active');
                if (item.dataset.id === cameraId) {
                    item.classList.add('active');
                }
            });
            
            document.getElementById('no-camera').style.display = 'none';
            document.getElementById('video-stream').style.display = 'block';
            document.getElementById('video-stream').src = '/api/cameras/' + cameraId + '/stream';
            
            // Update status
            updateStatus();
        }
        
        async function updateStatus() {
            if (!currentCamera) return;
            
            try {
                const res = await fetch('/api/cameras/' + currentCamera + '/status');
                const data = await res.json();
                
                document.getElementById('face-count').textContent = 'Known Faces: ' + data.known_faces;
                
                const recIndicator = document.getElementById('recording-indicator');
                if (data.recording) {
                    recIndicator.classList.add('active');
                    document.getElementById('btn-record').textContent = 'Stop Recording';
                } else {
                    recIndicator.classList.remove('active');
                    document.getElementById('btn-record').textContent = 'Start Recording';
                }
            } catch (e) {
                console.error(e);
            }
        }
        
        async function startCamera() {
            if (!currentCamera) return;
            
            try {
                await fetch('/api/cameras/' + currentCamera + '/start', {method: 'POST'});
                updateStatus();
            } catch (e) {
                alert('Error: ' + e);
            }
        }
        
        async function stopCamera() {
            if (!currentCamera) return;
            
            try {
                await fetch('/api/cameras/' + currentCamera + '/stop', {method: 'POST'});
                updateStatus();
            } catch (e) {
                alert('Error: ' + e);
            }
        }
        
        async function toggleRecording() {
            if (!currentCamera) return;
            
            try {
                const recIndicator = document.getElementById('recording-indicator');
                
                if (recIndicator.classList.contains('active')) {
                    await fetch('/api/cameras/' + currentCamera + '/record/stop', {method: 'POST'});
                } else {
                    await fetch('/api/cameras/' + currentCamera + '/record/start', {method: 'POST'});
                }
                
                updateStatus();
            } catch (e) {
                alert('Error: ' + e);
            }
        }
        
        // Load cameras on start
        loadCameras();
        
        // Show placeholder
        document.getElementById('no-camera').style.display = 'block';
        document.getElementById('video-stream').style.display = 'none';
    </script>
</body>
</html>'''

    with open(templates_dir / "monitor_index.html", "w") as f:
        f.write(html_content)


if __name__ == "__main__":
    create_monitor_templates()
    print("Starting HomeGuard Monitor Server...")
    print("Open http://localhost:5001 in your browser")
    app.run(host="0.0.0.0", port=5001, debug=True)
