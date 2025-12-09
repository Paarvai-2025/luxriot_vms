# # # import asyncio
# # # import sys

# # # from external_service import ExternalService
# # # from app_controller import AppController
# # # from db_controller import DatabaseController
# # # from utils import read_registration_data
# from utils import generate_event_object

# # # from utils.es_dataclasses import EsEventDB

# # # import logging

# # # # Set logging level to DEBUG. Available levels are DEBUG, INFO, WARNING, ERROR, CRITICAL
# # # logging.basicConfig(level=logging.INFO)
# # # logger = logging.getLogger(__name__)

# # # logging.getLogger('external_service').setLevel(logging.INFO)
# # # logging.getLogger('app_controller').setLevel(logging.INFO)
# # # logging.getLogger('http_api_requests').setLevel(logging.DEBUG)


# # # async def save_event_to_db(event: EsEventDB):
# # #     async with DatabaseController('events.db') as db:
# # #         await db.insert_event(event)


# # # async def handle_service(controller: AppController, db: DatabaseController, server_uid: str, registration_data):
# # #     service = ExternalService(
# # #         controller,
# # #         db,
# # #         server_uid,
# # #         registration_data
# # #     )
# # #     await service.connect()

# # #     logger.info(f"Connected to service for server UID: {server_uid}")

# # #     # Check if there are any channels available
# # #     if not service.channels:
# # #         logger.error(
# # #             "No channels available for server UID: %s. Exiting.", server_uid)
# # #         return  # Exit the handle_service function

# # #     print(f"List of channels: {service.channels}")
# # #     # print each channel separately
# # #     for channel in service.channels:
# # #         print(f"Channel ID: {channel['id']}, Title: {channel['title']}")
# # #         print(f"Channel enabled: {channel['enabled']}")
# # #         print("---")

# # #     # Testing the event emitter
# # #     try:
# # #         while True:
# # #             # use random channel ID for testing from the list of channels, get channel['id'] from service.channels
# # #             # Proceed with random channel selection
# # #             import random
# # #             random_channel = random.choice(service.channels)
# # #             ch_id = random_channel['id']
# # #             print(
# # #                 f"Using random channel: ID={ch_id}, Title={random_channel['title']}")

# # #             data = generate_event_object(ch_id)

# # #             # Create an event object to be saved to the database
# # #             es_event_db = EsEventDB(
# # #                 time=data.event.time,
# # #                 time2=data.unix_time_ms,
# # #                 server_uid=server_uid,
# # #                 service_id=service.service_id,
# # #                 channel_id=data.event.targetId,
# # #                 text=data.text
# # #             )

# # #             # Send event to VMS server as an External Service event
# # #             service.trigger_external_service_event(data.event)

# # #             await save_event_to_db(es_event_db)  # Save event to database

# # #             await asyncio.sleep(1)

# # #     except asyncio.CancelledError:
# # #         print("Service cancelled.")
# # #     except Exception as e:
# # #         print(f"Error during sending events - {e}")
# # #     finally:
# # #         try:
# # #             await service.close()
# # #             print("Connection closed.")
# # #         except Exception as e:
# # #             print(f"Error closing connection - {e}")


# # # async def main():
# # #     app_controller = AppController()  # Singleton instance
# # #     db_controller = DatabaseController("events.db")  # Singleton instance

# # #     servers_config = app_controller.get_servers()
# # #     registration_data = read_registration_data()

# # #     print("Configuration loaded:", servers_config, "\n")

# # #     tasks = [
# # #         handle_service(app_controller, db_controller,
# # #                        server_config['uid'], registration_data)
# # #         for server_config in servers_config
# # #         if server_config['enabled']
# # #     ]
# # #     await asyncio.gather(*tasks)

# # # if __name__ == "__main__":
# # #     try:
# # #         asyncio.run(main())
# # #     except KeyboardInterrupt:
# # #         print("Application interrupted by user.")
# # #         sys.exit(0)


# # #####################################  using yolo model #######################

# # """
# # app.py - Full YOLO mode runner
# # Loads servers from config, connects ExternalService, reads MP4, runs YOLO,
# # converts detections to EsEvent via helper_utils.generate_event_object_from_yolo,
# # pushes event to EVO, and saves event to local DB.
# # """

# # import asyncio
# # import sys
# # import os
# # import logging
# # import cv2
# # from ultralytics import YOLO

# # from external_service import ExternalService
# # from app_controller import AppController
# # from db_controller import DatabaseController
# # from utils import read_registration_data
# # from utils.helper_utils import generate_event_object_from_yolo
# # from utils.es_dataclasses import EsEventDB

# # # Logging
# # logging.basicConfig(level=logging.INFO)
# # logger = logging.getLogger(__name__)
# # logging.getLogger('http_api_requests').setLevel(logging.DEBUG)

# # # Constants - change these as needed
# # VIDEO_PATH = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\mnt\data\video.mp4"
# # # VIDEO_PATH = "http://test:test@192.168.1.36:8080/video"

# # # YOLO_MODEL_PATH = os.environ.get("yolov8n.pt")
# # YOLO_MODEL_PATH = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\yolov8n.pt"

# # MIN_SECONDS_BETWEEN_EVENTS = float(os.environ.get("MIN_SECONDS_BETWEEN_EVENTS", "0.5"))
# # # Consider lowering event frequency or dedup rules in production

# # async def save_event_to_db(event: EsEventDB):
# #     async with DatabaseController('events.db') as db:
# #         await db.insert_event(event)


# # async def handle_service(controller: AppController, db_controller: DatabaseController, server_uid: str, registration_data):
# #     """
# #     Connects to EVO for `server_uid`, opens VIDEO_PATH and streams YOLO events for the first channel.
# #     If multiple channels exist, it uses the first channel as the target id (modify if you want channel-per-file).
# #     """
# #     service = ExternalService(controller, db_controller, server_uid, registration_data)
# #     await service.connect()
# #     logger.info(f"Connected to service for server UID: {server_uid}")

# #     # Validate channels
# #     if not service.channels:
# #         logger.error("No channels available for server UID: %s. Exiting.", server_uid)
# #         return

# #     # For simplicity, use the first enabled channel in config
# #     channel = next((c for c in service.channels if c.get('enabled', True)), service.channels[0])
# #     target_id = channel['id']
# #     logger.info("Using channel ID=%s Title=%s", channel['id'], channel.get('title'))

# #     # Load YOLO model once per service/task (model load is relatively heavy)
# #     logger.info("Loading YOLO model: %s", YOLO_MODEL_PATH)
# #     model = YOLO(YOLO_MODEL_PATH)
# #     model_names = getattr(model, "names", None) or {}

# #     # Open video
# #     cap = cv2.VideoCapture(VIDEO_PATH)
# #     if not cap.isOpened():
# #         logger.error("Failed to open video at path: %s", VIDEO_PATH)
# #         return

# #     fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
# #     frame_delay = 1.0 / fps

# #     last_event_time = 0.0

# #     try:
# #         while True:
# #             ret, frame = cap.read()
# #             if not ret:
# #                 logger.info("End of video reached or read failed. Exiting loop.")
# #                 break

# #             # Run inference
# #             try:
# #                 results = model(frame)  # ultralytics handles preprocessing
# #             except Exception as e:
# #                 logger.exception("YOLO inference failed: %s", e)
# #                 await asyncio.sleep(frame_delay)
# #                 continue

# #             # gather boxes from results
# #             boxes = []
# #             # results may be an iterable of results; take first entry
# #             if len(results) > 0:
# #                 r = results[0]
# #                 if hasattr(r, "boxes") and r.boxes is not None:
# #                     # r.boxes.data is a tensor-like structure; convert to list
# #                     try:
# #                         # each b is [x1,y1,x2,y2,conf,class]
# #                         boxes = r.boxes.data.tolist()
# #                     except Exception:
# #                         # fallback: iterate boxes
# #                         for b in r.boxes:
# #                             boxes.append([float(b.x1), float(b.y1), float(b.x2), float(b.y2), float(b.conf), int(b.cls)])

# #             # If no detections, skip (you can change this to send empty events)
# #             if not boxes:
# #                 await asyncio.sleep(frame_delay)
# #                 continue

# #             # Throttle events to not flood the server
# #             now = asyncio.get_event_loop().time()
# #             if now - last_event_time < MIN_SECONDS_BETWEEN_EVENTS:
# #                 await asyncio.sleep(frame_delay)
# #                 continue

# #             last_event_time = now

# #             # Build EsEventWrapper using helper_utils function
# #             event_wrapper = generate_event_object_from_yolo(
# #                 target_id=target_id,
# #                 frame=frame,
# #                 detections=boxes,
# #                 model_names=model_names,
# #                 include_snapshot=True
# #             )

# #             # Trigger external event (push to EVO)
# #             try:
# #                 service.trigger_external_service_event(event_wrapper.event)
# #             except Exception as e:
# #                 logger.exception("Failed to trigger external service event: %s", e)

# #             # Save to DB
# #             try:
# #                 es_event_db = EsEventDB(
# #                     time=event_wrapper.event.time,
# #                     time2=event_wrapper.unix_time_ms,
# #                     server_uid=server_uid,
# #                     service_id=service.service_id,
# #                     channel_id=event_wrapper.event.targetId,
# #                     text=event_wrapper.text
# #                 )
# #                 await save_event_to_db(es_event_db)
# #             except Exception as e:
# #                 logger.exception("Failed to save event to DB: %s", e)

# #             # sleep approximately to keep real-time pace (frame time)
# #             await asyncio.sleep(frame_delay)

# #     except asyncio.CancelledError:
# #         logger.info("handle_service cancelled.")
# #     except Exception as e:
# #         logger.exception("Error in handle_service loop: %s", e)
# #     finally:
# #         try:
# #             cap.release()
# #         except Exception:
# #             pass
# #         # if ExternalService has cleanup/close, try to close gracefully
# #         if hasattr(service, "close"):
# #             try:
# #                 await service.close()
# #             except Exception:
# #                 pass
# #         logger.info("handle_service finished for server_uid: %s", server_uid)


# # async def main():
# #     app_controller = AppController()  # loads config.json by default
# #     db_controller = DatabaseController("events.db")

# #     servers_config = app_controller.get_servers()
# #     registration_data = read_registration_data()

# #     # Build tasks only for enabled servers
# #     tasks = []
# #     for server_cfg in servers_config:
# #         if not server_cfg.get("enabled", True):
# #             continue
# #         server_uid = server_cfg.get("uid")
# #         if not server_uid:
# #             logger.warning("Server config missing uid, skipping: %s", server_cfg)
# #             continue
# #         tasks.append(handle_service(app_controller, db_controller, server_uid, registration_data))

# #     if not tasks:
# #         logger.error("No enabled servers found in config.json. Exiting.")
# #         return

# #     await asyncio.gather(*tasks)


# # if __name__ == "__main__":
# #     try:
# #         asyncio.run(main())
# #     except KeyboardInterrupt:
# #         logger.info("Application interrupted by user. Exiting.")
# #         sys.exit(0)


# ############################# with yolo detetction and Face recognition ############################

# """
# app.py - YOLO + FaceRecognition runner
# Loads servers from config, connects ExternalService, reads camera or MP4,
# runs YOLO, runs face recognition (InsightFace + FAISS), merges metadata,
# pushes events to EVO and saves to local DB.
# """

# import asyncio
# import sys
# import os
# import logging
# import cv2
# from ultralytics import YOLO

# # Face recognizer dependencies
# import numpy as np
# try:
#     from insightface.app import FaceAnalysis
#     import faiss
#     INSIGHTFACE_AVAILABLE = True
# except Exception:
#     INSIGHTFACE_AVAILABLE = False

# from external_service import ExternalService
# from app_controller import AppController
# from db_controller import DatabaseController
# from utils import read_registration_data
# from utils.helper_utils import generate_event_object_from_yolo
# from utils.es_dataclasses import EsEventDB

# # Logging
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)
# logging.getLogger('http_api_requests').setLevel(logging.DEBUG)

# # CONFIG - change as needed
# VIDEO_PATH = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\mnt\data\vid15.mp4"

# # VIDEO_PATH = "http://test:test@192.168.1.36:8080/video"  # or a file path
# YOLO_MODEL_PATH = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\yolov8n.pt"
# MIN_SECONDS_BETWEEN_EVENTS = float(os.environ.get("MIN_SECONDS_BETWEEN_EVENTS", "0.5"))

# # Face embeddings DB URL (change if different)
# FACE_DB_URL = os.environ.get("FACE_DB_URL", "postgresql://faceuser:facepass@localhost:5432/facedb")

# class FaceRecognizer:
#     def __init__(self, threshold=0.45, database_url: str = FACE_DB_URL):
#         self.threshold = threshold
#         if not INSIGHTFACE_AVAILABLE:
#             logger.warning("InsightFace/faiss not available - face recognition disabled")
#             self.app = None
#             self.index = None
#             self.metadata = None
#             return

#         self.app = FaceAnalysis(name="buffalo_l")
#         self.app.prepare(ctx_id=0, det_size=(1024, 1024))
#         # Build or load index
#         self.index = None
#         self.metadata = None
#         if database_url:
#             self._load_index_from_database(database_url)
#         else:
#             # try file-based fallback
#             self._load_index_from_disk_fallback()

#     def _load_index_from_database(self, database_url):
#         try:
#             # DatabaseEmbeddingLoader should return (list_of_embeddings, list_of_metadata)
#             from ai_service.core.support_ware.db_loader import DatabaseEmbeddingLoader
#             loader = DatabaseEmbeddingLoader(database_url)
#             embeddings, metadata = loader.load_all_embeddings()
#             # if embeddings and metadata:
#             if len(embeddings) > 0 and len(metadata) > 0:

#                 # build faiss index
#                 dim = embeddings[0].shape[0]
#                 self.index = faiss.IndexFlatL2(dim)
#                 emb_array = np.vstack(embeddings).astype('float32')
#                 self.index.add(emb_array)
#                 # metadata expected as list/dict mapping index -> meta
#                 # convert to simple dict indexed by int
#                 self.metadata = {}
#                 for i, m in enumerate(metadata):
#                     self.metadata[i] = m
#                 logger.info("Loaded %d face embeddings from DB", len(embeddings))
#                 return
#             else:
#                 logger.info("No embeddings found in DB, face index empty")
#         except Exception:
#             logger.exception("Failed to load embeddings from database_url")

#         # fallback to disk
#         self._load_index_from_disk_fallback()

#     def _load_index_from_disk_fallback(self):
#         BASE_DIR = os.path.dirname(os.path.abspath(__file__))
#         INDEX_PATH = os.path.join(BASE_DIR, "models/embeddings/index.faiss")
#         META_PATH = os.path.join(BASE_DIR, "models/embeddings/people.npy")
#         if os.path.exists(INDEX_PATH) and os.path.exists(META_PATH):
#             try:
#                 self.index = faiss.read_index(INDEX_PATH)
#                 self.metadata = np.load(META_PATH, allow_pickle=True).item()
#                 logger.info("Loaded face index from disk with %d entries", len(self.metadata))
#             except Exception:
#                 logger.exception("Failed to load faiss/index from disk")
#                 self.index = None
#                 self.metadata = None
#         else:
#             logger.info("No faiss index on disk; starting with empty index")
#             self.index = None
#             self.metadata = None

#     def detect(self, frame):
#         if self.app is None:
#             return []
#         return self.app.get(frame)

#     def get_embedding(self, face):
#         return face.normed_embedding

#     def recognize(self, face_crop):
#         if self.app is None:
#             return "Unknown"
#         faces = self.app.get(face_crop)
#         if len(faces) == 0:
#             return "Unknown"
#         face = faces[0]
#         emb = face.normed_embedding.reshape(1, -1).astype("float32")
#         name = "Unknown"
#         if self.index is not None:
#             distances, indices = self.index.search(emb, 1)
#             distance = distances[0][0]
#             idx = indices[0][0]
#             if distance < self.threshold:
#                 meta = self.metadata.get(idx)
#                 if meta:
#                     name = meta.get("name", "Unknown")
#         return name

#     def detect_and_identify(self, frame):
#         if self.app is None:
#             return []
#         faces = self.app.get(frame)
#         results = []
#         for face in faces:
#             x1, y1, x2, y2 = face.bbox.astype(int)
#             emb = face.normed_embedding.reshape(1, -1).astype("float32")
#             name = "Unknown"
#             person_id = None
#             if self.index is not None:
#                 distances, indices = self.index.search(emb, 1)
#                 distance = distances[0][0]
#                 idx = indices[0][0]
#                 if distance < self.threshold:
#                     meta = self.metadata.get(idx)
#                     if meta:
#                         name = meta.get("name", "Unknown")
#                         person_id = meta.get("person_id")
#             yaw = 0.0
#             if hasattr(face, 'pose') and face.pose is not None:
#                 yaw = float(face.pose[0])
#             landmarks = None
#             if hasattr(face, 'kps') and face.kps is not None:
#                 kps = face.kps
#                 if len(kps) >= 5:
#                     landmarks = {
#                         "left_eye": tuple(map(float, kps[0])),
#                         "right_eye": tuple(map(float, kps[1])),
#                         "nose": tuple(map(float, kps[2])),
#                         "left_mouth": tuple(map(float, kps[3])),
#                         "right_mouth": tuple(map(float, kps[4])),
#                         "yaw": yaw
#                     }
#             results.append({
#                 "bbox": (x1, y1, x2, y2),
#                 "name": name,
#                 "embedding": emb,
#                 "person_id": person_id,
#                 "yaw": yaw,
#                 "landmarks": landmarks
#             })
#         return results

#     def add_embedding_to_index(self, embedding, name, person_id=None, role=None):
#         """
#         Adds a single embedding (numpy array shape (1,dim) or (dim,)) to in-memory faiss index
#         and metadata dict. This doesn't persist to DB — you must separately save to DB.
#         """
#         arr = embedding
#         if arr.ndim == 2:
#             arr = arr.flatten()
#         if self.index is None:
#             dim = arr.shape[0]
#             self.index = faiss.IndexFlatL2(dim)
#             self.metadata = {}
#         emb_f = arr.reshape(1, -1).astype('float32')
#         idx = self.index.ntotal
#         self.index.add(emb_f)
#         self.metadata[idx] = {"name": name, "person_id": person_id, "role": role}


# async def save_event_to_db(event: EsEventDB):
#     async with DatabaseController('events.db') as db:
#         await db.insert_event(event)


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
#     face_recognizer = FaceRecognizer(threshold=0.45, database_url=FACE_DB_URL)

#     # Open video / stream
#     cap = cv2.VideoCapture(VIDEO_PATH)
#     if not cap.isOpened():
#         logger.error("Failed to open video/stream at path: %s", VIDEO_PATH)
#         return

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
#                 # run detection first, then only for person boxes run recognition (faster)
#                 if INSIGHTFACE_AVAILABLE:
#                     # convert YOLO boxes -> check persons and run face recognition on those regions
#                     person_boxes = []
#                     for b in boxes:
#                         # b: [x1,y1,x2,y2,conf,cls]
#                         cls = int(b[5])
#                         if model_names.get(cls, str(cls)).lower() in ("person", "person"):  # match label name
#                             person_boxes.append(b)
#                     # If we have person boxes, run face detection on whole frame (insightface is fast enough),
#                     # then match with boxes or directly use insightface bbox results.
#                     faces = face_recognizer.detect_and_identify(frame)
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
#                 await asyncio.sleep(frame_delay)
#                 continue
#             last_event_time = now

#             # Create event wrapper with merged metadata and face crops
#             event_wrapper = generate_event_object_from_yolo(
#                 target_id=target_id,
#                 frame=frame,
#                 detections=boxes,
#                 model_names=model_names,
#                 face_results=face_results,
#                 include_snapshot=True,
#                 include_face_crops=True
#             )

#             # Push to EVO
#             try:
#                 service.trigger_external_service_event(event_wrapper.event)
#             except Exception as e:
#                 logger.exception("Failed to trigger external service event: %s", e)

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
#         if hasattr(service, "close"):
#             try:
#                 await service.close()
#             except Exception:
#                 pass
#         logger.info("handle_service finished for server_uid: %s", server_uid)


# async def main():
#     app_controller = AppController()
#     db_controller = DatabaseController("events.db")

#     servers_config = app_controller.get_servers()
#     registration_data = read_registration_data()

#     tasks = []
#     for server_cfg in servers_config:
#         if not server_cfg.get("enabled", True):
#             continue
#         server_uid = server_cfg.get("uid")
#         if not server_uid:
#             logger.warning("Server config missing uid, skipping: %s", server_cfg)
#             continue
#         tasks.append(handle_service(app_controller, db_controller, server_uid, registration_data))

#     if not tasks:
#         logger.error("No enabled servers found in config.json. Exiting.")
#         return

#     await asyncio.gather(*tasks)


# if __name__ == "__main__":
#     try:
#         asyncio.run(main())
#     except KeyboardInterrupt:
#         logger.info("Application interrupted by user. Exiting.")
#         sys.exit(0)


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

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logging.getLogger('http_api_requests').setLevel(logging.DEBUG)

# CONFIG
VIDEO_PATH = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\mnt\data\face.mp4"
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
        results = []
        for face in faces:
            x1, y1, x2, y2 = face.bbox.astype(int)
            emb = face.normed_embedding.reshape(1, -1).astype("float32")

            name = "Unknown"
            person_id = None

            if self.index is not None:
                distances, indices = self.index.search(emb, 1)
                distance = distances[0][0]
                idx = indices[0][0]


                # 🔥 DEBUG — Print matching info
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

            yaw = 0.0
            if hasattr(face, 'pose') and face.pose is not None:
                yaw = float(face.pose[0])

            results.append({
                "bbox": (x1, y1, x2, y2),
                "name": name,
                "person_id": person_id,
                "yaw": yaw
            })

        return results
# ======= PART 2 =======

async def save_event_to_db(event: EsEventDB):
    async with DatabaseController('events.db') as db:
        await db.insert_event(event)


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

    # Load YOLO
    logger.info("Loading YOLO model: %s", YOLO_MODEL_PATH)
    model = YOLO(YOLO_MODEL_PATH)
    model_names = getattr(model, "names", None) or {}

    # Face Recognition
    face_recognizer = FaceRecognizer(threshold=0.45, database_url=FACE_DB_URL)

    # Open video
    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        logger.error("Failed to open video/stream at path: %s", VIDEO_PATH)
        return

    cv2.namedWindow("YOLO + Face Recognition", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("YOLO + Face Recognition", 900, 600)

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    frame_delay = 1.0 / fps

    # 🟦 SPEED BOOST VARIABLES
    YOLO_FRAME_INTERVAL = 10
    FACE_FRAME_INTERVAL = 10

    frame_counter = 0
    last_yolo_boxes = []
    last_face_results = []
    last_recognized_face_id = None

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.info("End of video reached. Exiting.")
                break

            frame_counter += 1

            # ------------------------------------------------------------------
            # 🔥 YOLO: Run only every N frames
            # ------------------------------------------------------------------
            if frame_counter % YOLO_FRAME_INTERVAL == 0:
                try:
                    results = model(frame)
                    boxes = []
                    if len(results) > 0 and hasattr(results[0], "boxes"):
                        boxes = results[0].boxes.data.tolist()
                    last_yolo_boxes = boxes
                except Exception as e:
                    logger.exception("YOLO failed: %s", e)
                    boxes = last_yolo_boxes
            else:
                boxes = last_yolo_boxes

            # ------------------------------------------------------------------
            # 🔵 FACE RECOGNITION: Run only every M frames
            # ------------------------------------------------------------------
            if frame_counter % FACE_FRAME_INTERVAL == 0:
                try:
                    faces = face_recognizer.detect_and_identify(frame)
                    last_face_results = faces
                except Exception as e:
                    logger.exception("Face recognition failed: %s", e)
                    faces = last_face_results
            else:
                faces = last_face_results

            # ------------------------------------------------------------------
            # 🖼 Draw preview window
            # ------------------------------------------------------------------
            display_frame = frame.copy()

            # Draw YOLO boxes
            for det in boxes:
                try:
                    x1, y1, x2, y2, conf, cls = det
                    cls = int(cls)
                    cls_name = model_names.get(cls, "obj")
                    cv2.rectangle(display_frame, (int(x1),int(y1)), (int(x2),int(y2)), (0,255,0), 2)
                    cv2.putText(display_frame, f"{cls_name} {conf:.2f}",
                                (int(x1), int(y1)-6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)
                except:
                    pass

            # Draw face boxes
            for f in faces:
                x1, y1, x2, y2 = f["bbox"]
                name = f["name"]
                cv2.rectangle(display_frame, (x1,y1), (x2,y2), (255,0,0), 2)
                cv2.putText(display_frame, name, (x1, y1-6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,0), 2)

            cv2.imshow("YOLO + Face Recognition", display_frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                os._exit(0)

            # ------------------------------------------------------------------
            # 🟧 PUSH CONDITIONS
            # ------------------------------------------------------------------

            # Must have person
            has_person = any((int(det[5]) == 0) for det in boxes)
            if not has_person:
                continue

            # Must have recognized face
            recognized_faces = [f for f in faces if f["name"] != "Unknown"]
            if not recognized_faces:
                continue

            face = recognized_faces[0]
            face_id = face["person_id"]

            # Avoid duplicate push
            if face_id == last_recognized_face_id:
                continue
            last_recognized_face_id = face_id

            # ------------------------------------------------------------------
            # 🟩 PUSH EVENT TO EVO
            # ------------------------------------------------------------------
            event_wrapper = generate_event_object_from_yolo(
                target_id=target_id,
                frame=frame,
                detections=boxes,
                model_names=model_names,
                face_results=[face],
                include_snapshot=True,
                include_face_crops=False
            )

            try:
                service.trigger_external_service_event(event_wrapper.event)
            except Exception as e:
                logger.exception("Failed to push event: %s", e)

            await asyncio.sleep(frame_delay)


    except Exception as e:
        logger.exception("handle_service error: %s", e)

    finally:
        try: cap.release()
        except: pass
        try: cv2.destroyAllWindows()
        except: pass
        if hasattr(service, "close"):
            try: await service.close()
            except: pass

        logger.info("handle_service finished for server_uid: %s", server_uid)


##########################################  working handle_service #####################################################
### yolo detect every frame, every frame face recognition and display 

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


########################### app1.py code ########################

# import asyncio
# import sys
# import cv2
# import time
# from ultralytics import YOLO
# from external_service import ExternalService
# from app_controller import AppController
# from db_controller import DatabaseController
# from utils import read_registration_data, generate_event_object
# from utils.es_dataclasses import EsEventDB
# import logging

# # Set logging level
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)
# logging.getLogger('external_service').setLevel(logging.INFO)
# logging.getLogger('app_controller').setLevel(logging.INFO)
# logging.getLogger('http_api_requests').setLevel(logging.DEBUG)

# # YOLO model path
# MODEL_PATH = "yolov8n.pt"

# # Camera configuration (adjust if needed)
# CAMERA_ID = 137
# STREAM_URL = "http://test:test@192.168.1.36:8080/video"


# async def save_event_to_db(event: EsEventDB):
#     """Save event object to SQLite database."""
#     async with DatabaseController('events.db') as db:
#         await db.insert_event(event)


# async def run_yolo_on_channel(service: ExternalService, server_uid: str, channel):
#     """Run YOLO detection on a single camera channel."""
#     channel_id = channel['id']
#     channel_title = channel['title']

#     logger.info(f"Starting YOLO detection on channel {channel_title} (ID={channel_id})...")
#     cap = cv2.VideoCapture(STREAM_URL)
#     if not cap.isOpened():
#         logger.error("Failed to open video stream")
#         return

#     yolo_model = YOLO(MODEL_PATH)

#     try:
#         while True:
#             ret, frame = cap.read()
#             if not ret:
#                 logger.warning("Failed to read frame")
#                 await asyncio.sleep(1)
#                 continue

#             results = yolo_model(frame)[0]
#             detections = []
#             for r in results.boxes:
#                 x1, y1, x2, y2 = r.xyxy[0].tolist()
#                 conf = r.conf[0].item()
#                 class_id = int(r.cls[0].item())
#                 detections.append((x1, y1, x2, y2, conf, class_id))

#             if detections:
#                 # Generate EVO event with bounding boxes
#                 event_data = generate_event_object(target_id=channel_id, frame=frame, detections=detections)

#                 # Save event to database
#                 es_event_db = EsEventDB(
#                     time=event_data.event.time,
#                     time2=event_data.unix_time_ms,
#                     server_uid=server_uid,
#                     service_id=service.service_id,
#                     channel_id=event_data.event.targetId,
#                     text=event_data.text
#                 )
#                 await save_event_to_db(es_event_db)

#                 # Trigger external service event
#                 service.trigger_external_service_event(event_data.event)

#             # Optional: Show detection in OpenCV window
#             for det in detections:
#                 x1, y1, x2, y2, conf, class_id = det
#                 cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
#                 cv2.putText(frame, f"{class_id} {conf:.2f}", (int(x1), int(y1) - 5),
#                             cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
#             cv2.imshow(f"YOLO Detection - {channel_title}", frame)
#             if cv2.waitKey(1) & 0xFF == ord('q'):
#                 break

#     except asyncio.CancelledError:
#         logger.info("YOLO detection cancelled")
#     except Exception as e:
#         logger.error(f"Error in YOLO detection: {e}")
#     finally:
#         cap.release()
#         cv2.destroyAllWindows()


# async def handle_service(controller: AppController, db: DatabaseController, server_config, registration_data):
#     """Connect to External Service and start YOLO detection on its channels."""
#     server_uid = server_config['uid']
#     service = ExternalService(controller, db, server_uid, registration_data)
#     await service.connect()

#     logger.info(f"Connected to service for server UID: {server_uid}")

#     if not service.channels:
#         logger.error(f"No channels found for server UID: {server_uid}")
#         return

#     tasks = []
#     for channel in service.channels:
#         if channel['enabled']:
#             tasks.append(run_yolo_on_channel(service, server_uid, channel))
#     await asyncio.gather(*tasks)


# async def main():
#     app_controller = AppController()
#     db_controller = DatabaseController("events.db")
#     servers_config = app_controller.get_servers()
#     registration_data = read_registration_data()

#     logger.info(f"Loaded {len(servers_config)} server(s) configuration")

#     tasks = [
#         handle_service(app_controller, db_controller, server_config, registration_data)
#         for server_config in servers_config if server_config['enabled']
#     ]
#     await asyncio.gather(*tasks)


# if __name__ == "__main__":
#     try:
#         asyncio.run(main())
#     except KeyboardInterrupt:
#         logger.info("Application interrupted by user")
#         sys.exit(0)


# ##########################################################################3

# ############################################################################ above code is working fine
# # import asyncio
# # import sys
# # import cv2
# # import random
# # import logging
# # from datetime import datetime
# # from ultralytics import YOLO
# # from external_service import ExternalService
# # from app_controller import AppController
# # from db_controller import DatabaseController
# # from utils import read_registration_data
# # from utils.es_dataclasses import EsEventDB

# # # =======================
# # # CONFIGURATION
# # # =======================
# # MODEL_PATH = "yolov8n.pt"
# # STREAM_URL = "http://test:test@192.168.1.36:8080/video"

# # # Custom class colors for overlay
# # CLASS_COLORS = {
# #     "person": "#00FF00",
# #     "dog": "#FF00FF",
# #     "bottle": "#0000FF",
# #     "chair": "#FFA500",
# #     "couch": "#00FFFF",
# #     "tv": "#FFFF00",
# #     "book": "#FF0000"
# # }

# # # Setup logger
# # logging.basicConfig(
# #     level=logging.INFO,
# #     format="%(asctime)s [%(levelname)s] %(message)s"
# # )
# # logger = logging.getLogger(__name__)


# # # =======================
# # # PUSH YOLO METADATA (WORKING)
# # # =======================
# # async def push_yolo_metadata(service: ExternalService, channel_id: str, detections):
# #     """Send bounding boxes and class metadata to EVO Monitor via persistent push."""
# #     objects_payload = []

# #     for det in detections:
# #         cls_name = det["class"]
# #         conf = float(det["confidence"])
# #         x1, y1, x2, y2 = det["bbox"]

# #         color = CLASS_COLORS.get(cls_name, "#%06x" % random.randint(0, 0xFFFFFF))

# #         objects_payload.append({
# #             "Id": random.randint(1, 9999),
# #             "Class": f"{cls_name} ({conf:.2f})",
# #             "Box": {
# #                 "Left": float(x1),
# #                 "Top": float(y1),
# #                 "Right": float(x2),
# #                 "Bottom": float(y2)
# #             },
# #             "Color": color,
# #             "Confidence": conf
# #         })

# #     payload = {
# #         "event": {
# #             "id": random.randint(1000, 9999),
# #             "targetId": channel_id,
# #             "type": "_va_metadata",
# #             "source": "Python YOLOv8",
# #             "text": f"YOLOv8 detected {len(objects_payload)} objects",
# #             "data": {
# #                 "Objects": objects_payload,
# #                 "Timestamp": datetime.utcnow().isoformat() + "Z"
# #             }
# #         }
# #     }

# #     try:
# #         await service.push_event(payload)
# #         logger.info(f"✅ Sent {len(objects_payload)} detections overlay to EVO Monitor.")
# #     except Exception as e:
# #         logger.error(f"❌ Failed to send metadata via push_event: {e}")


# # # =======================
# # # SAVE TO DATABASE
# # # =======================
# # async def save_event_to_db(event: EsEventDB):
# #     """Save event object to SQLite database."""
# #     async with DatabaseController('events.db') as db:
# #         await db.insert_event(event)


# # # =======================
# # # YOLO DETECTION LOOP
# # # =======================
# # async def run_yolo_on_channel(service: ExternalService, server_uid: str, channel):
# #     """Run YOLO detection on a single EVO channel and push overlay data."""
# #     channel_id = channel["id"]
# #     channel_title = channel["title"]

# #     logger.info(f"🎥 Starting YOLO on channel {channel_title} ({channel_id})")
# #     cap = cv2.VideoCapture(STREAM_URL)
# #     if not cap.isOpened():
# #         logger.error("Failed to open video stream.")
# #         return

# #     model = YOLO(MODEL_PATH)

# #     try:
# #         while True:
# #             ret, frame = cap.read()
# #             if not ret:
# #                 await asyncio.sleep(0.1)
# #                 continue

# #             # Run YOLOv8 inference
# #             results = model(frame, verbose=False)[0]
# #             detections = []
# #             for box in results.boxes:
# #                 x1, y1, x2, y2 = box.xyxy[0].tolist()
# #                 conf = float(box.conf[0].item())
# #                 cls_id = int(box.cls[0].item())
# #                 cls_name = model.names[cls_id]
# #                 detections.append({
# #                     "class": cls_name,
# #                     "confidence": conf,
# #                     "bbox": [x1, y1, x2, y2]
# #                 })

# #             if detections:
# #                 await push_yolo_metadata(service, channel_id, detections)

# #                 # Store event in database
# #                 es_event_db = EsEventDB(
# #                     time=str(datetime.now()),
# #                     time2=int(datetime.now().timestamp() * 1000),
# #                     server_uid=server_uid,
# #                     service_id=service.service_id,
# #                     channel_id=channel_id,
# #                     text=f"Detected {len(detections)} objects: {[d['class'] for d in detections]}"
# #                 )
# #                 await save_event_to_db(es_event_db)

# #             # Optional small delay to prevent flooding
# #             await asyncio.sleep(0.1)

# #     except asyncio.CancelledError:
# #         logger.info("YOLO detection cancelled.")
# #     except Exception as e:
# #         logger.error(f"Error in YOLO detection: {e}")
# #     finally:
# #         cap.release()


# # # =======================
# # # HANDLE EXTERNAL SERVICE
# # # =======================
# # async def handle_service(controller: AppController, db: DatabaseController, server_config, registration_data):
# #     """Connect to External Service and start YOLO detection on its channels."""
# #     server_uid = server_config["uid"]
# #     service = ExternalService(controller, db, server_uid, registration_data)
# #     await service.connect()

# #     logger.info(f"Connected to EVO service for server UID: {server_uid}")

# #     if not service.channels:
# #         logger.error(f"No channels found for server UID: {server_uid}")
# #         return

# #     tasks = []
# #     for channel in service.channels:
# #         if channel["enabled"]:
# #             tasks.append(run_yolo_on_channel(service, server_uid, channel))

# #     await asyncio.gather(*tasks)


# # # =======================
# # # MAIN
# # # =======================
# # async def main():
# #     app_controller = AppController()
# #     db_controller = DatabaseController("events.db")
# #     servers_config = app_controller.get_servers()
# #     registration_data = read_registration_data()

# #     logger.info(f"Loaded {len(servers_config)} server(s).")

# #     tasks = [
# #         handle_service(app_controller, db_controller, server_config, registration_data)
# #         for server_config in servers_config if server_config["enabled"]
# #     ]

# #     await asyncio.gather(*tasks)


# # if __name__ == "__main__":
# #     try:
# #         asyncio.run(main())
# #     except KeyboardInterrupt:
# #         logger.info("🛑 Application stopped by user.")
# #         sys.exit(0)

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
VIDEO_PATH = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\mnt\data\face.mp4"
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
            return list(self.latest_person_boxes), list(self.latest_face_results), int(self.last_frame_index)

    def run(self):
        while not self._stop.is_set():
            try:
                item = self.in_q.get(timeout=0.2)
            except queue.Empty:
                continue

            frame, frame_index = item
            self._counter = frame_index  # use frame index as 'time'

            # Run YOLO on the frame only if this frame index obeys interval
            yolo_boxes = self.latest_person_boxes
            if (frame_index % self.yolo_interval) == 0:
                try:
                    results = self.model(frame)
                    if results and hasattr(results[0], "boxes"):
                        yolo_boxes = results[0].boxes.data.tolist()
                    else:
                        yolo_boxes = []
                except Exception:
                    # keep previous boxes on failure
                    yolo_boxes = self.latest_person_boxes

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
    cv2.namedWindow("YOLO + Face Recognition", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("YOLO + Face Recognition", 900, 600)

    # small delay ensures window is created
    await asyncio.sleep(0.5)

    # Video/recording setup
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frame_delay = 1.0 / fps
    last_event_time = 0.0

    # Configure intervals (these can be tuned or read from env)
    YOLO_FRAME_INTERVAL = 20    # inference every N frames (YOLO)
    FACE_FRAME_INTERVAL = 20    # face recognition every N frames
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

    # recording writer (record every display frame)
    record_output_dir = r"C:\Users\sarav\Downloads\external-service-python-example-20251015\external-service-python-example-main\record_video"
    os.makedirs(record_output_dir, exist_ok=True)
    record_filename = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".mp4"
    record_output_path = os.path.join(record_output_dir, record_filename)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    record_writer = cv2.VideoWriter(
        record_output_path,
        fourcc,
        fps,
        (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    )
    logger.info(f"🎥 Recording to: {record_output_path}")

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
            person_boxes, face_results, last_idx = worker.get_latest()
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

            # Draw faces (blue)
            try:
                for f in face_results:
                    x1, y1, x2, y2 = f["bbox"]
                    name = f.get("name", "Unknown")
                    cv2.rectangle(display_frame, (int(x1), int(y1)), (int(x2), int(y2)), (255, 0, 0), 2)
                    cv2.putText(display_frame, name, (int(x1), int(y1) - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
            except Exception:
                pass

            # Write every frame to recording (ensures full-length)
            try:
                if RECORD_FRAME_INTERVAL <= 1 or (frame_counter % RECORD_FRAME_INTERVAL == 0):
                    record_writer.write(display_frame)
            except Exception as e:
                logger.exception("Recording write error: %s", e)

            # Update last cached values
            last_person_boxes = person_boxes
            last_face_results = face_results

            # Show the GUI (non-blocking)
            cv2.imshow("YOLO + Face Recognition", display_frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                logger.info("Quit key pressed. Exiting.")
                break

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
                detections=person_boxes,
                model_names=model_names,
                face_results=[face],
                include_snapshot=True,
                include_face_crops=False
            )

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
        try:
            if 'record_writer' in locals() and record_writer is not None:
                record_writer.release()
                logger.info(f"🎥 Recording saved: {record_output_path}")
        except Exception:
            pass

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

