# face_processor.py Design Document

## Overview
Face processor for face feature extraction and recognition using InsightFace library.

## Class: FaceInfo

Face information with embedding.

### Fields
- `name: str` - Person name
- `embedding: np.ndarray` - Face embedding vector
- `bbox: tuple[int, int, int, int]` - Bounding box
- `image: Optional[np.ndarray]` - Face image

## Class: FaceProcessor

Face processor for extraction and recognition using InsightFace.

### Constructor
```python
FaceProcessor(tolerance: float = 0.5)
```

**Parameters:**
- `tolerance` - Face matching tolerance (lower = more strict, default 0.5)

### Methods

| Method | Parameters | Return | Description |
|--------|-------------|--------|-------------|
| `initialize()` | - | `bool` | Initialize InsightFace |
| `extract_embedding()` | `frame: np.ndarray`, `bbox: tuple` | `np.ndarray` | Extract face embedding |
| `recognize()` | `frame: np.ndarray`, `faces: list` | `list[FaceInfo]` | Recognize faces |
| `compare_faces()` | `emb1: np.ndarray`, `emb2: np.ndarray` | `float` | Compare two embeddings |

### Usage

```python
from packages.detection.face_processor import FaceProcessor

processor = FaceProcessor(tolerance=0.5)
processor.initialize()

embedding = processor.extract_embedding(frame, bbox)
similarity = processor.compare_faces(emb1, emb2)
```

### Implementation Details

1. Uses InsightFace buffalo_sc model
2. Extracts 512-dimensional embedding vectors
3. Uses cosine similarity for face comparison
4. Supports CUDA and CPU execution providers
