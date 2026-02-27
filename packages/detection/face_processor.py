"""
Face Processor - Face feature extraction and recognition.
Uses InsightFace library for face detection and embedding.
"""

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np
from loguru import logger


@dataclass
class FaceInfo:
    """Face information with embedding."""
    name: str
    embedding: np.ndarray
    bbox: tuple[int, int, int, int]
    image: Optional[np.ndarray] = None


class FaceProcessor:
    """Face processor for extraction and recognition using InsightFace."""

    def __init__(self, tolerance: float = 0.5):
        """
        Initialize face processor.
        
        Args:
            tolerance: Face matching tolerance (lower = more strict, default 0.5)
        """
        self.tolerance = tolerance
        self._app = None
        self._initialized = False

    def initialize(self) -> bool:
        """Initialize InsightFace face recognition."""
        if self._initialized:
            return True
        
        try:
            from insightface.app import FaceAnalysis
            # Use buffalo_sc model - provides face detection and recognition
            self._app = FaceAnalysis(
                name='buffalo_sc',
                providers=['CUDAExecutionProvider', 'CPUExecutionProvider']
            )
            self._app.prepare(ctx_id=0, det_size=(640, 640))
            self._initialized = True
            logger.info("Face processor initialized with InsightFace (buffalo_sc)")
            return True
        except ImportError as e:
            logger.error(f"InsightFace not installed: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to initialize face processor: {e}")
            return False

    def detect_faces(self, frame: np.ndarray) -> list[dict]:
        """
        Detect faces in frame.
        
        Args:
            frame: Input image frame (BGR format)
            
        Returns:
            List of face dictionaries with bbox, landmarks, embedding
        """
        if not self._initialized:
            if not self.initialize():
                return []
        
        try:
            # InsightFace expects RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Detect faces and get embeddings
            faces = self._app.get(rgb_frame)
            
            results = []
            for face in faces:
                # bbox: [x1, y1, x2, y2]
                bbox = (int(face.bbox[0]), int(face.bbox[1]), 
                        int(face.bbox[2]), int(face.bbox[3]))
                
                # Embedding is 512-dimensional
                embedding = face.embedding
                
                results.append({
                    "bbox": bbox,
                    "embedding": embedding,
                    "landmarks": face.kps,
                    "confidence": face.det_score
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Face detection failed: {e}")
            return []

    def extract_face_embedding(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        """
        Extract embedding from a face image.
        
        Args:
            face_image: Face image (BGR format)
            
        Returns:
            512-dimensional face embedding or None
        """
        if not self._initialized:
            if not self.initialize():
                return None
        
        try:
            # Convert to RGB
            rgb_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
            
            # Get faces and embeddings
            faces = self._app.get(rgb_image)
            
            if faces:
                return faces[0].embedding
            
            return None
            
        except Exception as e:
            logger.error(f"Face embedding extraction failed: {e}")
            return None

    def compare_faces(
        self, 
        known_embeddings: list[np.ndarray], 
        unknown_embedding: np.ndarray
    ) -> list[bool]:
        """
        Compare unknown face to known faces using cosine similarity.
        
        Args:
            known_embeddings: List of known face embeddings
            unknown_embedding: Unknown face embedding to compare
            
        Returns:
            List of boolean matches
        """
        if not self._initialized:
            return [False] * len(known_embeddings)
        
        try:
            matches = []
            for known_emb in known_embeddings:
                # Compute cosine similarity
                similarity = self._compute_similarity(known_emb, unknown_embedding)
                # Convert similarity to match (1 = identical, 0 = opposite)
                # InsightFace uses cosine similarity, higher is more similar
                matches.append(similarity >= (1 - self.tolerance))
            return matches
            
        except Exception as e:
            logger.error(f"Face comparison failed: {e}")
            return [False] * len(known_embeddings)

    def _compute_similarity(self, emb1: np.ndarray, emb2: np.ndarray) -> float:
        """
        Compute cosine similarity between two embeddings.
        
        Args:
            emb1: First embedding
            emb2: Second embedding
            
        Returns:
            Cosine similarity score (-1 to 1)
        """
        # Normalize embeddings
        emb1_norm = emb1 / (np.linalg.norm(emb1) + 1e-8)
        emb2_norm = emb2 / (np.linalg.norm(emb2) + 1e-8)
        # Cosine similarity
        return np.dot(emb1_norm, emb2_norm)

    def compute_distance(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Compute Euclidean distance between two embeddings.
        
        Args:
            embedding1: First face embedding
            embedding2: Second face embedding
            
        Returns:
            Euclidean distance
        """
        return np.linalg.norm(embedding1 - embedding2)

    def find_best_match(
        self,
        unknown_embedding: np.ndarray,
        known_embeddings: list[np.ndarray],
        known_names: list[str]
    ) -> tuple[Optional[str], float]:
        """
        Find best matching name for unknown face using cosine similarity.
        
        Args:
            unknown_embedding: Unknown face embedding
            known_embeddings: List of known embeddings
            known_names: List of corresponding names
            
        Returns:
            Tuple of (matched_name, similarity) or (None, 0.0) if no match
        """
        if not known_embeddings or not unknown_embedding.any():
            return None, 0.0
        
        try:
            # Compute cosine similarities to all known faces
            similarities = [
                self._compute_similarity(unknown_embedding, known_emb)
                for known_emb in known_embeddings
            ]
            
            # Find maximum similarity
            max_idx = np.argmax(similarities)
            max_similarity = similarities[max_idx]
            
            # Check if within tolerance
            # Convert tolerance to similarity threshold
            threshold = 1 - self.tolerance
            if max_similarity >= threshold:
                return known_names[max_idx], max_similarity
            
            return None, max_similarity
            
        except Exception as e:
            logger.error(f"Best match search failed: {e}")
            return None, 0.0

    def extract_face_from_bbox(
        self, 
        frame: np.ndarray, 
        bbox: tuple[int, int, int, int]
    ) -> Optional[np.ndarray]:
        """
        Extract face image from bounding box.
        
        Args:
            frame: Source frame
            bbox: Bounding box (x1, y1, x2, y2)
            
        Returns:
            Face image or None
        """
        x1, y1, x2, y2 = bbox
        
        if x1 < 0 or y1 < 0 or x2 > frame.shape[1] or y2 > frame.shape[0]:
            return None
        
        return frame[y1:y2, x1:x2].copy()

    def draw_face_box(
        self,
        frame: np.ndarray,
        bbox: tuple[int, int, int, int],
        name: str = "Unknown",
        color: tuple[int, int, int] = (0, 255, 0),
        thickness: int = 2
    ) -> np.ndarray:
        """
        Draw face bounding box with name.
        
        Args:
            frame: Source frame
            bbox: Bounding box (x1, y1, x2, y2)
            name: Name to display
            color: Box color (BGR)
            thickness: Line thickness
            
        Returns:
            Frame with drawn box
        """
        x1, y1, x2, y2 = bbox
        
        # Draw rectangle
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
        
        # Draw label background
        label_size, _ = cv2.getTextSize(
            name, 
            cv2.FONT_HERSHEY_SIMPLEX, 
            0.6, 
            1
        )
        
        label_y = max(y1 - 10, label_size[1])
        
        cv2.rectangle(
            frame,
            (x1, label_y - label_size[1] - 5),
            (x1 + label_size[0] + 10, label_y + 5),
            color,
            -1
        )
        
        # Draw label text
        cv2.putText(
            frame,
            name,
            (x1 + 5, label_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1,
            cv2.LINE_AA
        )
        
        return frame
