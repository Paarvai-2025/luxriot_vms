import cv2
import numpy as np
from ultralytics import YOLO
import os
from typing import List, Dict, Tuple

class VehicleDetector:
    def __init__(self, model_path: str = None, conf_threshold: float = 0.25):
        if model_path is None:
            BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            config_path = os.path.join(BASE_DIR, "config", "models.yml")
            import yaml
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            model_path = os.path.join(BASE_DIR, config.get("human_model_path", "models/yolov8n.pt"))
        
        self.model = YOLO(model_path)
        self.conf_threshold = conf_threshold
        # YOLO COCO class IDs for vehicles: car=2, motorcycle=3, bus=5, truck=7
        self.vehicle_class_ids = [2, 3, 5, 7]
    
    def detect(self, frame: np.ndarray) -> List[Dict]:
        results = self.model(frame, conf=self.conf_threshold, classes=self.vehicle_class_ids, verbose=False)
        
        detections = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                confidence = float(box.conf[0].cpu().numpy())
                class_id = int(box.cls[0].cpu().numpy())
                
                # Map class ID to vehicle type name
                vehicle_type = self._get_vehicle_type(class_id)
                
                detections.append({
                    "bbox": (int(x1), int(y1), int(x2), int(y2)),
                    "confidence": confidence,
                    "class_id": class_id,
                    "vehicle_type": vehicle_type
                })
        
        return detections
    
    def _get_vehicle_type(self, class_id: int) -> str:
        vehicle_type_map = {
            2: "car",
            3: "motorcycle",
            5: "bus",
            7: "truck"
        }
        return vehicle_type_map.get(class_id, "vehicle")

