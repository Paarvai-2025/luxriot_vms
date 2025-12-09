
#################################################################################33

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

# Add these imports at top of file (if not already present)
import time

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logging.getLogger('http_api_requests').setLevel(logging.DEBUG)

# CONFIG
# VIDEO_PATH = "http://test:test@192.168.1.36:8080/video"

VIDEO_PATH=r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video\face.mp4"
# VIDEO_PATH = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\mnt\data\face.mp4"
YOLO_MODEL_PATH = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\yolov8n.pt"
# VIDEO_PATH = "http://test:test@192.168.1.36:8080/video"  # or a file path

MIN_SECONDS_BETWEEN_EVENTS = float(os.environ.get("MIN_SECONDS_BETWEEN_EVENTS", "30"))

FACE_DB_URL = os.environ.get("FACE_DB_URL", "postgresql://faceuser:facepass@localhost:5432/facedb")

class FaceRecognizer:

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
    
async def save_event_to_db(event: EsEventDB):
    async with DatabaseController('events.db') as db:
        await db.insert_event(event)
# -------------------------------------------------------------------------
# InferenceWorker - runs YOLO + FaceRecognition in a background thread.
# Places latest results into thread-safe attributes for main loop to read.
# -------------------------------------------------------------------------
class InferenceWorker(threading.Thread):
    def __init__(
        self,
        model,
        model_names,
        face_recognizer,
        yolo_frame_interval=20,
        face_frame_interval=20,
        queue_maxsize=3
    ):
        super().__init__(daemon=True)
        self.model = model
        self.model_names = model_names or {}
        self.face_recognizer = face_recognizer
        self.yolo_interval = max(1, int(yolo_frame_interval))
        self.face_interval = max(1, int(face_frame_interval))

        # input queue - main thread pushes raw frames here
        self.in_q = queue.Queue(maxsize=queue_maxsize)

        # thread-safe result & lock
        self.lock = threading.Lock()
        self.latest_yolo_boxes = []
        self.latest_person_boxes = []
        self.latest_face_results = []
        self.last_frame_index = 0
        self._stop = threading.Event()

        # internal counters for intervals
        self._counter = 0

    def stop(self):
        self._stop.set()

    def submit_frame(self, frame, frame_index):
        """Attempt to queue frame for inference. Non-blocking: drop if full."""
        try:
            self.in_q.put_nowait((frame.copy(), int(frame_index)))
        except queue.Full:
            # drop frame if worker is busy
            pass

    def get_latest(self):
        """Return snapshot of latest results (tuple)."""
        with self.lock:
            return list(self.latest_yolo_boxes), list(self.latest_person_boxes), list(self.latest_face_results), int(self.last_frame_index)

    def run(self):
        while not self._stop.is_set():
            try:
                item = self.in_q.get(timeout=0.2)
            except queue.Empty:
                continue

            frame, frame_index = item
            self._counter = frame_index  # use frame index as 'time'

            # Run YOLO on the frame only if this frame index obeys interval
            yolo_boxes = self.latest_yolo_boxes
            if (frame_index % self.yolo_interval) == 0:
                try:
                    results = self.model(frame)
                    if results and hasattr(results[0], "boxes"):
                        yolo_boxes = results[0].boxes.data.tolist()
                    else:
                        yolo_boxes = []
                except Exception:
                    # keep previous boxes on failure
                    yolo_boxes = self.latest_yolo_boxes

            # Filter PERSON boxes
            person_boxes = [
                b for b in yolo_boxes
                if (self.model_names.get(int(b[5]), "").lower() == "person") or int(b[5]) == 0
            ]

            # Run face recognition only when person boxes exist and at interval
            face_results = self.latest_face_results
            if person_boxes and (frame_index % self.face_interval) == 0 and self.face_recognizer is not None:
                try:
                    face_results = self.face_recognizer.detect_and_identify(frame)
                except Exception:
                    face_results = self.latest_face_results

            # update shared state
            with self.lock:
                self.latest_yolo_boxes = yolo_boxes
                self.latest_person_boxes = person_boxes
                self.latest_face_results = face_results
                self.last_frame_index = frame_index

            # mark task done
            try:
                self.in_q.task_done()
            except Exception:
                pass

        # worker stopping: drain queue quickly (best-effort)
        while not self.in_q.empty():
            try:
                self.in_q.get_nowait()
                self.in_q.task_done()
            except Exception:
                break

# -------------------------------------------------------------------------
# Updated handle_service that uses InferenceWorker
# Paste/replace your existing handle_service(...) with this
# -------------------------------------------------------------------------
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
    # cv2.namedWindow("YOLO + Face Recognition", cv2.WINDOW_NORMAL)
    # cv2.resizeWindow("YOLO + Face Recognition", 900, 600)

    # small delay ensures window is created
    await asyncio.sleep(0.5)

    # Video/recording setup
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frame_delay = 1.0 / fps
    last_event_time = 0.0

    # Configure intervals (these can be tuned or read from env)
    YOLO_FRAME_INTERVAL = 20    # inference every N frames (YOLO)
    FACE_FRAME_INTERVAL = 5    # face recognition every N frames
    RECORD_FRAME_INTERVAL = 1   # recording every frame -> smooth video

    # Create inference worker and start it
    worker = InferenceWorker(
        model=model,
        model_names=model_names,
        face_recognizer=face_recognizer,
        yolo_frame_interval=YOLO_FRAME_INTERVAL,
        face_frame_interval=FACE_FRAME_INTERVAL,
        queue_maxsize=3
    )
    worker.start()
    logger.info("InferenceWorker started (background)")
###################################################
    # # recording writer (record every display frame)
    # record_output_dir = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video"
    # os.makedirs(record_output_dir, exist_ok=True)
    # record_filename = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".mp4"
    # record_output_path = os.path.join(record_output_dir, record_filename)
    # fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    # record_writer = cv2.VideoWriter(
    #     record_output_path,
    #     fourcc,
    #     fps,
    #     (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    # )
    # logger.info(f"🎥 Recording to: {record_output_path}")
#############################################################
    frame_counter = 0
    last_person_boxes = []
    last_face_results = []
    last_recognized_face_id = None

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.info("End of video reached or read failed. Exiting loop.")
                break

            frame_counter += 1

            # Submit frame to background inference worker (non-blocking, drop when busy)
            worker.submit_frame(frame, frame_counter)

            # Get latest inference snapshot (fast)
            yolo_boxes, person_boxes, face_results, last_idx = worker.get_latest()
            # if last_idx is None:
            #     person_boxes = last_person_boxes
            #     face_results = last_face_results

            # Always record the raw frame (or annotated frame below) to ensure full-length video
            # We'll annotate display_frame and write annotated frames so output has boxes.
            display_frame = frame.copy()

            # Draw PERSON boxes (green)
            try:
                for det in person_boxes:
                    x1, y1, x2, y2, conf, cls = det
                    cv2.rectangle(display_frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
                    cv2.putText(display_frame, f"person {conf:.2f}", (int(x1), int(y1) - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            except Exception:
                pass


                        # Draw faces with color based on type
            try:
                for f in face_results:
                    x1, y1, x2, y2 = f["bbox"]
                    name = f.get("name", "Unknown")
                    status = f.get("status", "").lower() if f.get("status") else ""

                    # --- COLOR LOGIC ---
                    if status == "blocked":
                        color = (0, 0, 255)          # red
                    elif name != "Unknown":
                        color = (255, 0, 0)          # blue (known person)
                    else:
                        color = (0, 255, 255)        # yellow (unknown)

                    # Draw rectangle + label
                    cv2.rectangle(display_frame,
                                (int(x1), int(y1)),
                                (int(x2), int(y2)),
                                color, 2)

                    cv2.putText(display_frame,
                                name,
                                (int(x1), int(y1) - 6),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.6,
                                color,
                                2)
            except Exception:
                pass

####################################################
            # # Draw faces (blue)
            # try:
            #     for f in face_results:
            #         x1, y1, x2, y2 = f["bbox"]
            #         name = f.get("name", "Unknown")
            #         cv2.rectangle(display_frame, (int(x1), int(y1)), (int(x2), int(y2)), (255, 0, 0), 2)
            #         cv2.putText(display_frame, name, (int(x1), int(y1) - 6),
            #                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
            # except Exception:
            #     pass
################################### recording
            # # Write every frame to recording (ensures full-length)
            # try:
            #     if RECORD_FRAME_INTERVAL <= 1 or (frame_counter % RECORD_FRAME_INTERVAL == 0):
            #         record_writer.write(display_frame)
            # except Exception as e:
            #     logger.exception("Recording write error: %s", e)
###################################

            # Update last cached values
            last_person_boxes = person_boxes
            last_face_results = face_results

            # # Show the GUI (non-blocking)
            # cv2.imshow("YOLO + Face Recognition", display_frame)
            # if cv2.waitKey(1) & 0xFF == ord('q'):
            #     logger.info("Quit key pressed. Exiting.")
            #     break

            # Event push logic (same as before, but use latest face_results)
            # Recognized faces only
            recognized_faces = [f for f in face_results if f.get("name", "Unknown") != "Unknown"]

            if not recognized_faces:
                # wait small amount and continue
                await asyncio.sleep(frame_delay)
                continue

            face = recognized_faces[0]
            face_id = face.get("person_id")

            # Duplicate-suppression: if same person we recently pushed, skip
            if face_id is not None and face_id == last_recognized_face_id:
                await asyncio.sleep(frame_delay)
                continue

            # Throttle events by MIN_SECONDS_BETWEEN_EVENTS
            now = asyncio.get_event_loop().time()
            if now - last_event_time < MIN_SECONDS_BETWEEN_EVENTS:
                await asyncio.sleep(frame_delay)
                continue

            last_event_time = now
            last_recognized_face_id = face_id

            # create event and push (same as your original code)
            event_wrapper = generate_event_object_from_yolo(
                target_id=target_id,
                frame=display_frame,
                detections=yolo_boxes,
                model_names=model_names,
                face_results=[face],
                include_snapshot=True,
                include_face_crops=False
            )

                        # ------------------------------------------------------------
            # DEBUG: PRINT METADATA OBJECTS SENT TO EVO
            # ------------------------------------------------------------
            logger.info("---- METADATA OBJECTS SENT TO EVO ----")
            for m in event_wrapper.event.metadataObjects:
                logger.info(
                    f"CLASS={m.className}, "
                    f"BOX=({m.x:.3f}, {m.y:.3f}, {m.width:.3f}, {m.height:.3f}), "
                    f"kind={m.kind}"
                )
            logger.info("---- END METADATA ----")

            try:
                service.trigger_external_service_event(event_wrapper.event)
                logger.info(f"📤 Sent event: {face.get('name')}")
            except Exception as e:
                logger.exception("Failed to trigger external service event: %s", e)

            # optionally save to DB (same as before)
            try:
                es_event_db = EsEventDB(
                    time=event_wrapper.event.time,
                    time2=event_wrapper.unix_time_ms,
                    server_uid=server_uid,
                    service_id=service.service_id,
                    channel_id=event_wrapper.event.targetId,
                    text=event_wrapper.text
                )
                await save_event_to_db(es_event_db)
            except Exception:
                logger.exception("Failed to save event to DB")

            # yield a bit to the event loop
            await asyncio.sleep(frame_delay)

    except asyncio.CancelledError:
        logger.info("handle_service cancelled.")
    except Exception as e:
        logger.exception("Error in handle_service loop: %s", e)
    finally:
        # stop background worker
        try:
            if worker is not None:
                worker.stop()
                worker.join(timeout=1.0)
        except Exception:
            pass

        # Release capture and recording writer
        try:
            cap.release()
        except Exception:
            pass
        #################### recording ##########
        # try:
        #     if 'record_writer' in locals() and record_writer is not None:
        #         record_writer.release()
        #         logger.info(f"🎥 Recording saved: {record_output_path}")
        # except Exception:
        #     pass
        #################### recording ##########

        try:
            cv2.destroyAllWindows()
        except Exception:
            pass

        if hasattr(service, "close"):
            try:
                await service.close()
            except Exception:
                pass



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

