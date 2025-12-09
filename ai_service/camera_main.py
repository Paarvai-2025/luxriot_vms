import cv2
import numpy as np
import os
import threading
import time
import logging
import csv
from datetime import datetime

# Face related imports
from ai_service.core.face_detection.video_stream import VideoStream
from ai_service.core.face_detection.face_recognition import FaceRecognizer
from ai_service.core.face_detection.gender_classifier import GenderClassifier
from ai_service.core.identity_manager import IdentityManager

# Human related imports
from ai_service.core.human_detection.human_detector import HumanDetector
from ai_service.core.human_detection.human_tracker import HumanTracker
from ai_service.kafka.producer import EventProducer

# Vehicle related imports
from ai_service.core.vehicle_detection.vehicle_detector import VehicleDetector

# Obstruction detection imports
from ai_service.core.support_ware.camera_obstruction import CameraObstructionDetector

# Config related imports
from ai_service.utils.config_loader import load_config, load_database_config, load_camera_config

# Utility imports
from ai_service.utils.face_validation import is_face_valid_for_recognition, is_in_vertical_valid_zone, are_landmarks_visible
from ai_service.utils.face_track_matcher import match_face_to_track
from ai_service.utils.embedding_utils import EmbeddingSmoother

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load configurations
config = load_config()
db_config = load_database_config()
camera_config = load_camera_config()

FRAME_SKIP = config.get("frame_skip", 10)
database_url = db_config.get("database_url") or os.getenv("DATABASE_URL")

# Initialize logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Camera task definitions
HUMAN_DETECTION_CAMERAS = ["camera_2", "camera_3", "camera_4", "camera_5"]
VEHICLE_DETECTION_CAMERAS = ["camera_6"]
FACE_RECOGNITION_CAMERAS = ["camera_7", "camera_8"]
FACE_RECOGNITION_EXIT_CAMERAS = ["camera_8"]


class CameraProcessor:    
    def __init__(self, camera_id: str, camera_url: str, camera_location: str):
        self.camera_id = camera_id
        self.camera_url = camera_url
        self.camera_location = camera_location
        self.running = False
        self.thread = None
        
        # Determine camera task
        if camera_id in HUMAN_DETECTION_CAMERAS:
            self.task = "human_detection"
        elif camera_id in VEHICLE_DETECTION_CAMERAS:
            self.task = "vehicle_detection"
        elif camera_id in FACE_RECOGNITION_CAMERAS:
            self.task = "face_recognition"
        else:
            self.task = "none"
            logger.warning(f"Camera {camera_id} not assigned to any task")
        
        # Initialize detectors based on task
        self._initialize_detectors()
        
        # Initialize producer
        self.producer = EventProducer()
        
        # Initialize obstruction detector
        obstruction_threshold = config.get("obstruction_threshold", 0.5)
        self.obstruction_detector = CameraObstructionDetector(
            obstruction_threshold=obstruction_threshold,
            enabled=True
        )
        self.obstruction_check_interval = config.get("obstruction_check_interval", 30)  # Check every 30 frames
        self.consecutive_frame_failures = 0
        self.max_consecutive_failures = 10  # Alert after 10 consecutive failures
        self.consecutive_connection_failures = 0
        self.max_consecutive_connection_failures = 3  # Alert after 3 consecutive connection failures
        
        # Tracking state
        self.frame_count = 0
        self.seen_identities = {}
        self.seen_embeddings = {}
        self.track_identity_map = {}
        self.seen_vehicles = {}
        self.embedding_smoother = EmbeddingSmoother(maxlen=8)
        
        # Constants
        self.VEHICLE_DEDUP_DISTANCE = 100
        self.VEHICLE_DEDUP_TIME = 5.0
        self.SIMILARITY_THRESHOLD = config.get("similarity_threshold", 0.43)
        
        # Face image storage settings
        self.store_face = config.get("store_face", False)
        if self.store_face:
            output_dir = os.path.join(BASE_DIR, "output")
            os.makedirs(output_dir, exist_ok=True)
            self.face_images_dir = os.path.join(output_dir, "face_images")
            os.makedirs(self.face_images_dir, exist_ok=True)
            logger.info(f"Face image storage enabled for {self.camera_id}: {self.face_images_dir}")
        
        # Human CSV export settings
        self.human_csv_export = config.get("human_csv_export", False)
        self.human_csv_file = None
        self.human_csv_writer = None
        if self.human_csv_export:
            output_dir = os.path.join(BASE_DIR, "output")
            os.makedirs(output_dir, exist_ok=True)
            timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            human_csv_path = os.path.join(output_dir, f"humans_{self.camera_id}_{timestamp_str}.csv")
            self.human_csv_file = open(human_csv_path, 'w', newline='')
            self.human_csv_writer = csv.writer(self.human_csv_file)
            self.human_csv_writer.writerow(['timestamp', 'frame_number', 'camera_id', 'track_id', 'confidence', 'bbox_x1', 'bbox_y1', 'bbox_x2', 'bbox_y2'])
            logger.info(f"Human CSV export enabled for {self.camera_id}: {human_csv_path}")
    
    def _initialize_detectors(self):
        """Initialize detectors based on camera task"""
        if self.task == "human_detection":
            self.human_detector = HumanDetector(conf_threshold=0.45)
            self.human_tracker = HumanTracker(
                iou_threshold=0.3,
                max_disappeared=30,
                max_distance=0.5,
                feature_history_size=5
            )
            logger.info(f"Initialized human detection for {self.camera_id}")
        
        elif self.task == "vehicle_detection":
            vehicle_conf_threshold = config.get("vehicle_conf_threshold", 0.50)
            self.vehicle_detector = VehicleDetector(conf_threshold=vehicle_conf_threshold)
            logger.info(f"Initialized vehicle detection for {self.camera_id}")
        
        elif self.task == "face_recognition":
            self.fr = FaceRecognizer(threshold=0.45, database_url=database_url)
            self.identity_manager = IdentityManager(
                database_url=database_url,
                registered_threshold=0.45,
                unknown_threshold=0.85
            )
            gender_model_path = os.path.join(BASE_DIR, "models/genderage.onnx")
            self.gender_model = GenderClassifier(os.path.abspath(gender_model_path))
            self.human_detector = HumanDetector(conf_threshold=0.45)
            self.human_tracker = HumanTracker(
                iou_threshold=0.3,
                max_disappeared=30,
                max_distance=0.5,
                feature_history_size=5
            )
            logger.info(f"Initialized face recognition for {self.camera_id}")
    
    def start(self):
        """Start processing camera stream in a separate thread"""
        if self.task == "none":
            logger.warning(f"Camera {self.camera_id} has no task assigned - will only run obstruction detection")
        
        self.running = True
        self.thread = threading.Thread(target=self._process_stream, daemon=True)
        self.thread.start()
        logger.info(f"Started processing {self.camera_id} ({self.camera_location}) - Task: {self.task}")
    
    def stop(self):
        """Stop processing camera stream"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        
        # Close CSV file if open
        if self.human_csv_file:
            self.human_csv_file.close()
            logger.info(f"Human CSV export completed for {self.camera_id}")
        
        logger.info(f"Stopped processing {self.camera_id}")
    
    def _process_stream(self):
        """Main processing loop for camera stream"""
        stream = None
        reconnect_delay = 5
        
        while self.running:
            try:
                # Connect to camera stream
                logger.info(f"Connecting to {self.camera_id} at {self.camera_url}")
                stream = VideoStream(self.camera_url, resize=None)
                # Reset failure counters on successful connection
                self.consecutive_frame_failures = 0
                self.consecutive_connection_failures = 0
                
                while self.running:
                    frame = stream.read()
                    if frame is None:
                        self.consecutive_frame_failures += 1
                        logger.warning(
                            f"Failed to read frame from {self.camera_id} "
                            f"(consecutive failures: {self.consecutive_frame_failures})"
                        )
                        
                        # Check if too many consecutive failures (camera accessibility issue)
                        if self.consecutive_frame_failures >= self.max_consecutive_failures:
                            logger.error(
                                f"Camera {self.camera_id} has {self.consecutive_frame_failures} "
                                f"consecutive frame failures - treating as obstruction"
                            )
                            self.obstruction_detector.check_and_alert_obstruction(
                                camera_id=self.camera_id,
                                camera_url=self.camera_url,
                                camera_location=self.camera_location,
                                frame=None,
                                error_message=f"Failed to read {self.consecutive_frame_failures} consecutive frames"
                            )
                        
                        break
                    
                    # Reset failure counter on successful read
                    self.consecutive_frame_failures = 0
                    
                    self.frame_count += 1
                    
                    # Check for obstruction periodically during normal operation
                    # This runs for ALL cameras, even those without specific tasks
                    if self.frame_count % self.obstruction_check_interval == 0:
                        self.obstruction_detector.check_and_alert_obstruction(
                            camera_id=self.camera_id,
                            camera_url=self.camera_url,
                            camera_location=self.camera_location,
                            frame=frame
                        )
                    
                    # Only process specific tasks if camera has a task assigned
                    if self.task != "none":
                        should_process = (self.frame_count % FRAME_SKIP == 0) or (FRAME_SKIP == 1)
                        
                        if should_process:
                            if self.task == "human_detection":
                                self._process_human_detection(frame)
                            elif self.task == "vehicle_detection":
                                self._process_vehicle_detection(frame)
                            elif self.task == "face_recognition":
                                self._process_face_recognition(frame)
                
                # Cleanup stream
                if stream:
                    stream.release()
                    stream = None
                
            except Exception as e:
                error_msg = str(e)
                logger.error(f"Error processing {self.camera_id}: {error_msg}")
                
                # Check if this is a connection/initialization error
                is_connection_error = (
                    "Unable to open video source" in error_msg or
                    "No route to host" in error_msg or
                    "Connection refused" in error_msg or
                    "Connection timed out" in error_msg or
                    "Network is unreachable" in error_msg or
                    isinstance(e, ValueError)  # VideoStream raises ValueError on init failure
                )
                
                if is_connection_error:
                    self.consecutive_connection_failures += 1
                    logger.warning(
                        f"Connection failure for {self.camera_id} "
                        f"(consecutive failures: {self.consecutive_connection_failures})"
                    )
                    
                    # Alert after multiple consecutive connection failures
                    if self.consecutive_connection_failures >= self.max_consecutive_connection_failures:
                        logger.error(
                            f"Camera {self.camera_id} has {self.consecutive_connection_failures} "
                            f"consecutive connection failures - treating as obstruction"
                        )
                        self.obstruction_detector.check_and_alert_obstruction(
                            camera_id=self.camera_id,
                            camera_url=self.camera_url,
                            camera_location=self.camera_location,
                            frame=None,
                            error_message=f"Connection failed: {error_msg} "
                                        f"({self.consecutive_connection_failures} consecutive failures)"
                        )
                
                if stream:
                    try:
                        stream.release()
                    except:
                        pass
                    stream = None
                
            if self.running:
                logger.info(f"Reconnecting to {self.camera_id} in {reconnect_delay} seconds...")
                time.sleep(reconnect_delay)
    
    def _process_human_detection(self, frame):
        """Process human detection and publish to Kafka for zone monitoring"""
        try:
            human_detections = self.human_detector.detect(frame)
            tracked_humans = self.human_tracker.update(frame, human_detections)
            
            current_time = datetime.now()
            for tracked in tracked_humans:
                track_id = tracked["track_id"]
                bbox = tracked["bbox"]
                confidence = tracked["confidence"]
                x1, y1, x2, y2 = bbox
                
                # Write to CSV if enabled
                if self.human_csv_export and self.human_csv_writer:
                    self.human_csv_writer.writerow([
                        current_time.isoformat(),
                        self.frame_count,
                        self.camera_id,
                        track_id,
                        confidence,
                        x1, y1, x2, y2
                    ])
                
                # Publish to Kafka for zone monitoring
                self.producer.publish_human_tracking(
                    frame_id=self.frame_count,
                    camera_id=self.camera_id,
                    track_id=track_id,
                    confidence=confidence,
                    bbox_x1=x1,
                    bbox_y1=y1,
                    bbox_x2=x2,
                    bbox_y2=y2,
                    timestamp=current_time
                )
            
            if self.frame_count % 100 == 0:
                logger.debug(f"{self.camera_id}: Processed {len(tracked_humans)} tracked humans")
        
        except Exception as e:
            logger.error(f"Error in human detection for {self.camera_id}: {e}")
    
    def _process_vehicle_detection(self, frame):
        """Process vehicle detection and update database counts"""
        try:
            vehicle_detections = self.vehicle_detector.detect(frame)
            current_time_utc = datetime.utcnow()
            
            # Update live vehicle count in database (update every 10 frames)
            if self.frame_count % 10 == 0:
                try:
                    from api_service.app.db.session import SessionLocal
                    from api_service.app.services.daily_count_service import DailyCountService
                    
                    db = SessionLocal()
                    try:
                        daily_count_service = DailyCountService(db)
                        daily_count_service.update_vehicle_live_count(len(vehicle_detections))
                    finally:
                        db.close()
                except Exception as e:
                    if self.frame_count % 100 == 0:
                        logger.error(f"Error updating vehicle live count: {e}")
            
            # Process vehicle detections for counting
            for det in vehicle_detections:
                x1, y1, x2, y2 = det["bbox"]
                confidence = det["confidence"]
                vehicle_type = det.get("vehicle_type", "vehicle")
                
                # Calculate centroid for deduplication
                cx = (x1 + x2) / 2
                cy = (y1 + y2) / 2
                centroid = (cx, cy)
                
                # Check if this is a new vehicle
                is_new_vehicle = True
                vehicle_id = None
                
                # Clean old vehicle records
                current_timestamp = current_time_utc.timestamp()
                for vid, vdata in list(self.seen_vehicles.items()):
                    if current_timestamp - vdata["last_seen"] > self.VEHICLE_DEDUP_TIME:
                        del self.seen_vehicles[vid]
                
                # Check if vehicle is close to any previously seen vehicle
                for vid, vdata in self.seen_vehicles.items():
                    prev_centroid = vdata["centroid"]
                    distance = np.sqrt((cx - prev_centroid[0])**2 + (cy - prev_centroid[1])**2)
                    if distance < self.VEHICLE_DEDUP_DISTANCE:
                        is_new_vehicle = False
                        vehicle_id = vid
                        vdata["last_seen"] = current_timestamp
                        vdata["centroid"] = centroid
                        break
                
                # If new vehicle, add to seen_vehicles and increment count
                if is_new_vehicle:
                    vehicle_id = f"vehicle_{len(self.seen_vehicles) + 1}"
                    self.seen_vehicles[vehicle_id] = {
                        "centroid": centroid,
                        "first_seen": current_timestamp,
                        "last_seen": current_timestamp
                    }
                    
                    # Increment total_visited in database
                    try:
                        from api_service.app.db.session import SessionLocal
                        from api_service.app.services.daily_count_service import DailyCountService
                        
                        db = SessionLocal()
                        try:
                            daily_count_service = DailyCountService(db)
                            daily_count_service.increment_vehicle_entry()
                            logger.info(f"{self.camera_id}: NEW VEHICLE COUNTED: {vehicle_type} (ID: {vehicle_id}), total_vehicles={len(self.seen_vehicles)}")
                        finally:
                            db.close()
                    except Exception as e:
                        logger.error(f"Error incrementing vehicle count: {e}")
            
            if self.frame_count % 100 == 0:
                logger.debug(f"{self.camera_id}: Detected {len(vehicle_detections)} vehicles, total seen: {len(self.seen_vehicles)}")
        
        except Exception as e:
            logger.error(f"Error in vehicle detection for {self.camera_id}: {e}")
    
    def _process_face_recognition(self, frame):
        """Process face recognition and trigger alerts"""
        try:
            # Detect humans first (for tracking)
            human_detections = self.human_detector.detect(frame)
            tracked_humans = self.human_tracker.update(frame, human_detections)
            
            # Write human detections to CSV if enabled
            if self.human_csv_export and self.human_csv_writer:
                current_time = datetime.now()
                for tracked in tracked_humans:
                    track_id = tracked["track_id"]
                    bbox = tracked["bbox"]
                    confidence = tracked["confidence"]
                    x1, y1, x2, y2 = bbox
                    self.human_csv_writer.writerow([
                        current_time.isoformat(),
                        self.frame_count,
                        self.camera_id,
                        track_id,
                        confidence,
                        x1, y1, x2, y2
                    ])
            
            # Detect and identify faces
            results = self.fr.detect_and_identify(frame)
            
            frame_h, frame_w = frame.shape[:2]
            current_time = datetime.utcnow()
            
            active_track_ids = {tracked["track_id"] for tracked in tracked_humans}
            self.embedding_smoother.cleanup_inactive_tracks(active_track_ids)
            for track_id in list(self.track_identity_map.keys()):
                if track_id not in active_track_ids:
                    del self.track_identity_map[track_id]
            
            # Process each detected face
            for r in results:
                (x1, y1, x2, y2) = r["bbox"]
                landmarks = r.get("landmarks")
                yaw = r.get("yaw")
                
                # Validate face is in center 40% vertical zone
                is_valid = is_face_valid_for_recognition(x1, y1, x2, y2, frame_w, frame_h, landmarks=landmarks, yaw=yaw)
                
                if not is_valid:
                    continue
                
                embedding = r["embedding"]
                if embedding.shape[0] == 1:
                    embedding = embedding[0]
                
                cx = (x1 + x2) / 2
                cy = (y1 + y2) / 2
                centroid = (cx, cy)
                face_center = (cx / frame_w, cy / frame_h)
                
                track_id = match_face_to_track((x1, y1, x2, y2), tracked_humans)
                
                # Compute canonical smoothed embedding
                if track_id is not None:
                    smoothed_embedding = self.embedding_smoother.get_smoothed_embedding(track_id, embedding)
                else:
                    recent_match_id = self.identity_manager.match_recent_face(embedding, centroid, current_time, self.SIMILARITY_THRESHOLD)
                    if recent_match_id:
                        for rf in self.identity_manager.recent_faces:
                            if rf["identity_id"] == recent_match_id:
                                smoothed_embedding = rf["embedding"]
                                break
                        else:
                            smoothed_embedding = embedding.copy()
                            norm = np.linalg.norm(smoothed_embedding)
                            if norm > 1e-8:
                                smoothed_embedding = smoothed_embedding / norm
                    else:
                        smoothed_embedding = embedding.copy()
                        norm = np.linalg.norm(smoothed_embedding)
                        if norm > 1e-8:
                            smoothed_embedding = smoothed_embedding / norm
                
                # Get identity
                if track_id is not None:
                    if track_id in self.track_identity_map:
                        identity_id = self.track_identity_map[track_id]
                        if identity_id in self.seen_identities:
                            name = self.seen_identities[identity_id]["name"]
                            category = self.seen_identities[identity_id]["category"]
                            is_new_identity = False
                        else:
                            identity_id, name, category, is_new_identity = self.identity_manager.get_identity(smoothed_embedding, self.seen_identities, self.seen_embeddings)
                            self.track_identity_map[track_id] = identity_id
                    else:
                        matched_identity_id = self.identity_manager.match_recent_face(smoothed_embedding, centroid, current_time, self.SIMILARITY_THRESHOLD)
                        if matched_identity_id:
                            identity_id = matched_identity_id
                            if identity_id in self.seen_identities:
                                name = self.seen_identities[identity_id]["name"]
                                category = self.seen_identities[identity_id]["category"]
                            else:
                                name = "Unknown"
                                category = "visitor"
                            is_new_identity = False
                            self.track_identity_map[track_id] = identity_id
                        else:
                            identity_id, name, category, is_new_identity = self.identity_manager.get_identity(smoothed_embedding, self.seen_identities, self.seen_embeddings)
                            self.track_identity_map[track_id] = identity_id
                else:
                    matched_identity_id = self.identity_manager.match_recent_face(smoothed_embedding, centroid, current_time, self.SIMILARITY_THRESHOLD)
                    if matched_identity_id:
                        identity_id = matched_identity_id
                        if identity_id in self.seen_identities:
                            name = self.seen_identities[identity_id]["name"]
                            category = self.seen_identities[identity_id]["category"]
                        else:
                            name = "Unknown"
                            category = "visitor"
                        is_new_identity = False
                    else:
                        identity_id, name, category, is_new_identity = self.identity_manager.get_identity(smoothed_embedding, self.seen_identities, self.seen_embeddings)
                
                self.identity_manager.update_recent_faces(embedding, centroid, current_time, identity_id)
                
                bbox = np.array([x1, y1, x2, y2], dtype=np.float32)
                gender, age = self.gender_model.predict(frame, bbox)
                gender_text = "Male" if gender == 1 else "Female"
                
                is_blocked = self.identity_manager.is_person_blocked(identity_id, name) or (category == "blocked")
                
                # Determine if this is an exit camera
                is_exit_camera = self.camera_id in FACE_RECOGNITION_EXIT_CAMERAS
                
                # Counting: Only happens for faces in valid vertical zone
                if is_new_identity:
                    face_image_path = None
                    
                    # Save face image if store_face is enabled (only for entry cameras)
                    if self.store_face and not is_exit_camera:
                        try:
                            # Extract face region from frame
                            face_roi = frame[int(y1):int(y2), int(x1):int(x2)]
                            if face_roi.size > 0:
                                # Create filename with identity_id and timestamp
                                timestamp_str = current_time.strftime("%Y%m%d_%H%M%S")
                                safe_name = name.replace(" ", "_").replace("/", "_") if name != "Unknown" else "Unknown"
                                filename = f"{identity_id}_{safe_name}_{timestamp_str}.jpg"
                                face_image_path_absolute = os.path.join(self.face_images_dir, filename)
                                
                                # Save the face image
                                cv2.imwrite(face_image_path_absolute, face_roi)
                                # Store relative path for database/API access
                                face_image_path = os.path.join("face_images", filename)
                                logger.info(f"{self.camera_id}: Face image saved: {face_image_path_absolute} (relative: {face_image_path})")
                        except Exception as e:
                            logger.error(f"{self.camera_id}: Error saving face image: {e}")
                            face_image_path = None
                    
                    self.seen_identities[identity_id] = {
                        "first_seen": current_time,
                        "last_seen": current_time,
                        "name": name,
                        "category": category,
                        "gender": gender_text,
                        "person_id": identity_id if not identity_id.startswith("visitor_") else None,
                        "face_image_path": face_image_path
                    }
                    self.seen_embeddings[identity_id] = smoothed_embedding.copy()
                    
                    # determine event type based on camera type
                    event_type = "exit" if is_exit_camera else "entry"
                    
                    if is_exit_camera:
                        logger.info(f"{self.camera_id}: PERSON EXIT DETECTED: identity_id={identity_id}, name={name}")
                    else:
                        logger.info(f"{self.camera_id}: NEW UNIQUE PERSON COUNTED: identity_id={identity_id}, name={name}, total_count={len(self.seen_identities)}")
                    
                    self.producer.publish_event(
                        person_id=identity_id,
                        recognized_name=name,
                        camera_id=self.camera_id,
                        gender=gender_text,
                        event_type=event_type,
                        timestamp=current_time,
                        category=category,
                        face_image_path=face_image_path
                    )
                else:
                    self.seen_identities[identity_id]["last_seen"] = current_time
                    if identity_id in self.seen_embeddings:
                        stored = self.seen_embeddings[identity_id]
                        updated = stored * 0.85 + smoothed_embedding * 0.15
                        stored_norm = np.linalg.norm(updated)
                        if stored_norm > 1e-8:
                            updated = updated / stored_norm
                        self.seen_embeddings[identity_id] = updated
                    else:
                        self.seen_embeddings[identity_id] = smoothed_embedding.copy()
                
                # Check for blocked person alerts
                # Cooldown validation is handled by database in API service
                if is_blocked:
                    logger.warning(f"{self.camera_id}: ALERT: Blocked person detected! identity_id={identity_id}, name={name}")
                    self.producer.publish_alert_event(
                        person_id=identity_id,
                        recognized_name=name,
                        camera_id=self.camera_id,
                        gender=gender_text,
                        face_id=identity_id,
                        timestamp=current_time
                    )
            
            if self.frame_count % 100 == 0:
                logger.debug(f"{self.camera_id}: Processed {len(results)} faces, {len(tracked_humans)} tracked humans")
        
        except Exception as e:
            logger.error(f"Error in face recognition for {self.camera_id}: {e}")
            import traceback
            traceback.print_exc()


def main():
    # Load camera configurations
    camera_list = camera_config.get("cameras", camera_config.get("camera", []))
    
    if not camera_list:
        logger.error("No cameras found in configuration!")
        return
    
    # Create camera processors
    processors = {}
    for cam in camera_list:
        camera_id = cam.get("id")
        camera_url = cam.get("url")
        camera_location = cam.get("location", "Unknown")
        
        if not camera_id or not camera_url:
            logger.warning(f"Skipping invalid camera config: {cam}")
            continue
        
        processors[camera_id] = CameraProcessor(camera_id, camera_url, camera_location)
    
    # Start all processors
    logger.info(f"Starting {len(processors)} camera processors...")
    for camera_id, processor in processors.items():
        processor.start()
        time.sleep(1)  # Stagger startup
    
    logger.info("All camera processors started. Press Ctrl+C to stop.")
    
    # Keep main thread alive
    try:
        while True:
            time.sleep(1)
            # Check if any processor thread died
            for camera_id, processor in list(processors.items()):
                if processor.thread and not processor.thread.is_alive() and processor.running:
                    logger.warning(f"Processor thread for {camera_id} died, restarting...")
                    processor.running = False
                    processor.start()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        for processor in processors.values():
            processor.stop()
        logger.info("All processors stopped!")


if __name__ == "__main__":
    main()

