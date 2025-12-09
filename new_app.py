import asyncio
import sys
import cv2
import time
import logging
from ultralytics import YOLO
from external_service import ExternalService
from app_controller import AppController
from db_controller import DatabaseController
from utils import read_registration_data, generate_event_object
from utils.es_dataclasses import EsEventDB

# --------------------------------------------
# Logging Configuration
# --------------------------------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)
logging.getLogger('external_service').setLevel(logging.INFO)
logging.getLogger('app_controller').setLevel(logging.INFO)
logging.getLogger('http_api_requests').setLevel(logging.DEBUG)

# --------------------------------------------
# YOLO and Camera Configuration
# --------------------------------------------
MODEL_PATH = "yolov8n.pt"
STREAM_URL = "http://test:test@192.168.1.36:8080/video"

# --------------------------------------------
# Save Events to Local Database
# --------------------------------------------
async def save_event_to_db(event: EsEventDB):
    """Save event object to SQLite database."""
    async with DatabaseController('events.db') as db:
        await db.insert_event(event)

# --------------------------------------------
# Run YOLO Detection and Push Events
# --------------------------------------------
async def run_yolo_on_channel(service: ExternalService, server_uid: str, channel):
    """Run YOLO detection on a camera channel and send bounding box events."""
    channel_id = channel['id']
    channel_title = channel['title']

    logger.info(f"Starting YOLO detection on channel {channel_title} (ID={channel_id}) using persistent event push")

    cap = cv2.VideoCapture(STREAM_URL)
    if not cap.isOpened():
        logger.error("❌ Failed to open video stream")
        return

    yolo_model = YOLO(MODEL_PATH)

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.warning("⚠️ Failed to read frame from camera stream")
                await asyncio.sleep(0.1)
                continue

            results = yolo_model(frame)[0]
            detections = []
            for r in results.boxes:
                x1, y1, x2, y2 = map(float, r.xyxy[0].tolist())
                conf = float(r.conf[0].item())
                class_id = int(r.cls[0].item())
                detections.append((x1, y1, x2, y2, conf, class_id))

            # If detections found
            if detections:
                # Generate EVO-compatible event
                event_data = generate_event_object(
                    target_id=channel_id,
                    frame=frame,
                    detections=detections
                )

                # Save event to database
                es_event_db = EsEventDB(
                    time=event_data.event.time,
                    time2=event_data.unix_time_ms,
                    server_uid=server_uid,
                    service_id=service.service_id,
                    channel_id=event_data.event.targetId,
                    text=event_data.text
                )
                await save_event_to_db(es_event_db)

                # Send event to EVO using the persistent connection
                try:
                    service.trigger_external_service_event(event_data.event)
                    logger.info(f"✅ Sent event for channel {channel_title} with {len(detections)} detections")
                except Exception as e:
                    logger.error(f"❌ Failed to push event: {e}")

            # Optional: Display detections locally for debugging
            for det in detections:
                x1, y1, x2, y2, conf, class_id = det
                label = f"{class_id}:{conf:.2f}"
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
                cv2.putText(frame, label, (int(x1), int(y1) - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)

            cv2.imshow(f"YOLO Detection - {channel_title}", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except asyncio.CancelledError:
        logger.info("🛑 YOLO detection task cancelled")
    except Exception as e:
        logger.exception(f"Error in YOLO detection loop: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()

# --------------------------------------------
# Handle External Service Connection
# --------------------------------------------
async def handle_service(controller: AppController, db: DatabaseController, server_config, registration_data):
    """Connect to External Service and start YOLO detection."""
    server_uid = server_config['uid']
    service = ExternalService(controller, db, server_uid, registration_data)
    await service.connect()

    logger.info(f"Connected to service for server UID: {server_uid}")

    if not service.channels:
        logger.error(f"No active channels found for server UID: {server_uid}")
        return

    tasks = []
    for channel in service.channels:
        if channel.get('enabled', False):
            tasks.append(run_yolo_on_channel(service, server_uid, channel))
    await asyncio.gather(*tasks)

# --------------------------------------------
# Main Entrypoint
# --------------------------------------------
async def main():
    logger.info("\n-----------------------------------")
    logger.info("Database file: events.db")

    app_controller = AppController()
    db_controller = DatabaseController("events.db")
    servers_config = app_controller.get_servers()
    registration_data = read_registration_data()

    logger.info(f"Loaded {len(servers_config)} server(s) configuration")

    tasks = [
        handle_service(app_controller, db_controller, server_config, registration_data)
        for server_config in servers_config if server_config.get('enabled', False)
    ]
    await asyncio.gather(*tasks)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        sys.exit(0)


