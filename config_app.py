"""
Face Registration Configuration App (Flask Web UI).
Allows users to:
1. Configure IP Camera settings (ONVIF, PTZ)
2. Register faces by capturing from camera
3. Manage face database
"""

import base64
import os
import sys
import threading
from pathlib import Path

import cv2
import numpy as np
import yaml
from flask import Flask, jsonify, render_template, request

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from packages.camera.camera_manager import CameraConnection
from packages.config.config_manager import (
    CameraConfig,
    ConfigManager,
)
from packages.detection.face_processor import FaceProcessor
from packages.storage.face_database import FaceDatabase

app = Flask(__name__)
app.config["SECRET_KEY"] = "homeguard-face-config-secret"

# Global state
_config_manager = None
_face_database = None
_face_processor = None
_camera_connection = None
_current_frame = None
_frame_lock = threading.Lock()


def get_face_processor() -> FaceProcessor:
    """Get face processor singleton."""
    global _face_processor
    if _face_processor is None:
        _face_processor = FaceProcessor()
        _face_processor.initialize()
    return _face_processor


def get_face_database() -> FaceDatabase:
    """Get face database singleton."""
    global _face_database
    if _face_database is None:
        _face_database = FaceDatabase()
    return _face_database


def get_config_manager():
    """Get config manager."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


def connect_camera(ip: str, port: int, username: str, password: str) -> bool:
    """Connect to camera."""
    global _camera_connection

    try:
        config = CameraConfig(
            id="temp",
            name="Temp Camera",
            ip=ip,
            port=port,
            username=username,
            password=password
        )

        _camera_connection = CameraConnection(config)

        if _camera_connection.connect():
            return True
        return False

    except Exception as e:
        print(f"Failed to connect camera: {e}")
        return False


def capture_frame_from_camera():
    """Capture frame from connected camera."""
    global _current_frame

    if _camera_connection is None or not _camera_connection.is_active:
        return None

    try:
        snapshot = _camera_connection.onvif_client.get_snapshot()
        if snapshot is not None:
            with _frame_lock:
                _current_frame = snapshot.copy()
        return snapshot
    except Exception as e:
        print(f"Failed to capture frame: {e}")
        return None


@app.route("/")
def index():
    """Main page."""
    return render_template("config_index.html")


@app.route("/api/cameras", methods=["GET"])
def get_cameras():
    """Get list of configured cameras."""
    try:
        config_manager = get_config_manager()
        config = config_manager.get_config()

        cameras = []
        for cam in config.cameras:
            cameras.append({
                "id": cam.id,
                "name": cam.name,
                "ip": cam.ip,
                "port": cam.port,
                "onvif_enabled": cam.onvif.enabled,
                "ptz_enabled": cam.onvif.ptz
            })

        return jsonify({"cameras": cameras})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cameras", methods=["POST"])
def add_camera():
    """Add new camera configuration."""
    try:
        data = request.json

        required = ["id", "name", "ip", "port", "username", "password"]
        for field in required:
            if field not in data:
                return jsonify({"error": f"Missing required field: {field}"}), 400

        config_manager = get_config_manager()

        try:
            config = config_manager.get_config()
        except:
            from packages.config.config_manager import AppConfig
            config = AppConfig()

        from packages.config.config_manager import (
            DetectionConfig,
            FaceCaptureConfig,
            ONVIFConfig,
            PollingConfig,
            RecordingConfig,
        )

        new_camera = CameraConfig(
            id=data["id"],
            name=data["name"],
            ip=data["ip"],
            port=int(data["port"]),
            username=data["username"],
            password=data["password"],
            onvif=ONVIFConfig(
                enabled=data.get("onvif_enabled", True),
                profile_s=data.get("profile_s", True),
                ptz=data.get("ptz_enabled", False),
                event_subscription=data.get("event_subscription", True)
            ),
            polling=PollingConfig(
                enabled=data.get("polling_enabled", False),
                fps=data.get("fps", 5),
                motion_threshold=data.get("motion_threshold", 30)
            ),
            detection=DetectionConfig(),
            recording=RecordingConfig(),
            face_capture=FaceCaptureConfig()
        )

        config.cameras.append(new_camera)

        config_path = os.environ.get("HOMEGUARD_CONFIG", "/workspace/homeguard/config.yaml")

        config_data = {
            "system": {"log_level": "INFO", "log_file": "/var/log/homeguard/homeguard.log"},
            "global": {"max_concurrent_cameras": 4, "temp_dir": "/tmp/homeguard", "cleanup_days": 30},
            "cameras": []
        }

        for cam in config.cameras:
            cam_data = {
                "id": cam.id,
                "name": cam.name,
                "ip": cam.ip,
                "port": cam.port,
                "username": cam.username,
                "password": cam.password,
                "onvif": {
                    "enabled": cam.onvif.enabled,
                    "profile_s": cam.onvif.profile_s,
                    "ptz": cam.onvif.ptz,
                    "event_subscription": cam.onvif.event_subscription
                },
                "polling": {
                    "enabled": cam.polling.enabled,
                    "fps": cam.polling.fps,
                    "motion_threshold": cam.polling.motion_threshold
                },
                "detection": {
                    "person_confidence": cam.detection.person_confidence,
                    "face_confidence": cam.detection.face_confidence,
                    "min_face_size": cam.detection.min_face_size
                },
                "recording": {
                    "enabled": cam.recording.enabled,
                    "pre_buffer": cam.recording.pre_buffer,
                    "post_buffer": cam.recording.post_buffer,
                    "output_dir": cam.recording.output_dir
                },
                "face_capture": {
                    "enabled": cam.face_capture.enabled,
                    "output_dir": cam.face_capture.output_dir,
                    "save_original": cam.face_capture.save_original
                }
            }
            config_data["cameras"].append(cam_data)

        with open(config_path, "w") as f:
            yaml.dump(config_data, f, default_flow_style=False)

        return jsonify({"success": True, "camera_id": data["id"]})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/cameras/<camera_id>", methods=["DELETE"])
def delete_camera(camera_id: str):
    """Delete camera configuration."""
    try:
        config_path = os.environ.get("HOMEGUARD_CONFIG", "/workspace/homeguard/config.yaml")

        with open(config_path, "r") as f:
            config_data = yaml.safe_load(f)

        config_data["cameras"] = [
            cam for cam in config_data.get("cameras", [])
            if cam["id"] != camera_id
        ]

        with open(config_path, "w") as f:
            yaml.dump(config_data, f, default_flow_style=False)

        return jsonify({"success": True})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/camera/test", methods=["POST"])
def test_camera():
    """Test camera connection."""
    try:
        data = request.json

        ip = data.get("ip")
        port = int(data.get("port", 8080))
        username = data.get("username", "admin")
        password = data.get("password", "admin")

        if connect_camera(ip, port, username, password):
            return jsonify({"success": True, "message": "Camera connected successfully"})
        else:
            return jsonify({"success": False, "message": "Failed to connect to camera"})

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/camera/snapshot", methods=["GET"])
def get_snapshot():
    """Get current camera snapshot."""
    try:
        frame = capture_frame_from_camera()

        if frame is None:
            return jsonify({"error": "No camera connected or failed to capture"}), 400

        _, buffer = cv2.imencode(".jpg", frame)
        img_base64 = base64.b64encode(buffer).decode()

        return jsonify({
            "image": f"data:image/jpeg;base64,{img_base64}",
            "width": frame.shape[1],
            "height": frame.shape[0]
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/faces", methods=["GET"])
def get_faces():
    """Get all registered faces."""
    try:
        db = get_face_database()
        faces = db.get_all_faces()

        face_list = []
        for face in faces:
            face_list.append({
                "id": face.id,
                "name": face.name,
                "created_at": face.created_at,
                "updated_at": face.updated_at,
                "notes": face.notes
            })

        return jsonify({"faces": face_list})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/faces/register", methods=["POST"])
def register_face():
    """Register a new face."""
    try:
        data = request.json
        name = data.get("name", "").strip()

        if not name:
            return jsonify({"error": "Name is required"}), 400

        frame = capture_frame_from_camera()

        if frame is None:
            return jsonify({"error": "No camera connected or failed to capture"}), 400

        processor = get_face_processor()
        face_results = processor.detect_faces(frame)

        if not face_results:
            return jsonify({"error": "No face detected in the image"}), 400

        face_data = face_results[0]
        embedding = face_data["embedding"]
        bbox = face_data["bbox"]

        face_image = processor.extract_face_from_bbox(frame, bbox)

        if face_image is None:
            return jsonify({"error": "Failed to extract face image"}), 400

        faces_dir = Path("data/faces")
        faces_dir.mkdir(parents=True, exist_ok=True)

        import time
        timestamp = int(time.time())
        image_path = str(faces_dir / f"{name}_{timestamp}.jpg")
        cv2.imwrite(image_path, face_image)

        db = get_face_database()
        face_id = db.add_face(
            name=name,
            embedding=embedding,
            image_path=image_path,
            camera_id="config"
        )

        if face_id:
            return jsonify({
                "success": True,
                "face_id": face_id,
                "name": name,
                "message": f"Face registered successfully for {name}"
            })
        else:
            return jsonify({"error": "Failed to save face to database"}), 500

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/faces/<int:face_id>", methods=["DELETE"])
def delete_face(face_id: int):
    """Delete a face."""
    try:
        db = get_face_database()

        face = db.get_face_by_id(face_id)

        if face and face.image_path and os.path.exists(face.image_path):
            os.remove(face.image_path)

        if db.delete_face(face_id):
            return jsonify({"success": True})
        else:
            return jsonify({"error": "Face not found"}), 404

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Get database statistics."""
    try:
        db = get_face_database()

        return jsonify({
            "total_faces": db.get_face_count(),
            "unique_names": db.get_unique_names()
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


def create_templates():
    """Create HTML template file."""
    templates_dir = Path("templates")
    templates_dir.mkdir(exist_ok=True)

    html_content = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HomeGuard - Face Configuration</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        h1 { color: #333; margin-bottom: 20px; }
        
        .tabs { display: flex; gap: 10px; margin-bottom: 20px; border-bottom: 2px solid #ddd; }
        .tab { padding: 12px 24px; cursor: pointer; border: none; background: none; font-size: 16px; color: #666; border-bottom: 2px solid transparent; margin-bottom: -2px; }
        .tab.active { color: #007bff; border-bottom-color: #007bff; }
        
        .card { background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .card h2 { margin-bottom: 15px; color: #333; font-size: 18px; }
        
        .form-group { margin-bottom: 15px; }
        .form-group label { display: block; margin-bottom: 5px; color: #555; font-weight: 500; }
        .form-group input, .form-group select { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 4px; font-size: 14px; }
        .form-group input:focus { outline: none; border-color: #007bff; }
        
        .btn { padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; font-size: 14px; }
        .btn-primary { background: #007bff; color: white; }
        .btn-primary:hover { background: #0056b3; }
        .btn-danger { background: #dc3545; color: white; }
        .btn-danger:hover { background: #c82333; }
        .btn-success { background: #28a745; color: white; }
        .btn-success:hover { background: #218838; }
        
        .row { display: flex; gap: 20px; }
        .col { flex: 1; }
        
        #camera-preview { width: 100%; max-width: 640px; background: #000; border-radius: 4px; min-height: 360px; object-fit: cover; }
        
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #f8f9fa; font-weight: 600; }
        
        .alert { padding: 12px 20px; border-radius: 4px; margin-bottom: 15px; }
        .alert-success { background: #d4edda; color: #155724; }
        .alert-error { background: #f8d7da; color: #721c24; }
        
        .stats { display: flex; gap: 20px; margin-bottom: 20px; }
        .stat-box { flex: 1; background: #007bff; color: white; padding: 20px; border-radius: 8px; text-align: center; }
        .stat-box .number { font-size: 32px; font-weight: bold; }
        .stat-box .label { font-size: 14px; opacity: 0.9; }
        
        .checkbox-group { display: flex; gap: 15px; flex-wrap: wrap; }
        .checkbox-group label { display: flex; align-items: center; gap: 5px; font-weight: normal; }
        
        .db-stats { display: flex; gap: 30px; justify-content: center; padding: 20px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>HomeGuard - Face & Camera Configuration</h1>
        
        <div class="tabs">
            <button class="tab active" data-tab="cameras">Camera Management</button>
            <button class="tab" data-tab="faces">Face Registration</button>
            <button class="tab" data-tab="database">Face Database</button>
        </div>
        
        <!-- Camera Management Tab -->
        <div id="tab-cameras" class="tab-content">
            <div class="card">
                <h2>Add New Camera</h2>
                <div class="row">
                    <div class="col">
                        <div class="form-group">
                            <label>Camera ID</label>
                            <input type="text" id="cam-id" placeholder="e.g., camera_001">
                        </div>
                        <div class="form-group">
                            <label>Camera Name</label>
                            <input type="text" id="cam-name" placeholder="e.g., Front Door">
                        </div>
                        <div class="form-group">
                            <label>IP Address</label>
                            <input type="text" id="cam-ip" placeholder="e.g., 192.168.1.100">
                        </div>
                        <div class="form-group">
                            <label>Port</label>
                            <input type="number" id="cam-port" value="8080">
                        </div>
                    </div>
                    <div class="col">
                        <div class="form-group">
                            <label>Username</label>
                            <input type="text" id="cam-username" value="admin">
                        </div>
                        <div class="form-group">
                            <label>Password</label>
                            <input type="password" id="cam-password" value="admin">
                        </div>
                        <div class="form-group">
                            <label>Configuration</label>
                            <div class="checkbox-group">
                                <label><input type="checkbox" id="cam-onvif" checked> ONVIF</label>
                                <label><input type="checkbox" id="cam-ptz"> PTZ</label>
                                <label><input type="checkbox" id="cam-profile-s" checked> Profile S</label>
                            </div>
                        </div>
                    </div>
                </div>
                <button class="btn btn-primary" onclick="testCamera()">Test Connection</button>
                <button class="btn btn-success" onclick="addCamera()">Add Camera</button>
                <div id="camera-msg"></div>
            </div>
            
            <div class="card">
                <h2>Configured Cameras</h2>
                <table id="cameras-table">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Name</th>
                            <th>IP</th>
                            <th>Port</th>
                            <th>ONVIF</th>
                            <th>PTZ</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody></tbody>
                </table>
            </div>
        </div>
        
        <!-- Face Registration Tab -->
        <div id="tab-faces" class="tab-content" style="display: none;">
            <div class="card">
                <h2>Register New Face</h2>
                <div class="row">
                    <div class="col">
                        <div class="form-group">
                            <label>Camera Connection</label>
                            <select id="face-camera">
                                <option value="">Select camera...</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Person Name</label>
                            <input type="text" id="person-name" placeholder="Enter person name">
                        </div>
                        <button class="btn btn-primary" onclick="connectCamera()">Connect Camera</button>
                        <button class="btn btn-success" onclick="captureAndRegister()">Capture & Register</button>
                        <div id="register-msg"></div>
                    </div>
                    <div class="col">
                        <img id="camera-preview" alt="Camera Preview">
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Face Database Tab -->
        <div id="tab-database" class="tab-content" style="display: none;">
            <div class="card">
                <h2>Database Statistics</h2>
                <div class="db-stats">
                    <div class="stat-box">
                        <div class="number" id="stat-total">0</div>
                        <div class="label">Total Faces</div>
                    </div>
                    <div class="stat-box">
                        <div class="number" id="stat-names">0</div>
                        <div class="label">Unique People</div>
                    </div>
                </div>
            </div>
            
            <div class="card">
                <h2>Registered Faces</h2>
                <table id="faces-table">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Name</th>
                            <th>Created</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody></tbody>
                </table>
            </div>
        </div>
    </div>
    
    <script>
        // Tab switching
        document.querySelectorAll('.tab').forEach(tab => {
            tab.addEventListener('click', () => {
                document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
                document.querySelectorAll('.tab-content').forEach(c => c.style.display = 'none');
                tab.classList.add('active');
                document.getElementById('tab-' + tab.dataset.tab).style.display = 'block';
                
                if (tab.dataset.tab === 'cameras') loadCameras();
                if (tab.dataset.tab === 'database') loadFaces();
            });
        });
        
        async function testCamera() {
            const msg = document.getElementById('camera-msg');
            msg.innerHTML = '<div class="alert">Testing connection...</div>';
            
            try {
                const res = await fetch('/api/camera/test', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        ip: document.getElementById('cam-ip').value,
                        port: document.getElementById('cam-port').value,
                        username: document.getElementById('cam-username').value,
                        password: document.getElementById('cam-password').value
                    })
                });
                const data = await res.json();
                
                if (data.success) {
                    msg.innerHTML = '<div class="alert alert-success">' + data.message + '</div>';
                } else {
                    msg.innerHTML = '<div class="alert alert-error">' + data.message + '</div>';
                }
            } catch (e) {
                msg.innerHTML = '<div class="alert alert-error">Error: ' + e + '</div>';
            }
        }
        
        async function addCamera() {
            const msg = document.getElementById('camera-msg');
            
            try {
                const res = await fetch('/api/cameras', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        id: document.getElementById('cam-id').value,
                        name: document.getElementById('cam-name').value,
                        ip: document.getElementById('cam-ip').value,
                        port: document.getElementById('cam-port').value,
                        username: document.getElementById('cam-username').value,
                        password: document.getElementById('cam-password').value,
                        onvif_enabled: document.getElementById('cam-onvif').checked,
                        ptz_enabled: document.getElementById('cam-ptz').checked,
                        profile_s: document.getElementById('cam-profile-s').checked
                    })
                });
                const data = await res.json();
                
                if (data.success) {
                    msg.innerHTML = '<div class="alert alert-success">Camera added successfully!</div>';
                    loadCameras();
                } else {
                    msg.innerHTML = '<div class="alert alert-error">' + data.error + '</div>';
                }
            } catch (e) {
                msg.innerHTML = '<div class="alert alert-error">Error: ' + e + '</div>';
            }
        }
        
        async function loadCameras() {
            try {
                const res = await fetch('/api/cameras');
                const data = await res.json();
                
                const tbody = document.querySelector('#cameras-table tbody');
                tbody.innerHTML = '';
                
                // Update dropdown
                const select = document.getElementById('face-camera');
                select.innerHTML = '<option value="">Select camera...</option>';
                
                data.cameras.forEach(cam => {
                    tbody.innerHTML += '<tr>' +
                        '<td>' + cam.id + '</td>' +
                        '<td>' + cam.name + '</td>' +
                        '<td>' + cam.ip + '</td>' +
                        '<td>' + cam.port + '</td>' +
                        '<td>' + (cam.onvif_enabled ? 'Yes' : 'No') + '</td>' +
                        '<td>' + (cam.ptz_enabled ? 'Yes' : 'No') + '</td>' +
                        '<td><button class="btn btn-danger" onclick="deleteCamera(\'' + cam.id + '\')">Delete</button></td>' +
                    '</tr>';
                    
                    select.innerHTML += '<option value="' + cam.ip + ':' + cam.port + '">' + cam.name + '</option>';
                });
            } catch (e) {
                console.error(e);
            }
        }
        
        async function deleteCamera(id) {
            if (!confirm('Delete this camera?')) return;
            
            try {
                await fetch('/api/cameras/' + id, {method: 'DELETE'});
                loadCameras();
            } catch (e) {
                alert('Error: ' + e);
            }
        }
        
        async function connectCamera() {
            const msg = document.getElementById('register-msg');
            const cam = document.getElementById('face-camera').value;
            
            if (!cam) {
                msg.innerHTML = '<div class="alert alert-error">Please select a camera</div>';
                return;
            }
            
            const [ip, port] = cam.split(':');
            
            try {
                const res = await fetch('/api/camera/test', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        ip: ip,
                        port: parseInt(port),
                        username: 'admin',
                        password: 'admin'
                    })
                });
                const data = await res.json();
                
                if (data.success) {
                    msg.innerHTML = '<div class="alert alert-success">Connected! Click "Capture & Register" to register a face.</div>';
                    loadSnapshot();
                } else {
                    msg.innerHTML = '<div class="alert alert-error">' + data.message + '</div>';
                }
            } catch (e) {
                msg.innerHTML = '<div class="alert alert-error">Error: ' + e + '</div>';
            }
        }
        
        async function loadSnapshot() {
            try {
                const res = await fetch('/api/camera/snapshot');
                const data = await res.json();
                
                if (data.image) {
                    document.getElementById('camera-preview').src = data.image;
                }
            } catch (e) {
                console.error(e);
            }
        }
        
        async function captureAndRegister() {
            const name = document.getElementById('person-name').value.trim();
            const msg = document.getElementById('register-msg');
            
            if (!name) {
                msg.innerHTML = '<div class="alert alert-error">Please enter a name</div>';
                return;
            }
            
            try {
                const res = await fetch('/api/faces/register', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({name: name})
                });
                const data = await res.json();
                
                if (data.success) {
                    msg.innerHTML = '<div class="alert alert-success">' + data.message + '</div>';
                    document.getElementById('person-name').value = '';
                } else {
                    msg.innerHTML = '<div class="alert alert-error">' + data.error + '</div>';
                }
            } catch (e) {
                msg.innerHTML = '<div class="alert alert-error">Error: ' + e + '</div>';
            }
        }
        
        async function loadFaces() {
            try {
                // Load stats
                const statsRes = await fetch('/api/stats');
                const stats = await statsRes.json();
                document.getElementById('stat-total').textContent = stats.total_faces;
                document.getElementById('stat-names').textContent = stats.unique_names.length;
                
                // Load faces
                const res = await fetch('/api/faces');
                const data = await res.json();
                
                const tbody = document.querySelector('#faces-table tbody');
                tbody.innerHTML = '';
                
                data.faces.forEach(face => {
                    tbody.innerHTML += '<tr>' +
                        '<td>' + face.id + '</td>' +
                        '<td>' + face.name + '</td>' +
                        '<td>' + new Date(face.created_at).toLocaleString() + '</td>' +
                        '<td><button class="btn btn-danger" onclick="deleteFace(' + face.id + ')">Delete</button></td>' +
                    '</tr>';
                });
            } catch (e) {
                console.error(e);
            }
        }
        
        async function deleteFace(id) {
            if (!confirm('Delete this face?')) return;
            
            try {
                await fetch('/api/faces/' + id, {method: 'DELETE'});
                loadFaces();
            } catch (e) {
                alert('Error: ' + e);
            }
        }
        
        // Initial load
        loadCameras();
    </script>
</body>
</html>'''

    with open(templates_dir / "config_index.html", "w") as f:
        f.write(html_content)


if __name__ == "__main__":
    create_templates()
    print("Starting HomeGuard Configuration Server...")
    print("Open http://localhost:5000 in your browser")
    app.run(host="0.0.0.0", port=5000, debug=True)
