import cv2
import numpy as np
import os
import threading
import time
import logging
import csv
from datetime import datetime

#face related 
from ai_service.core.face_detection.video_stream import VideoStream
from ai_service.core.face_detection.face_recognition import FaceRecognizer
from ai_service.core.face_detection.gender_classifier import GenderClassifier
from ai_service.core.identity_manager import IdentityManager

#human related imports
from ai_service.core.human_detection.human_detector import HumanDetector
from ai_service.core.human_detection.human_tracker import HumanTracker
from ai_service.kafka.producer import EventProducer

#vehicle related imports
from ai_service.core.vehicle_detection.vehicle_detector import VehicleDetector

#config related imports
from ai_service.utils.config_loader import get_camera_source, load_config, load_database_config, load_camera_config
from ai_service.core.support_ware.camera_obstruction import monitor_all_cameras

#utility imports
from ai_service.utils.face_validation import is_face_valid_for_recognition, is_in_vertical_valid_zone, are_landmarks_visible
from ai_service.utils.face_track_matcher import match_face_to_track
from ai_service.utils.embedding_utils import EmbeddingSmoother

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

config = load_config()
db_config = load_database_config()
camera_config = load_camera_config()


FRAME_SKIP = config.get("frame_skip", 1)
database_url = db_config.get("database_url") or os.getenv("DATABASE_URL")

fr = FaceRecognizer(threshold=0.45, database_url=database_url)
identity_manager = IdentityManager(
    database_url=database_url,
    registered_threshold=0.45,
    unknown_threshold=0.85
)

gender_model_path = os.path.join(BASE_DIR, "models/genderage.onnx")
gender_model = GenderClassifier(os.path.abspath(gender_model_path))

human_detector = HumanDetector(conf_threshold=0.25)
human_tracker = HumanTracker(
    iou_threshold=0.3,
    max_disappeared=30,
    max_distance=0.5,
    feature_history_size=5
)

vehicle_conf_threshold = config.get("vehicle_conf_threshold", 0.50)
vehicle_detector = VehicleDetector(conf_threshold=vehicle_conf_threshold)

producer = EventProducer()

input_mode = config.get("input_mode", "video")
# Use camera_3 for video mode, otherwise use config camera_id for live stream
camera_id = "camera_3" if input_mode == "video" else config.get("camera_id", "camera_7")
video_export = config.get("video_export", False)
face_csv_export = config.get("face_csv_export", False)
human_csv_export = config.get("human_csv_export", False)
store_face = config.get("store_face", False)

video_source = get_camera_source()
stream = VideoStream(video_source)

cap = cv2.VideoCapture(video_source)
fps = int(cap.get(cv2.CAP_PROP_FPS)) if input_mode == "video" else 30
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
cap.release()

output_dir = os.path.join(BASE_DIR, "output")
os.makedirs(output_dir, exist_ok=True)

face_images_dir = os.path.join(BASE_DIR, "output", "face_images")
if store_face:
    os.makedirs(face_images_dir, exist_ok=True)

video_writer = None
if video_export:
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    video_output_path = os.path.join(output_dir, f"processed_{camera_id}_{timestamp_str}.mp4")
    fourcc = cv2.VideoWriter_fourcc(*'avc1')
    video_writer = cv2.VideoWriter(video_output_path, fourcc, fps, (width, height))
    if not video_writer.isOpened():
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        video_writer = cv2.VideoWriter(video_output_path, fourcc, fps, (width, height))
    print(f"Video export enabled: {video_output_path}")

face_csv_file = None
face_csv_writer = None
if face_csv_export:
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    face_csv_path = os.path.join(output_dir, f"faces_{camera_id}_{timestamp_str}.csv")
    face_csv_file = open(face_csv_path, 'w', newline='')
    face_csv_writer = csv.writer(face_csv_file)
    face_csv_writer.writerow(['timestamp', 'frame_number', 'camera_id', 'identity_id', 'name', 'category', 'gender', 'bbox_x1', 'bbox_y1', 'bbox_x2', 'bbox_y2', 'is_new_identity'])
    print(f"Face CSV export enabled: {face_csv_path}")

human_csv_file = None
human_csv_writer = None
if human_csv_export:
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    human_csv_path = os.path.join(output_dir, f"humans_{camera_id}_{timestamp_str}.csv")
    human_csv_file = open(human_csv_path, 'w', newline='')
    human_csv_writer = csv.writer(human_csv_file)
    human_csv_writer.writerow(['timestamp', 'frame_number', 'camera_id', 'track_id', 'confidence', 'bbox_x1', 'bbox_y1', 'bbox_x2', 'bbox_y2'])
    print(f"Human CSV export enabled: {human_csv_path}")

seen_identities = {}
seen_embeddings = {}
last_event_time = {}
track_identity_map = {}

# Vehicle tracking (simple deduplication without full tracking)
seen_vehicles = {}  # Store vehicle centroids with timestamps for deduplication
VEHICLE_DEDUP_DISTANCE = 100  # Minimum distance (pixels) to consider a vehicle as new
VEHICLE_DEDUP_TIME = 5.0  # Time in seconds after which a vehicle can be counted again

SIMILARITY_THRESHOLD = config.get("similarity_threshold", 0.43)

# Initialize embedding smoother
embedding_smoother = EmbeddingSmoother(maxlen=8)

frame_count = 0

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def run_obstruction_monitoring():
    try:
        while True:
            try:
                monitor_all_cameras(
                    obstruction_threshold=0.5,
                    duration_seconds=60,
                    check_interval=1.0
                )
                logging.info("Obstruction monitoring cycle completed. Starting next cycle in 30 seconds...")
                time.sleep(30) 
            except Exception as e:
                logging.error(f"Error in obstruction monitoring cycle: {e}")
                time.sleep(60)  
    except Exception as e:
        logging.error(f"Fatal error in obstruction monitoring thread: {e}")

obstruction_thread = threading.Thread(target=run_obstruction_monitoring, daemon=True)
obstruction_thread.start()
print("Camera obstruction monitoring started in background (continuous monitoring)")

while True:
    frame = stream.read()
    if frame is None:
        break

    frame_count += 1
    
    should_process = (frame_count % FRAME_SKIP == 0) or (FRAME_SKIP == 1)
    
    display_frame = frame.copy()
    
    # Always detect vehicles for live count (even if not processing other detections)
    vehicle_detections = vehicle_detector.detect(frame)
    current_time_utc = datetime.utcnow()
    
    # Update live vehicle count in database (update every 10 frames to reduce DB load)
    if frame_count % 10 == 0:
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
            if frame_count % 100 == 0:  # Only log errors occasionally
                print(f"Error updating vehicle live count: {e}")

    if should_process:
        human_detections = human_detector.detect(frame)
        tracked_humans = human_tracker.update(frame, human_detections)
        
        current_time = datetime.now()
        for tracked in tracked_humans:
            track_id = tracked["track_id"]
            bbox = tracked["bbox"]
            confidence = tracked["confidence"]
            
            x1, y1, x2, y2 = bbox
            
            if human_csv_export and human_csv_writer:
                human_csv_writer.writerow([
                    current_time.isoformat(),
                    frame_count,
                    camera_id,
                    track_id,
                    confidence,
                    x1, y1, x2, y2
                ])
            
            producer.publish_human_tracking(
                frame_id=frame_count,
                camera_id=camera_id,
                track_id=track_id,
                confidence=confidence,
                bbox_x1=x1,
                bbox_y1=y1,
                bbox_x2=x2,
                bbox_y2=y2,
                timestamp=current_time
            )
            
            color_human = (0, 255, 0)  
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), color_human, 2)
            
            label_human = f"Human ID: {track_id} | Conf: {confidence:.2f}"
            (text_width_h, text_height_h), baseline_h = cv2.getTextSize(
                label_human, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
            )
            
            cv2.rectangle(
                display_frame,
                (x1, y1 - text_height_h - baseline_h - 5),
                (x1 + text_width_h, y1),
                color_human,
                -1
            )
            
            cv2.putText(
                display_frame,
                label_human,
                (x1, y1 - baseline_h - 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 0),
                1
            )
        
        # Process vehicle detections for counting and visualization (only when should_process)
        new_vehicles_count = 0
        for det in vehicle_detections:
            x1, y1, x2, y2 = det["bbox"]
            confidence = det["confidence"]
            vehicle_type = det.get("vehicle_type", "vehicle")
            
            # Calculate centroid for deduplication
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2
            centroid = (cx, cy)
            
            # Check if this is a new vehicle (simple deduplication)
            is_new_vehicle = True
            vehicle_id = None
            
            # Clean old vehicle records (older than VEHICLE_DEDUP_TIME)
            current_timestamp = current_time_utc.timestamp()
            for vid, vdata in list(seen_vehicles.items()):
                if current_timestamp - vdata["last_seen"] > VEHICLE_DEDUP_TIME:
                    del seen_vehicles[vid]
            
            # Check if vehicle is close to any previously seen vehicle
            for vid, vdata in seen_vehicles.items():
                prev_centroid = vdata["centroid"]
                distance = np.sqrt((cx - prev_centroid[0])**2 + (cy - prev_centroid[1])**2)
                if distance < VEHICLE_DEDUP_DISTANCE:
                    is_new_vehicle = False
                    vehicle_id = vid
                    vdata["last_seen"] = current_timestamp
                    vdata["centroid"] = centroid
                    break
            
            # If new vehicle, add to seen_vehicles and increment count
            if is_new_vehicle:
                vehicle_id = f"vehicle_{len(seen_vehicles) + 1}"
                seen_vehicles[vehicle_id] = {
                    "centroid": centroid,
                    "first_seen": current_timestamp,
                    "last_seen": current_timestamp
                }
                new_vehicles_count += 1
                
                # Increment total_visited in database
                try:
                    from api_service.app.db.session import SessionLocal
                    from api_service.app.services.daily_count_service import DailyCountService
                    
                    db = SessionLocal()
                    try:
                        daily_count_service = DailyCountService(db)
                        daily_count_service.increment_vehicle_entry()
                        print(f"NEW VEHICLE COUNTED: {vehicle_type} (ID: {vehicle_id}), total_vehicles={len(seen_vehicles)}")
                    finally:
                        db.close()
                except Exception as e:
                    print(f"Error incrementing vehicle count: {e}")
            

        # Detect all faces in frame (for visualization)
        # Note: Recognition and counting will be filtered by vertical zone validation below
        results = fr.detect_and_identify(frame)
    else:
        results = []
        tracked_humans = []
    
    # Draw vehicle detections on frame (always, for visualization)
    for det in vehicle_detections:
        x1, y1, x2, y2 = det["bbox"]
        confidence = det["confidence"]
        vehicle_type = det.get("vehicle_type", "vehicle")
        
        # Draw vehicle bounding box
        color_vehicle = (255, 0, 255)  # Magenta color for vehicles
        cv2.rectangle(display_frame, (x1, y1), (x2, y2), color_vehicle, 2)
        
        label_vehicle = f"{vehicle_type.capitalize()} | Conf: {confidence:.2f}"
        (text_width_v, text_height_v), baseline_v = cv2.getTextSize(
            label_vehicle, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
        )
        
        cv2.rectangle(
            display_frame,
            (x1, y1 - text_height_v - baseline_v - 5),
            (x1 + text_width_v, y1),
            color_vehicle,
            -1
        )
        
        cv2.putText(
            display_frame,
            label_vehicle,
            (x1, y1 - baseline_v - 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 0, 0),
            1
        )
    
    frame_h, frame_w = frame.shape[:2]
    
    active_track_ids = {tracked["track_id"] for tracked in tracked_humans}
    embedding_smoother.cleanup_inactive_tracks(active_track_ids)
    for track_id in list(track_identity_map.keys()):
        if track_id not in active_track_ids:
            del track_identity_map[track_id]

    # Process each detected face
    for det_idx, r in enumerate(results):
        (x1, y1, x2, y2) = r["bbox"]
        landmarks = r.get("landmarks")
        yaw = r.get("yaw")
        
        # CRITICAL: Validate face is in center 40% vertical zone before recognition/counting
        # This prevents duplicate counts from faces in top 30% (far/small/angled) 
        # and bottom 30% (close/distorted/downward angle)
        # Also validates that all facial features are visible (both eyes, nose, mouth)
        is_valid = is_face_valid_for_recognition(x1, y1, x2, y2, frame_w, frame_h, landmarks=landmarks, yaw=yaw)
        
        # Skip recognition, counting, and identity matching for invalid faces
        # Only draw them on display frame for visualization
        if not is_valid:
            if frame_count % 30 == 0:
                w = x2 - x1
                h = y2 - y1
                cx = (x1 + x2) / 2
                cy = (y1 + y2) / 2
                reason = []
                if w < 80 or h < 80:
                    reason.append("too_small")
                if not is_in_vertical_valid_zone(y1, y2, frame_h):
                    reason.append("outside_vertical_zone")
                if yaw is not None and abs(yaw) > 55:
                    reason.append(f"extreme_profile_view(yaw={yaw:.1f}°)")
                if landmarks is None or not are_landmarks_visible(landmarks, x1, y1, x2, y2):
                    reason.append("incomplete_features")
                reason_str = " | ".join(reason) if reason else "unknown"
                print(f"⛔ Face ignored: {reason_str} | size={w}x{h}, center=({cx:.0f},{cy:.0f}), frame_size={frame_w}x{frame_h}")
            color = (0, 255, 255)
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2)
            label = "Ignored (Invalid)"
            (text_width, text_height), baseline = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
            )
            cv2.rectangle(
                display_frame, 
                (x1, y1 - text_height - baseline - 5), 
                (x1 + text_width, y1), 
                color, 
                -1
            )
            cv2.putText(
                display_frame, 
                label, 
                (x1, y1 - baseline - 2), 
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.5, 
                (0, 0, 0), 
                1
            )
            continue  # Skip recognition and counting for faces outside valid zone
        
        embedding = r["embedding"]
        if embedding.shape[0] == 1:
            embedding = embedding[0]

        current_time = datetime.utcnow()
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2
        centroid = (cx, cy)
        face_center = (cx / frame_w, cy / frame_h)

        track_id = match_face_to_track((x1, y1, x2, y2), tracked_humans)

        # compute canonical smoothed embedding to use for ALL matching/storing
        if track_id is not None:
            smoothed_embedding = embedding_smoother.get_smoothed_embedding(track_id, embedding)
        else:
            # try to get smoothed embedding from recent_faces cache for same centroid identity
            recent_match_id = identity_manager.match_recent_face(embedding, centroid, current_time, SIMILARITY_THRESHOLD)
            if recent_match_id:
                # Find the matching recent face to get its embedding
                for rf in identity_manager.recent_faces:
                    if rf["identity_id"] == recent_match_id:
                        smoothed_embedding = rf["embedding"]
                        break
                else:
                    # fallback to normalized raw embedding
                    smoothed_embedding = embedding.copy()
                    norm = np.linalg.norm(smoothed_embedding)
                    if norm > 1e-8:
                        smoothed_embedding = smoothed_embedding / norm
            else:
                # No track and no recent match -> normalize raw embedding for now
                smoothed_embedding = embedding.copy()
                norm = np.linalg.norm(smoothed_embedding)
                if norm > 1e-8:
                    smoothed_embedding = smoothed_embedding / norm

        # Now use smoothed_embedding for ALL further matching and updates
        if track_id is not None:
            if track_id in track_identity_map:
                identity_id = track_identity_map[track_id]
                if identity_id in seen_identities:
                    name = seen_identities[identity_id]["name"]
                    category = seen_identities[identity_id]["category"]
                    is_new_identity = False
                else:
                    identity_id, name, category, is_new_identity = identity_manager.get_identity(smoothed_embedding, seen_identities, seen_embeddings)
                    track_identity_map[track_id] = identity_id
            else:
                matched_identity_id = identity_manager.match_recent_face(smoothed_embedding, centroid, current_time, SIMILARITY_THRESHOLD)
                if matched_identity_id:
                    identity_id = matched_identity_id
                    if identity_id in seen_identities:
                        name = seen_identities[identity_id]["name"]
                        category = seen_identities[identity_id]["category"]
                    else:
                        name = "Unknown"
                        category = "visitor"
                    is_new_identity = False
                    track_identity_map[track_id] = identity_id
                else:
                    identity_id, name, category, is_new_identity = identity_manager.get_identity(smoothed_embedding, seen_identities, seen_embeddings)
                    track_identity_map[track_id] = identity_id
        else:
            # no track available: try recent match then identity manager
            matched_identity_id = identity_manager.match_recent_face(smoothed_embedding, centroid, current_time, SIMILARITY_THRESHOLD)
            if matched_identity_id:
                identity_id = matched_identity_id
                if identity_id in seen_identities:
                    name = seen_identities[identity_id]["name"]
                    category = seen_identities[identity_id]["category"]
                else:
                    name = "Unknown"
                    category = "visitor"
                is_new_identity = False
            else:
                identity_id, name, category, is_new_identity = identity_manager.get_identity(smoothed_embedding, seen_identities, seen_embeddings)

        identity_manager.update_recent_faces(embedding, centroid, current_time, identity_id)
        
        bbox = np.array([x1, y1, x2, y2], dtype=np.float32)
        gender, age = gender_model.predict(frame, bbox)
        gender_text = "Male" if gender == 1 else "Female"
        
        is_blocked = identity_manager.is_person_blocked(identity_id, name) or (category == "blocked")
        is_first_time_seen = is_new_identity
        
        # Counting: Only happens for faces in valid vertical zone
        if is_first_time_seen:
            face_image_path = None
            
            # Save face image if store_face is enabled
            if store_face:
                try:
                    # Extract face region from frame
                    face_roi = frame[int(y1):int(y2), int(x1):int(x2)]
                    if face_roi.size > 0:
                        # Create filename with identity_id and timestamp
                        timestamp_str = current_time.strftime("%Y%m%d_%H%M%S")
                        safe_name = name.replace(" ", "_").replace("/", "_") if name != "Unknown" else "Unknown"
                        filename = f"{identity_id}_{safe_name}_{timestamp_str}.jpg"
                        face_image_path_absolute = os.path.join(face_images_dir, filename)
                        
                        # Save the face image
                        cv2.imwrite(face_image_path_absolute, face_roi)
                        # Store relative path for database/API access
                        face_image_path = os.path.join("face_images", filename)
                        print(f"Face image saved: {face_image_path_absolute} (relative: {face_image_path})")
                except Exception as e:
                    print(f"Error saving face image: {e}")
                    face_image_path = None
            
            seen_identities[identity_id] = {
                "first_seen": current_time,
                "last_seen": current_time,
                "name": name,
                "category": category,
                "gender": gender_text,
                "person_id": identity_id if not identity_id.startswith("visitor_") else None,
                "face_image_path": face_image_path
            }
            seen_embeddings[identity_id] = smoothed_embedding.copy()
            last_event_time[identity_id] = current_time
            
            print(f"NEW UNIQUE PERSON COUNTED: identity_id={identity_id}, name={name}, total_count={len(seen_identities)}")
            
            producer.publish_event(
                person_id=identity_id,
                recognized_name=name,
                camera_id=camera_id,
                gender=gender_text,
                event_type="entry",
                timestamp=current_time,
                face_image_path=face_image_path,
                category=category
            )
        else:
            seen_identities[identity_id]["last_seen"] = current_time
            # Update stored embedding to be the smoothed one (gradually)
            if identity_id in seen_embeddings:
                stored = seen_embeddings[identity_id]
                updated = stored * 0.85 + smoothed_embedding * 0.15
                stored_norm = np.linalg.norm(updated)
                if stored_norm > 1e-8:
                    updated = updated / stored_norm
                seen_embeddings[identity_id] = updated
            else:
                seen_embeddings[identity_id] = smoothed_embedding.copy()
            if frame_count % 30 == 0:
                print(f"🔄 Re-seen person: identity_id={identity_id}, name={name}, total_count={len(seen_identities)} (not counted again)")
        
        # Check for blocked person alerts
        # Cooldown validation is handled by database in API service
        if is_blocked:
            print(f"ALERT: Blocked person detected! identity_id={identity_id}, name={name}")
            producer.publish_alert_event(
                person_id=identity_id,
                recognized_name=name,
                camera_id=camera_id,
                gender=gender_text,
                face_id=identity_id,
                timestamp=current_time
            )

        color = (0, 255, 0) if is_first_time_seen else (255, 255, 0)
        
        cv2.rectangle(display_frame, (x1, y1), (x2, y2), color, 2)
        
        label_parts = [f"ID: {identity_id}", f"Gender: {gender_text}"]
        if name != "Unknown":
            label_parts.append(f"Name: {name}")
        if category:
            label_parts.append(f"Cat: {category}")
        
        label = " | ".join(label_parts)
        
        (text_width, text_height), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2
        )
        
        cv2.rectangle(
            display_frame, 
            (x1, y1 - text_height - baseline - 10), 
            (x1 + text_width, y1), 
            color, 
            -1
        )

        cv2.putText(
            display_frame, 
            label, 
            (x1, y1 - baseline - 5), 
            cv2.FONT_HERSHEY_SIMPLEX, 
            0.6, 
            (0, 0, 0), 
            2
        )
        
        if face_csv_export and face_csv_writer:
            face_csv_writer.writerow([
                current_time.isoformat(),
                frame_count,
                camera_id,
                identity_id,
                name,
                category,
                gender_text,
                x1, y1, x2, y2,
                is_first_time_seen
            ])
    
    customer_count = sum(1 for identity in seen_identities.values() 
                        if identity.get("category") in ["customer", "visitor"])
    employee_count = sum(1 for identity in seen_identities.values() 
                        if identity.get("category") == "employee")
    total_walkin = customer_count + employee_count
    
    # Vehicle counts
    vehicle_total = len(seen_vehicles)
    vehicle_live = len(vehicle_detections)
    
    count_text_walkin = f"Total Walkin: {total_walkin}"
    count_text_customer = f"Customer: {customer_count} (customer + unknown)"
    count_text_employee = f"Employee: {employee_count}"
    count_text_humans = f"Tracked Humans: {len(tracked_humans) if should_process else 'N/A'}"
    count_text_vehicles = f"Vehicles: Total={vehicle_total} | Live={vehicle_live}"
    skip_info = f"Frame: {frame_count} | Skip: {FRAME_SKIP}x" if FRAME_SKIP > 1 else f"Frame: {frame_count}"
    
    cv2.putText(
        display_frame, 
        count_text_walkin, 
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX, 
        1.0, 
        (0, 255, 255), 
        2
    )
    
    cv2.putText(
        display_frame, 
        count_text_customer, 
        (20, 80),
        cv2.FONT_HERSHEY_SIMPLEX, 
        1.0, 
        (0, 255, 255), 
        2
    )
    
    cv2.putText(
        display_frame, 
        count_text_employee, 
        (20, 120),
        cv2.FONT_HERSHEY_SIMPLEX, 
        1.0, 
        (0, 255, 255), 
        2
    )
    
    cv2.putText(
        display_frame, 
        count_text_humans, 
        (20, 160),
        cv2.FONT_HERSHEY_SIMPLEX, 
        1.0, 
        (0, 255, 255), 
        2
    )
    
    cv2.putText(
        display_frame, 
        count_text_vehicles, 
        (20, 200),
        cv2.FONT_HERSHEY_SIMPLEX, 
        1.0, 
        (255, 0, 255), 
        2
    )
    
    cv2.putText(
        display_frame, 
        skip_info, 
        (20, 240),
        cv2.FONT_HERSHEY_SIMPLEX, 
        0.7, 
        (255, 255, 255), 
        2
    )

    if video_export and video_writer:
        video_writer.write(display_frame)
    
    cv2.imshow("Face & Human Detection", display_frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

if video_writer:
    video_writer.release()
    print(f"Video export completed")

if face_csv_file:
    face_csv_file.close()
    print(f"Face CSV export completed")

if human_csv_file:
    human_csv_file.close()
    print(f"Human CSV export completed")

producer.close()
stream.release()
cv2.destroyAllWindows()
