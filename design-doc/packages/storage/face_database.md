# face_database.py Design Document

## Overview
SQLite database for storing face embeddings and metadata.

## Class: FaceRecord

Face record in database.

### Fields
- `id: int` - Record ID
- `name: str` - Person name
- `embedding: np.ndarray` - Face embedding vector
- `created_at: str` - Creation timestamp
- `updated_at: str` - Update timestamp
- `image_path: Optional[str]` - Path to face image
- `camera_id: Optional[str]` - Source camera ID
- `notes: Optional[str]` - Additional notes

## Class: FaceDatabase

SQLite database for face recognition.

### Constructor
```python
FaceDatabase(db_path: str = "data/faces.db")
```

**Parameters:**
- `db_path` - Path to SQLite database file

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `add_face()` | `name`, `embedding`, `image_path`, `camera_id` | `int` | Add face to database |
| `find_similar()` | `embedding`, `threshold`, `limit` | `list[FaceRecord]` | Find similar faces |
| `get_face()` | `face_id: int` | `FaceRecord` | Get face by ID |
| `get_all_faces()` | - | `list[FaceRecord]` | Get all faces |
| `update_face()` | `face_id: int`, `**kwargs` | `bool` | Update face record |
| `delete_face()` | `face_id: int` | `bool` | Delete face record |
| `search_by_name()` | `name: str` | `list[FaceRecord]` | Search by name |

### Database Schema

```sql
CREATE TABLE faces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    embedding BLOB NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    image_path TEXT,
    camera_id TEXT,
    notes TEXT
);

CREATE INDEX idx_faces_name ON faces(name);
```

### Usage

```python
from packages.storage.face_database import FaceDatabase

db = FaceDatabase("data/faces.db")

# Add face
face_id = db.add_face(
    name="John Doe",
    embedding=embedding_vector,
    image_path="/path/to/image.jpg",
    camera_id="camera_001"
)

# Find similar
matches = db.find_similar(embedding, threshold=0.5, limit=5)
for face in matches:
    print(f"Found: {face.name} (distance: {face.distance})")
```

### Similarity Search

Uses cosine similarity between embedding vectors:
```
similarity = dot(a, b) / (||a|| * ||b||)
```

Lower distance = more similar (0 = exact match)
