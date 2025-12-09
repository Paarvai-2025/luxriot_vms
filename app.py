# async def handle_service(controller: AppController, db_controller: DatabaseController, server_uid: str, registration_data):
#     service = ExternalService(controller, db_controller, server_uid, registration_data)
#     await service.connect()
#     logger.info(f"Connected to service for server UID: {server_uid}")

#     if not service.channels:
#         logger.error("No channels available for server UID: %s. Exiting.", server_uid)
#         return

#     channel = next((c for c in service.channels if c.get('enabled', True)), service.channels[0])
#     target_id = channel['id']
#     logger.info("Using channel ID=%s Title=%s", channel['id'], channel.get('title'))

#     # Load YOLO
#     logger.info("Loading YOLO model: %s", YOLO_MODEL_PATH)
#     model = YOLO(YOLO_MODEL_PATH)
#     model_names = getattr(model, "names", None) or {}

#     # Face Recognition
#     face_recognizer = FaceRecognizer(threshold=2, database_url=FACE_DB_URL)

#     # Open video
#     cap = cv2.VideoCapture(VIDEO_PATH)
#     if not cap.isOpened():
#         logger.error("Failed to open video/stream at path: %s", VIDEO_PATH)
#         return

#     cv2.namedWindow("YOLO + Face Recognition", cv2.WINDOW_NORMAL)
#     cv2.resizeWindow("YOLO + Face Recognition", 900, 600)

#     fps = cap.get(cv2.CAP_PROP_FPS) or 25
#     frame_delay = 1.0 / fps

#     # 🟦 SPEED BOOST VARIABLES
#     YOLO_FRAME_INTERVAL = 10
#     FACE_FRAME_INTERVAL = 10

#     frame_counter = 0
#     last_yolo_boxes = []
#     last_face_results = []
#     last_recognized_face_id = None

#     try:
#         while True:
#             ret, frame = cap.read()
#             if not ret:
#                 logger.info("End of video reached. Exiting.")
#                 break

#             frame_counter += 1

#             # ------------------------------------------------------------------
#             # 🔥 YOLO: Run only every N frames
#             # ------------------------------------------------------------------
#             if frame_counter % YOLO_FRAME_INTERVAL == 0:
#                 try:
#                     results = model(frame)
#                     boxes = []
#                     if len(results) > 0 and hasattr(results[0], "boxes"):
#                         boxes = results[0].boxes.data.tolist()
#                     last_yolo_boxes = boxes
#                 except Exception as e:
#                     logger.exception("YOLO failed: %s", e)
#                     boxes = last_yolo_boxes
#             else:
#                 boxes = last_yolo_boxes

#             # ------------------------------------------------------------------
#             # 🔵 FACE RECOGNITION: Run only every M frames
#             # ------------------------------------------------------------------
#             if frame_counter % FACE_FRAME_INTERVAL == 0:
#                 try:
#                     faces = face_recognizer.detect_and_identify(frame)
#                     last_face_results = faces
#                 except Exception as e:
#                     logger.exception("Face recognition failed: %s", e)
#                     faces = last_face_results
#             else:
#                 faces = last_face_results

#             # ------------------------------------------------------------------
#             # 🖼 Draw preview window
#             # ------------------------------------------------------------------
#             display_frame = frame.copy()

#             # Draw YOLO boxes
#             for det in boxes:
#                 try:
#                     x1, y1, x2, y2, conf, cls = det
#                     cls = int(cls)
#                     cls_name = model_names.get(cls, "obj")
#                     cv2.rectangle(display_frame, (int(x1),int(y1)), (int(x2),int(y2)), (0,255,0), 2)
#                     cv2.putText(display_frame, f"{cls_name} {conf:.2f}",
#                                 (int(x1), int(y1)-6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)
#                 except:
#                     pass

#             # Draw face boxes
#             for f in faces:
#                 x1, y1, x2, y2 = f["bbox"]
#                 name = f["name"]
#                 cv2.rectangle(display_frame, (x1,y1), (x2,y2), (255,0,0), 2)
#                 cv2.putText(display_frame, name, (x1, y1-6),
#                             cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,0), 2)

#             cv2.imshow("YOLO + Face Recognition", display_frame)
#             if cv2.waitKey(1) & 0xFF == ord('q'):
#                 os._exit(0)

#             # ------------------------------------------------------------------
#             # 🟧 PUSH CONDITIONS
#             # ------------------------------------------------------------------

#             # Must have person
#             has_person = any((int(det[5]) == 0) for det in boxes)
#             if not has_person:
#                 continue

#             # Must have recognized face
#             recognized_faces = [f for f in faces if f["name"] != "Unknown"]
#             if not recognized_faces:
#                 continue

#             face = recognized_faces[0]
#             face_id = face["person_id"]

#             # Avoid duplicate push
#             if face_id == last_recognized_face_id:
#                 continue
#             last_recognized_face_id = face_id

#             # ------------------------------------------------------------------
#             # 🟩 PUSH EVENT TO EVO
#             # ------------------------------------------------------------------
#             event_wrapper = generate_event_object_from_yolo(
#                 target_id=target_id,
#                 frame=frame,
#                 detections=boxes,
#                 model_names=model_names,
#                 face_results=[face],
#                 include_snapshot=True,
#                 include_face_crops=False
#             )

#             try:
#                 service.trigger_external_service_event(event_wrapper.event)
#             except Exception as e:
#                 logger.exception("Failed to push event: %s", e)

#             await asyncio.sleep(frame_delay)


#     except Exception as e:
#         logger.exception("handle_service error: %s", e)

#     finally:
#         try: cap.release()
#         except: pass
#         try: cv2.destroyAllWindows()
#         except: pass
#         if hasattr(service, "close"):
#             try: await service.close()
#             except: pass

#         logger.info("handle_service finished for server_uid: %s", server_uid)


##########################################  working handle_service #####################################################
# ### yolo detect every frame, every frame face recognition and display 

# async def handle_service(controller: AppController, db_controller: DatabaseController, server_uid: str, registration_data):
#     service = ExternalService(controller, db_controller, server_uid, registration_data)
#     await service.connect()
#     logger.info(f"Connected to service for server UID: {server_uid}")

#     if not service.channels:
#         logger.error("No channels available for server UID: %s. Exiting.", server_uid)
#         return

#     channel = next((c for c in service.channels if c.get('enabled', True)), service.channels[0])
#     target_id = channel['id']
#     logger.info("Using channel ID=%s Title=%s", channel['id'], channel.get('title'))

#     # Load YOLO model
#     logger.info("Loading YOLO model: %s", YOLO_MODEL_PATH)
#     model = YOLO(YOLO_MODEL_PATH)
#     model_names = getattr(model, "names", None) or {}

#     # Initialize face recognizer (loads embeddings from DB)
#     face_recognizer = FaceRecognizer(threshold=1.8, database_url=FACE_DB_URL)

#     # Open video / stream
#     cap = cv2.VideoCapture(VIDEO_PATH)

#     if not cap.isOpened():
#         logger.error("Failed to open video/stream at path: %s", VIDEO_PATH)
#         return
#         # 🔥 Create window once
#     cv2.namedWindow("YOLO + Face Recognition", cv2.WINDOW_NORMAL)
#     cv2.resizeWindow("YOLO + Face Recognition", 900, 600)


#     fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
#     frame_delay = 1.0 / fps
#     last_event_time = 0.0

#     try:
#         while True:
#             ret, frame = cap.read()
#             if not ret:
#                 logger.info("End of video reached or read failed. Exiting loop.")
#                 break

#             # Run YOLO inference
#             try:
#                 results = model(frame)
#             except Exception as e:
#                 logger.exception("YOLO inference failed: %s", e)
#                 await asyncio.sleep(frame_delay)
#                 continue

#             boxes = []
#             if len(results) > 0:
#                 r = results[0]
#                 if hasattr(r, "boxes") and r.boxes is not None:
#                     try:
#                         boxes = r.boxes.data.tolist()
#                     except Exception:
#                         for b in r.boxes:
#                             boxes.append([float(b.x1), float(b.y1), float(b.x2), float(b.y2), float(b.conf), int(b.cls)])

#             # Run face recognition on current frame (fast path)
#             face_results = []
#             try:
#                 if INSIGHTFACE_AVAILABLE:
#                     # gather person boxes (we might use them later to crop)
#                     person_boxes = []
#                     for b in boxes:
#                         cls = int(b[5])
#                         cls_name = model_names.get(cls, str(cls)).lower()
#                         if cls_name == "person" or cls_name == "person".lower():
#                             person_boxes.append(b)

#                     # run full-frame face detection & recognition (InsightFace)
#                     faces = face_recognizer.detect_and_identify(frame)
#                     if faces:
#                         for f in faces:
#                             logger.info(
#                                 f"FACE: {f.get('name','Unknown')}  "
#                                 f"ID={f.get('person_id')}  "
#                                 f"Yaw={f.get('yaw',0):.1f}  "
#                                 f"BBox={f.get('bbox')}"
#                             )
#                     else:
#                         logger.info("FACE: none detected")

#                     face_results = faces
#                 else:
#                     face_results = []
#             except Exception:
#                 logger.exception("Face recognition failed, continuing without faces")

#             # If no detections and no faces, skip
#             if not boxes and not face_results:
#                 await asyncio.sleep(frame_delay)
#                 continue

#             # Throttle events
#             now = asyncio.get_event_loop().time()
#             if now - last_event_time < MIN_SECONDS_BETWEEN_EVENTS:
#                 # Still update display window (if required) even when skipping event push
#                 # draw and show below (see display section)
#                 # we still sleep to avoid busy loop
#                 # BUT we will still render the window so user can see live results
#                 pass
#             else:
#                 last_event_time = now

#             # === DISPLAY WINDOW ===
#             # Draw YOLO detections and face recognition results on a copy of the frame
#             display_frame = frame.copy()

#             # Draw YOLO boxes (green)
#             for det in boxes:
#                 try:
#                     x1, y1, x2, y2, conf, cls = det
#                     x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
#                     cls = int(cls)
#                     class_name = model_names.get(cls, str(cls))
#                     label = f"{class_name} {conf:.2f}"
#                     cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
#                     cv2.putText(display_frame, label, (x1, max(15, y1 - 6)),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
#                 except Exception:
#                     continue

#             # Draw face boxes & names (blue)
#             for f in face_results:
#                 try:
#                     x1, y1, x2, y2 = f["bbox"]
#                     name = f.get("name", "Unknown")
#                     yaw = f.get("yaw", 0.0)
#                     label = f"{name}"
#                     cv2.rectangle(display_frame, (int(x1), int(y1)), (int(x2), int(y2)), (255, 0, 0), 2)
#                     cv2.putText(display_frame, label, (int(x1), max(15, int(y1) - 6)),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
#                     # optionally show yaw
#                     cv2.putText(display_frame, f"yaw:{yaw:.1f}", (int(x1), int(y2) + 15),
#                                 cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
#                 except Exception:
#                     continue

#             # Show the window (non-blocking)
#             cv2.imshow("YOLO + Face Recognition", display_frame)
            
#             # WaitKey 1 to keep window responsive; check for 'q' to exit
#             key = cv2.waitKey(1) & 0xFF
#             if key == ord('q'):
#                 logger.info("Quit key pressed. Exiting.")
#                 try:
#                     cap.release()
#                 except Exception:
#                     pass
#                 cv2.destroyAllWindows()
#                 # Forcefully exit the whole process to stop asyncio tasks cleanly
#                 os._exit(0)

#             # If we are currently throttling (not time to send event), skip push/save but continue display
#             if now - last_event_time < 0:
#                 # shouldn't happen normally, but safe guard
#                 await asyncio.sleep(frame_delay)
#                 continue


#             # Only push event when a face is recognized
#             recognized_faces = [f for f in face_results if f.get("name") != "Unknown"]

#             if recognized_faces:
#                 # create event only for recognized faces
#                 event_wrapper = generate_event_object_from_yolo(
#                     target_id=target_id,
#                     frame=frame,
#                     detections=boxes,
#                     model_names=model_names,
#                     face_results=recognized_faces,    # only recognized ones
#                     include_snapshot=False,
#                     include_face_crops=False          # optional: disable face crops
#                 )

#                 try:
#                     service.trigger_external_service_event(event_wrapper.event)
#                     logger.info(f"📤 Sent recognized face event: {recognized_faces[0]['name']}")
#                 except Exception as e:
#                     logger.exception("Failed to trigger external service event: %s", e)

            
#             # Save to DB
#             try:
#                 es_event_db = EsEventDB(
#                     time=event_wrapper.event.time,
#                     time2=event_wrapper.unix_time_ms,
#                     server_uid=server_uid,
#                     service_id=service.service_id,
#                     channel_id=event_wrapper.event.targetId,
#                     text=event_wrapper.text
#                 )
#                 await save_event_to_db(es_event_db)
#             except Exception as e:
#                 logger.exception("Failed to save event to DB: %s", e)

#             await asyncio.sleep(frame_delay)

#     except asyncio.CancelledError:
#         logger.info("handle_service cancelled.")
#     except Exception as e:
#         logger.exception("Error in handle_service loop: %s", e)
#     finally:
#         try:
#             cap.release()
#         except Exception:
#             pass
#         try:
#             cv2.destroyAllWindows()
#         except Exception:
#             pass
#         if hasattr(service, "close"):
#             try:
#                 await service.close()
#             except Exception:
#                 pass
#         logger.info("handle_service finished for server_uid: %s", server_uid)
############################################## Working handle_service ###################################################


###########################################################  working code without face validation #####################

"""
app.py - YOLO + FaceRecognition runner
Loads servers from config, connects ExternalService, reads camera or MP4,
runs YOLO, runs face recognition (InsightFace + FAISS), merges metadata,
pushes events to EVO and saves to local DB.
"""

import asyncio
import sys
import os
import logging
import cv2
from ultralytics import YOLO

#### Recording 
import threading
import mss
from datetime import datetime

# Face recognizer dependencies
import numpy as np
try:
    from insightface.app import FaceAnalysis
    import faiss
    INSIGHTFACE_AVAILABLE = True
except Exception:
    INSIGHTFACE_AVAILABLE = False

from external_service import ExternalService
from app_controller import AppController
from db_controller import DatabaseController
from utils import read_registration_data
from utils.helper_utils import generate_event_object_from_yolo
from utils.es_dataclasses import EsEventDB

from ai_service.utils.face_validation import is_face_valid_for_recognition
from ai_service.core.identity_manager import IdentityManager

# Recording
import threading
import mss
import numpy as np
import cv2
from datetime import datetime


import queue
import time


# def start_screen_recording(window_title="YOLO + Face Recognition"):

#     import pygetwindow as gw

#     # --- Fixed save directory ---
#     SAVE_DIR = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video"
#     os.makedirs(SAVE_DIR, exist_ok=True)

#     # --- Locate window ---
#     try:
#         win = gw.getWindowsWithTitle(window_title)[0]
#     except:
#         print("❌ Window not found for recording:", window_title)
#         return

#     # Window area
#     x, y, w, h = win.left, win.top, win.width, win.height

#     # Save file path
#     filename = os.path.join(
#         SAVE_DIR,
#         f"{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.mp4"
#     )

#     fourcc = cv2.VideoWriter_fourcc(*"mp4v")
#     out = cv2.VideoWriter(filename, fourcc, 20.0, (w, h))

#     print(f"📁 Recording Folder: {SAVE_DIR}")
#     print(f"🎥 Recording started: {filename}")

#     def record():
#         import mss
#         with mss.mss() as sct:
#             while True:
#                 # Capture window area
#                 frame = np.array(sct.grab({
#                     "top": y,
#                     "left": x,
#                     "width": w,
#                     "height": h
#                 }))
#                 frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
#                 out.write(frame)

#                 # Stop when window is closed/minimized
#                 if not win.visible:
#                     print("🟡 Window no longer visible → stopping recording.")
#                     break

#         out.release()
#         print("🎥 Recording stopped and saved.")

#     # Start background recording thread
#     threading.Thread(target=record, daemon=True).start()


#################################################################

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logging.getLogger('http_api_requests').setLevel(logging.DEBUG)

# CONFIG
# VIDEO_PATH = "http://test:test@192.168.1.36:8080/video"
VIDEO_PATH = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\mnt\data\face.mp4"
YOLO_MODEL_PATH = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\yolov8n.pt"
# VIDEO_PATH = "http://test:test@192.168.1.36:8080/video"  # or a file path

MIN_SECONDS_BETWEEN_EVENTS = float(os.environ.get("MIN_SECONDS_BETWEEN_EVENTS", "30"))

FACE_DB_URL = os.environ.get("FACE_DB_URL", "postgresql://faceuser:facepass@localhost:5432/facedb")

class FaceRecognizer:

##################### Video Record #########################3
    # def create_video_from_frames(
    #     frames,
    #     output_path,
    #     fps=30.0,
    #     codec='mp4v'
    # ):
    #     if not frames:
    #         print("No frames provided")
    #         return False
    #     try:
    #         height, width = frames[0].shape[:2]
    #         fourcc = cv2.VideoWriter_fourcc(*codec)
    #         out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    #         for frame in frames:
    #             out.write(frame)
    #         out.release()
    #         print(f"Video saved to: {output_path}")
    #         return True
    #     except Exception as e:
    #         print(f"Failed to create video: {e}")
    #         return False

##########################################################

    def __init__(self, threshold=0.45, database_url: str = FACE_DB_URL):
        self.threshold = threshold
        if not INSIGHTFACE_AVAILABLE:
            logger.warning("InsightFace/faiss not available - face recognition disabled")
            self.app = None
            self.index = None
            self.metadata = None
            return

        self.app = FaceAnalysis(name="buffalo_l")
        self.app.prepare(ctx_id=0, det_size=(320, 320))

        self.index = None
        self.metadata = None
        if database_url:
            self._load_index_from_database(database_url)
        else:
            self._load_index_from_disk_fallback()

    def _load_index_from_database(self, database_url):
        try:
            from ai_service.core.support_ware.db_loader import DatabaseEmbeddingLoader
            loader = DatabaseEmbeddingLoader(database_url)
            embeddings, metadata = loader.load_all_embeddings()

            if len(embeddings) > 0 and len(metadata) > 0:
                dim = embeddings[0].shape[0]
                self.index = faiss.IndexFlatL2(dim)
                emb_array = np.vstack(embeddings).astype('float32')
                self.index.add(emb_array)

                self.metadata = {}
                for i, m in enumerate(metadata):
                    self.metadata[i] = m

                logger.info("Loaded %d face embeddings from DB", len(embeddings))
                return
            else:
                logger.info("No embeddings found in DB, face index empty")

        except Exception:
            logger.exception("Failed to load embeddings from database_url")

        self._load_index_from_disk_fallback()

    def _load_index_from_disk_fallback(self):
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        INDEX_PATH = os.path.join(BASE_DIR, "models/embeddings/index.faiss")
        META_PATH = os.path.join(BASE_DIR, "models/embeddings/people.npy")

        if os.path.exists(INDEX_PATH) and os.path.exists(META_PATH):
            try:
                self.index = faiss.read_index(INDEX_PATH)
                self.metadata = np.load(META_PATH, allow_pickle=True).item()
                logger.info("Loaded face index from disk with %d entries", len(self.metadata))
            except Exception:
                logger.exception("Failed to load faiss/index from disk")
                self.index = None
                self.metadata = None
        else:
            logger.info("No faiss index on disk; starting with empty index")
            self.index = None
            self.metadata = None


    def detect_and_identify(self, frame):
        if self.app is None:
            return []

        faces = self.app.get(frame)
        h, w = frame.shape[:2]  # Needed for validation
        results = []

        for face in faces:
            x1, y1, x2, y2 = face.bbox.astype(int)

            # Extract landmarks from InsightFace output
            landmarks = None
            try:
                if hasattr(face, "landmark_2d_106"):
                    lm = face.landmark_2d_106
                    landmarks = {
                        "left_eye": lm[38].tolist(),
                        "right_eye": lm[88].tolist(),
                        "nose": lm[52].tolist(),
                        "left_mouth": lm[76].tolist(),
                        "right_mouth": lm[82].tolist(),
                    }
            except:
                landmarks = None

            yaw = 0.0
            try:
                if hasattr(face, "pose") and face.pose is not None:
                    yaw = float(face.pose[0])
            except:
                yaw = 0.0

            # ---------------------------------------------
            # 🔥 FACE VALIDATION HERE
            # ---------------------------------------------
            valid = is_face_valid_for_recognition(
                x1, y1, x2, y2,
                frame_w=w,
                frame_h=h,
                landmarks=landmarks,
                yaw=yaw
            )

            if not valid:
                # Skip invalid faces
                continue

            # ---------------------------------------------
            # RECOGNITION (your original working logic)
            # ---------------------------------------------
            emb = face.normed_embedding.reshape(1, -1).astype("float32")

            name = "Unknown"
            person_id = None

            if self.index is not None:
                distances, indices = self.index.search(emb, 1)
                distance = distances[0][0]
                idx = indices[0][0]

                print(
                    "\n--- FACE MATCH DEBUG ---",
                    "\nDistance:", distance,
                    "\nThreshold:", self.threshold,
                    "\nMatched Index:", idx,
                    "\nMetadata:", self.metadata.get(idx),
                    "\n------------------------"
                )

                if distance < self.threshold:
                    meta = self.metadata.get(idx)
                    if meta:
                        name = meta.get("name", "Unknown")
                        person_id = meta.get("person_id")

            results.append({
                "bbox": (x1, y1, x2, y2),
                "name": name,
                "person_id": person_id,
                "yaw": yaw
            })

        return results 
    
##########################################################################  
    async def save_event_to_db(event: EsEventDB):
        async with DatabaseController('events.db') as db:
            await db.insert_event(event)




##################### updated code for test #############################
async def handle_service(controller: AppController, db_controller: DatabaseController, server_uid: str, registration_data):
    service = ExternalService(controller, db_controller, server_uid, registration_data)
    await service.connect()
    logger.info(f"Connected to service for server UID: {server_uid}")

    if not service.channels:
        logger.error("No channels available for server UID: %s. Exiting.", server_uid)
        return

    channel = next((c for c in service.channels if c.get('enabled', True)), service.channels[0])
    target_id = channel['id']
    logger.info("Using channel ID=%s Title=%s", channel['id'], channel.get('title'))

    # Load YOLO model
    logger.info("Loading YOLO model: %s", YOLO_MODEL_PATH)
    model = YOLO(YOLO_MODEL_PATH)
    model_names = getattr(model, "names", None) or {}

    # Initialize face recognizer
    face_recognizer = FaceRecognizer(threshold=0.9, database_url=FACE_DB_URL)

    # Open video
    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        logger.error("Failed to open video/stream at path: %s", VIDEO_PATH)
        return
    
 

    # Display window
    cv2.namedWindow("YOLO + Face Recognition", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("YOLO + Face Recognition", 900, 600)

    # video recording 
    await asyncio.sleep(2)  # small delay ensures window is created

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frame_delay = 1.0 / fps
    last_event_time = 0.0

    # ---------------------------------------
    # NEW: Frame intervals
    # ---------------------------------------
    YOLO_FRAME_INTERVAL = 20
    FACE_FRAME_INTERVAL = 20

    frame_counter = 0
    last_person_boxes = []
    last_face_results = []
    last_recognized_face_id = None



##############################################################

    # ---------------------------------------
    # NEW: Initialize video recording writer
    # ---------------------------------------
    record_output_dir = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video"
    os.makedirs(record_output_dir, exist_ok=True)

    record_filename = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".mp4"
    record_output_path = os.path.join(record_output_dir, record_filename)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    record_writer = cv2.VideoWriter(
        record_output_path,
        fourcc,
        fps,    # SAME FPS → No fast-forwarding
        (
            int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        )
    )

    print(f"🎥 Recording to: {record_output_path}")

    # ALWAYS record every frame
    RECORD_FRAME_INTERVAL = 1


#################################################################3

    # # ---------------------------------------
    # # NEW: Initialize video recording writer
    # # ---------------------------------------
    # record_output_dir = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video"
    # os.makedirs(record_output_dir, exist_ok=True)

    # record_filename = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".mp4"
    # record_output_path = os.path.join(record_output_dir, record_filename)

    # fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    # record_writer = cv2.VideoWriter(record_output_path, fourcc, fps, 
    #                                 (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
    #                                 int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))))

    # print(f"🎥 Recording to: {record_output_path}")

    # Frame interval for recording
    # RECORD_FRAME_INTERVAL = 1    # smooth  FPS
##########################################################################
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.info("End of video reached or read failed. Exiting loop.")
                break

            frame_counter += 1

            # Create a fresh annotated frame
            display_frame = frame.copy()

            # ---------------------------------------
            # YOLO every N frames
            # ---------------------------------------
            if frame_counter % YOLO_FRAME_INTERVAL == 0:
                try:
                    results = model(frame)
                    boxes = results[0].boxes.data.tolist() if results and hasattr(results[0], "boxes") else []
                except Exception:
                    boxes = last_person_boxes
            else:
                boxes = last_person_boxes

            # Filter PERSON boxes
            person_boxes = [
                b for b in boxes
                if model_names.get(int(b[5]), "").lower() == "person" or int(b[5]) == 0
            ]
            last_person_boxes = person_boxes

            # ---------------------------------------
            # Draw PERSON boxes on display_frame
            # ---------------------------------------
            for det in person_boxes:
                x1, y1, x2, y2, conf, cls = det
                cv2.rectangle(display_frame, (int(x1),int(y1)), (int(x2),int(y2)), (0,255,0), 2)
                cv2.putText(display_frame, f"person {conf:.2f}", (int(x1), int(y1)-6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

            # ---------------------------------------
            # FACE recognition every N frames
            # ---------------------------------------
            if frame_counter % FACE_FRAME_INTERVAL == 0:
                try:
                    face_results = face_recognizer.detect_and_identify(frame)
                    last_face_results = face_results
                except Exception:
                    face_results = last_face_results
            else:
                face_results = last_face_results

            # Draw FACE boxes
            for f in face_results:
                x1, y1, x2, y2 = f["bbox"]
                name = f["name"]
                cv2.rectangle(display_frame, (x1,y1), (x2,y2), (255,0,0), 2)
                cv2.putText(display_frame, name, (x1, y1-6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,0), 2)

            # ---------------------------------------
            # ALWAYS RECORD THE ANNOTATED FRAME
            # ---------------------------------------
            try:
                record_writer.write(display_frame)
            except Exception as e:
                print("Recording error:", e)

            # ---------------------------------------
            # SHOW WINDOW
            # ---------------------------------------
            cv2.imshow("YOLO + Face Recognition", display_frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                os._exit(0)

            # ---------------------------------------
            # EVENT LOGIC (unchanged)
            # ---------------------------------------
            recognized_faces = [f for f in face_results if f["name"] != "Unknown"]

            if not recognized_faces:
                await asyncio.sleep(frame_delay)
                continue

            face = recognized_faces[0]
            face_id = face["person_id"]

            if face_id == last_recognized_face_id:
                await asyncio.sleep(frame_delay)
                continue

            last_recognized_face_id = face_id

            event_wrapper = generate_event_object_from_yolo(
                target_id=target_id,
                frame=frame,
                detections=person_boxes,
                model_names=model_names,
                face_results=[face],
                include_snapshot=True,
                include_face_crops=False
            )

            try:
                service.trigger_external_service_event(event_wrapper.event)
                logger.info(f"📤 Sent event: {face['name']}")
            except Exception as e:
                logger.exception("Failed to trigger external service event: %s", e)

            await asyncio.sleep(frame_delay)

#######################################################################
    # try:
    #     while True:
    #         ret, frame = cap.read()
    #         if not ret:
    #             logger.info("End of video reached or read failed. Exiting loop.")
    #             break

    #         frame_counter += 1

    #         # ---------------------------------------
    #         # YOLO every N frames (unchanged)
    #         # ---------------------------------------
    #         if frame_counter % YOLO_FRAME_INTERVAL == 0:
    #             try:
    #                 results = model(frame)
    #                 boxes = results[0].boxes.data.tolist() if results and hasattr(results[0], "boxes") else []
    #             except Exception:
    #                 boxes = last_person_boxes
    #         else:
    #             boxes = last_person_boxes

    #         # Filter PERSON boxes
    #         person_boxes = [
    #             b for b in boxes
    #             if model_names.get(int(b[5]), "").lower() == "person" or int(b[5]) == 0
    #         ]
    #         last_person_boxes = person_boxes

    #         # ---------------------------------------
    #         # ALWAYS RECORD EVERY FRAME – SMOOTH VIDEO
    #         # ---------------------------------------
    #         try:
    #             record_writer.write(frame)
    #         except Exception as e:
    #             print("Recording error:", e)

    #         # If no person, still show window and continue
    #         if not person_boxes:
    #             cv2.imshow("YOLO + Face Recognition", frame)
    #             cv2.waitKey(1)
    #             await asyncio.sleep(frame_delay)
    #             continue

    #         # ---------------------------------------
    #         # Face recognition every N frames
    #         # ---------------------------------------
    #         if frame_counter % FACE_FRAME_INTERVAL == 0:
    #             try:
    #                 face_results = face_recognizer.detect_and_identify(frame)
    #                 last_face_results = face_results
    #             except Exception:
    #                 face_results = last_face_results
    #         else:
    #             face_results = last_face_results

    #         recognized_faces = [f for f in face_results if f["name"] != "Unknown"]

    #         # Display annotated frame
    #         display_frame = frame.copy()

    #         for det in person_boxes:
    #             x1, y1, x2, y2, conf, cls = det
    #             cv2.rectangle(display_frame, (int(x1), int(y1)), (int(x2), int(y2)), (0,255,0), 2)
    #             cv2.putText(display_frame, f"person {conf:.2f}", (int(x1), int(y1)-6),
    #                         cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

    #         for f in face_results:
    #             x1, y1, x2, y2 = f["bbox"]
    #             name = f["name"]
    #             cv2.rectangle(display_frame, (x1, y1), (x2, y2), (255,0,0), 2)
    #             cv2.putText(display_frame, name, (x1, y1-6),
    #                         cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,0), 2)

    #         cv2.imshow("YOLO + Face Recognition", display_frame)
    #         if cv2.waitKey(1) & 0xFF == ord('q'):
    #             os._exit(0)

    #         # Skip event if no recognized face
    #         if not recognized_faces:
    #             await asyncio.sleep(frame_delay)
    #             continue

    #         face = recognized_faces[0]
    #         face_id = face["person_id"]

    #         if face_id == last_recognized_face_id:
    #             await asyncio.sleep(frame_delay)
    #             continue

    #         last_recognized_face_id = face_id

    #         # Send event
    #         event_wrapper = generate_event_object_from_yolo(
    #             target_id=target_id,
    #             frame=frame,
    #             detections=person_boxes,
    #             model_names=model_names,
    #             face_results=[face],
    #             include_snapshot=True,
    #             include_face_crops=False
    #         )

    #         try:
    #             service.trigger_external_service_event(event_wrapper.event)
    #             logger.info(f"📤 Sent event: {face['name']}")
    #         except Exception as e:
    #             logger.exception("Failed to trigger external service event: %s", e)

    #         await asyncio.sleep(frame_delay)


################################################################################3
#     try:
#         while True:
#             ret, frame = cap.read()
#             if not ret:
#                 logger.info("End of video reached or read failed. Exiting loop.")
#                 break

#             frame_counter += 1

#             # ---------------------------------------
#             # NEW: YOLO every N frames
#             # ---------------------------------------
#             if frame_counter % YOLO_FRAME_INTERVAL == 0:
#                 try:
#                     results = model(frame)
#                     boxes = results[0].boxes.data.tolist() if results and hasattr(results[0], "boxes") else []
#                 except Exception:
#                     boxes = last_person_boxes
#             else:
#                 boxes = last_person_boxes

#             # ---------------------------------------
#             # NEW: Filter only PERSON detections
#             # ---------------------------------------
#             person_boxes = [
#                 b for b in boxes
#                 if model_names.get(int(b[5]), "").lower() == "person" or int(b[5]) == 0
#             ]

#             last_person_boxes = person_boxes

#             # If no person detected, skip face recognition + skip event
#             if not person_boxes:
#                 # Still show window
#                 cv2.imshow("YOLO + Face Recognition", frame)
#                 cv2.waitKey(1)
#                 await asyncio.sleep(frame_delay)
#                 continue

#             # ---------------------------------------
#             # NEW: Face recognition only when PERSON found
#             # ---------------------------------------
#             if frame_counter % FACE_FRAME_INTERVAL == 0:
#                 try:
#                     face_results = face_recognizer.detect_and_identify(frame)
#                     last_face_results = face_results
#                 except Exception:
#                     face_results = last_face_results
#             else:
#                 face_results = last_face_results

#             # Recognized faces only
#             recognized_faces = [f for f in face_results if f["name"] != "Unknown"]

#             # ---------------------------------------
#             # DISPLAY WINDOW (unchanged, but only person boxes shown)
#             # ---------------------------------------
#             recorded_frames = []

#             display_frame = frame.copy()

#             # Draw PERSON boxes (green)
#             for det in person_boxes:
#                 x1, y1, x2, y2, conf, cls = det
#                 cv2.rectangle(display_frame, (int(x1),int(y1)), (int(x2),int(y2)), (0,255,0), 2)
#                 cv2.putText(display_frame, f"person {conf:.2f}", (int(x1), int(y1)-6),
#                             cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

#             # Draw faces (blue)
#             for f in face_results:
#                 x1, y1, x2, y2 = f["bbox"]
#                 name = f["name"]
#                 cv2.rectangle(display_frame, (x1,y1), (x2,y2), (255,0,0), 2)
#                 cv2.putText(display_frame, name, (x1, y1-6),
#                             cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,0), 2)
                

#             # ---------------------------------------
#             # NEW: RECORD EVERY Nth FRAME
#             # ---------------------------------------
#             if frame_counter % RECORD_FRAME_INTERVAL == 0:
#                 try:
#                     record_writer.write(display_frame)
#                 except Exception as e:
#                     print("Recording error:", e)

# #####################################################################3
#             cv2.imshow("YOLO + Face Recognition", display_frame)
#             if cv2.waitKey(1) & 0xFF == ord('q'):
#                 os._exit(0)

#             # ---------------------------------------
#             # NEW: Skip if no recognized face
#             # ---------------------------------------
#             if not recognized_faces:
#                 await asyncio.sleep(frame_delay)
#                 continue

#             face = recognized_faces[0]
#             face_id = face["person_id"]

#             # ---------------------------------------
#             # NEW: Skip if same person already pushed
#             # ---------------------------------------
#             if face_id == last_recognized_face_id:
#                 await asyncio.sleep(frame_delay)
#                 continue

#             # Update last recognized
#             last_recognized_face_id = face_id

#             # ---------------------------------------
#             # PUSH EVENT (unchanged)
#             # ---------------------------------------
#             event_wrapper = generate_event_object_from_yolo(
#                 target_id=target_id,
#                 frame=frame,
#                 detections=person_boxes,
#                 model_names=model_names,
#                 face_results=[face],
#                 include_snapshot=True,
#                 include_face_crops=False
#             )

#             try:
#                 service.trigger_external_service_event(event_wrapper.event)
#                 logger.info(f"📤 Sent event: {face['name']}")
#             except Exception as e:
#                 logger.exception("Failed to trigger external service event: %s", e)

#             await asyncio.sleep(frame_delay)

    except Exception as e:
        logger.exception("Error in handle_service loop: %s", e)

    # finally:
    #     cap.release()
    #     cv2.destroyAllWindows()
    #     if hasattr(service, "close"):
    #         await service.close()


    # finally:
    #     # Release video input
    #     cap.release()

    #     # Release recording writer if used
    #     try:
    #         if 'record_writer' in locals() and record_writer is not None:
    #             record_writer.release()
    #             print(f"🎥 Recording saved: {record_output_path}")
    #     except Exception as e:
    #         print("Error closing record_writer:", e)

    #     # Close OpenCV windows
    #     try:
    #         cv2.destroyAllWindows()
    #     except Exception:
    #         pass

    #     # Close external service connection
    #     if hasattr(service, "close"):
    #         try:
    #             await service.close()
    #         except Exception as e:
    #             print("Service close error:", e)

    finally:
        cap.release()

        try:
            if record_writer is not None:
                record_writer.release()
                print(f"🎥 Recording saved: {record_output_path}")
        except Exception as e:
            print("Error closing record_writer:", e)

        try:
            cv2.destroyAllWindows()
        except Exception:
            pass

        if hasattr(service, "close"):
            try:
                await service.close()
            except Exception as e:
                print("Service close error:", e)




async def main():
    app_controller = AppController()
    db_controller = DatabaseController("events.db")

    servers_config = app_controller.get_servers()
    registration_data = read_registration_data()

    tasks = []
    for server_cfg in servers_config:
        if not server_cfg.get("enabled", True):
            continue
        server_uid = server_cfg.get("uid")
        if not server_uid:
            logger.warning("Server config missing uid, skipping: %s", server_cfg)
            continue
        tasks.append(handle_service(app_controller, db_controller, server_uid, registration_data))

    if not tasks:
        logger.error("No enabled servers found in config.json. Exiting.")
        return

    await asyncio.gather(*tasks)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application interrupted by user. Exiting.")
        try:
            cv2.destroyAllWindows()
        except Exception:
            pass
        sys.exit(0)





