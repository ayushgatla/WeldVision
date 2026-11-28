import numpy as np
from typing import List, Dict, Any

class DefectTracker:
    """
    Temporal Defect Tracker across sequential video frames.
    Implements IoU spatial matching to maintain persistent defect identities (IDs)
    and eliminate duplicate counting across consecutive frames.
    """

    def __init__(self, iou_threshold: float = 0.35, max_age_frames: int = 15, min_hits: int = 3):
        self.iou_threshold = iou_threshold
        self.max_age_frames = max_age_frames
        self.min_hits = min_hits
        self.next_track_id = 1
        self.active_tracks: List[Dict[str, Any]] = []
        self.total_unique_defects = 0
        self.defect_counts_by_category: Dict[str, int] = {}

    def update(self, detections: List[Dict[str, Any]], frame_idx: int) -> List[Dict[str, Any]]:
        """
        Updates tracked defect trajectories with current frame detections.
        Returns active tracked defects with persistent IDs.
        """
        matched_tracks = set()
        matched_dets = set()

        # Compute IoU matrix between existing active tracks and incoming detections
        if self.active_tracks and detections:
            iou_matrix = np.zeros((len(self.active_tracks), len(detections)), dtype=np.float32)
            for t_idx, track in enumerate(self.active_tracks):
                for d_idx, det in enumerate(detections):
                    iou_matrix[t_idx, d_idx] = self._compute_iou(track["bbox"], det["pixel_box"])

            # Greedy bipartite matching
            while True:
                max_val = np.max(iou_matrix)
                if max_val < self.iou_threshold:
                    break
                t_idx, d_idx = np.unravel_index(np.argmax(iou_matrix), iou_matrix.shape)
                if t_idx not in matched_tracks and d_idx not in matched_dets:
                    matched_tracks.add(t_idx)
                    matched_dets.add(d_idx)
                    # Update matched track
                    self.active_tracks[t_idx]["bbox"] = detections[d_idx]["pixel_box"]
                    self.active_tracks[t_idx]["confidence"] = detections[d_idx]["confidence"]
                    self.active_tracks[t_idx]["hits"] += 1
                    self.active_tracks[t_idx]["last_seen"] = frame_idx
                iou_matrix[t_idx, :] = -1.0
                iou_matrix[:, d_idx] = -1.0

        # Create new tracks for unmatched detections
        for d_idx, det in enumerate(detections):
            if d_idx not in matched_dets:
                cat = det["category"]
                new_track = {
                    "id": self.next_track_id,
                    "category": cat,
                    "confidence": det["confidence"],
                    "severity": det["severity"],
                    "bbox": det["pixel_box"],
                    "first_seen": frame_idx,
                    "last_seen": frame_idx,
                    "hits": 1
                }
                self.active_tracks.append(new_track)
                self.next_track_id += 1
                self.total_unique_defects += 1
                self.defect_counts_by_category[cat] = self.defect_counts_by_category.get(cat, 0) + 1

        # Age and prune tracks that haven't been observed recently
        retained = []
        for track in self.active_tracks:
            age = frame_idx - track["last_seen"]
            if age <= self.max_age_frames:
                retained.append(track)
        self.active_tracks = retained

        # Format output records
        tracked_results = []
        for track in self.active_tracks:
            tracked_results.append({
                "track_id": track["id"],
                "category": track["category"],
                "confidence": track["confidence"],
                "severity": track["severity"],
                "bbox": track["bbox"],
                "hits": track["hits"]
            })
        return tracked_results

    def get_summary(self) -> Dict[str, Any]:
        return {
            "total_unique_defects": self.total_unique_defects,
            "category_breakdown": self.defect_counts_by_category,
            "active_tracks_count": len(self.active_tracks)
        }

    def _compute_iou(self, boxA, boxB) -> float:
        xA = max(boxA[0], boxB[0])
        yA = max(boxA[1], boxB[1])
        xB = min(boxA[2], boxB[2])
        yB = min(boxA[3], boxB[3])

        inter_w = max(0, xB - xA)
        inter_h = max(0, yB - yA)
        inter_area = inter_w * inter_h

        boxA_area = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
        boxB_area = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])

        union_area = float(boxA_area + boxB_area - inter_area)
        return inter_area / (union_area + 1e-6)
