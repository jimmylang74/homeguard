"""
Target Tracking - handles object tracking across frames.
"""

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from loguru import logger

from packages.detection.yolo_detector import Detection


@dataclass
class Tracklet:
    """Object tracklet for tracking across frames."""
    detection: Detection
    track_id: int
    age: int = 0
    hits: int = 1
    miss_count: int = 0


class TargetTracker:
    """Simple IoU-based target tracker."""

    def __init__(self, iou_threshold: float = 0.3, max_age: int = 30):
        self.iou_threshold = iou_threshold
        self.max_age = max_age
        self.tracklets: list[Tracklet] = []
        self.next_track_id = 0

    def update(self, detections: list[Detection]) -> list[Tracklet]:
        """Update tracklets with new detections.
        
        Args:
            detections: New detections from current frame
            
        Returns:
            List of active tracklets
        """
        if not self.tracklets and not detections:
            return []
        
        if not self.tracklets:
            for det in detections:
                tracklet = Tracklet(
                    detection=det,
                    track_id=self.next_track_id
                )
                self.tracklets.append(tracklet)
                self.next_track_id += 1
            return self.tracklets
        
        if not detections:
            self._age_tracklets()
            return [t for t in self.tracklets if t.miss_count <= 3]
        
        matched, unmatched_dets, unmatched_tracks = self._match(detections)
        
        for det_idx, track_idx in matched:
            self.tracklets[track_idx].detection = detections[det_idx]
            self.tracklets[track_idx].hits += 1
            self.tracklets[track_idx].miss_count = 0
            self.tracklets[track_idx].age += 1
        
        for det_idx in unmatched_dets:
            tracklet = Tracklet(
                detection=detections[det_idx],
                track_id=self.next_track_id
            )
            self.tracklets.append(tracklet)
            self.next_track_id += 1
        
        for track_idx in sorted(unmatched_tracks, reverse=True):
            self.tracklets[track_idx].miss_count += 1
            self.tracklets[track_idx].age += 1
        
        self.tracklets = [t for t in self.tracklets if t.miss_count <= 3]
        
        return self.tracklets

    def _match(self, detections: list[Detection]):
        """Match detections to tracklets using IoU."""
        iou_matrix = np.zeros((len(detections), len(self.tracklets)))
        
        for d, det in enumerate(detections):
            for t, tracklet in enumerate(self.tracklets):
                iou_matrix[d, t] = self._compute_iou(det.bbox, tracklet.detection.bbox)
        
        matched = []
        used_dets = set()
        used_tracks = set()
        
        for _ in range(min(len(detections), len(self.tracklets))):
            max_iou = 0
            max_pos = None
            
            for d in range(len(detections)):
                for t in range(len(self.tracklets)):
                    if d not in used_dets and t not in used_tracks:
                        if iou_matrix[d, t] > max_iou:
                            max_iou = iou_matrix[d, t]
                            max_pos = (d, t)
            
            if max_pos and max_iou >= self.iou_threshold:
                matched.append(max_pos)
                used_dets.add(max_pos[0])
                used_tracks.add(max_pos[1])
            else:
                break
        
        unmatched_dets = [d for d in range(len(detections)) if d not in used_dets]
        unmatched_tracks = [t for t in range(len(self.tracklets)) if t not in used_tracks]
        
        return matched, unmatched_dets, unmatched_tracks

    def _compute_iou(self, box1: tuple, box2: tuple) -> float:
        """Compute IoU between two boxes."""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2
        
        xi1 = max(x1_1, x1_2)
        yi1 = max(y1_1, y1_2)
        xi2 = min(x2_1, x2_2)
        yi2 = min(y2_1, y2_2)
        
        inter_area = max(0, xi2 - xi1) * max(0, yi2 - yi1)
        
        box1_area = (x2_1 - x1_1) * (y2_1 - y1_1)
        box2_area = (x2_2 - x1_2) * (y2_2 - y1_2)
        
        union_area = box1_area + box2_area - inter_area
        
        if union_area == 0:
            return 0.0
        
        return inter_area / union_area

    def _age_tracklets(self) -> None:
        """Age all tracklets."""
        for tracklet in self.tracklets:
            tracklet.miss_count += 1
            tracklet.age += 1

    def get_active_tracklets(self) -> list[Tracklet]:
        """Get currently active tracklets."""
        return [t for t in self.tracklets if t.miss_count <= 3]

    def reset(self) -> None:
        """Reset tracker state."""
        self.tracklets.clear()
        self.next_track_id = 0
