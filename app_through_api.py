# app_through_api.py
"""
Minimal EVO External Service that consumes an external YOLO+Face API
and pushes events to Luxriot EVO using the same push logic you used before.

Usage:
    python app_through_api.py
"""

import asyncio
import sys
import os
import logging
import time
from typing import Optional

import requests
import numpy as np
import cv2

# Ensure project packages are importable
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# Project imports (same as your working project)
from external_service import ExternalService
from app_controller import AppController
from db_controller import DatabaseController
from utils import read_registration_data
from utils.helper_utils_api import generate_event_object_from_yolo
from utils.es_dataclasses import EsEventDB

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration - adjust as needed or via environment variables
SAMPLE_API_URL = os.environ.get("SAMPLE_API_URL", "http://localhost:9000/sample-detect")
MIN_SECONDS_BETWEEN_EVENTS = float(os.environ.get("MIN_SECONDS_BETWEEN_EVENTS", "30"))
INCLUDE_SNAPSHOT = os.environ.get("INCLUDE_SNAPSHOT", "false").lower() in ("1", "true", "yes")
FRAME_W = int(os.environ.get("FRAME_W", "1280"))
FRAME_H = int(os.environ.get("FRAME_H", "720"))
API_TIMEOUT = float(os.environ.get("API_TIMEOUT", "2.0"))


async def save_event_to_db(event: EsEventDB):
    """Optional: save event to local DB via your DatabaseController (async)."""
    try:
        async with DatabaseController("events.db") as db:
            await db.insert_event(event)
    except Exception:
        logger.exception("Failed to save event to DB")


async def run_service_for_server(controller: AppController, db_controller: DatabaseController,
                                 server_uid: str, registration_data: dict):
    """
    Connect to EVO and run a loop that polls the detection API and pushes events.
    This is a simplified version of your handle_service() that consumes API results.
    """
    service = ExternalService(controller, db_controller, server_uid, registration_data)
    await service.connect()
    logger.info("Connected to service for server UID: %s", server_uid)

    if not service.channels:
        logger.error("No channels available for server UID: %s. Exiting.", server_uid)
        try:
            await service.close()
        except Exception:
            pass
        return

    # pick first enabled channel
    channel = next((c for c in service.channels if c.get("enabled", True)), service.channels[0])
    target_id = channel["id"]
    logger.info("Using channel ID=%s Title=%s", channel["id"], channel.get("title"))

    # Minimal "frame" used to create snapshots (if enabled). In production, you would use channel snapshot frames.
    # Here we create a plain white image of configured size.
    blank_frame = 255 * np.ones((FRAME_H, FRAME_W, 3), dtype="uint8")

    last_event_time = 0.0
    last_recognized_face_id: Optional[str] = None

    try:
        while True:
            # Call external detection API
            try:
                resp = requests.post(SAMPLE_API_URL, json={"server_uid": server_uid}, timeout=API_TIMEOUT)
                data = resp.json()
            except Exception as e:
                logger.warning("Detection API call failed: %s", e)
                data = {"yolo": [], "faces": []}

            # Ensure data has expected keys
            detections = data.get("yolo", [])
            faces = data.get("faces", [])

            # Filter recognized faces (name != Unknown)
            recognized_faces = [f for f in faces if (f.get("name") and f.get("name") != "Unknown")]

            if not recognized_faces:
                # Nothing recognized - wait and continue
                await asyncio.sleep(0.5)
                continue

            face = recognized_faces[0]
            face_id = face.get("person_id")

            # Duplicate suppression: skip if same person recently pushed
            now = asyncio.get_event_loop().time()
            if face_id is not None and face_id == last_recognized_face_id:
                await asyncio.sleep(0.5)
                continue

            # Throttle events
            if now - last_event_time < MIN_SECONDS_BETWEEN_EVENTS:
                await asyncio.sleep(0.5)
                continue

            last_event_time = now
            last_recognized_face_id = face_id

            # Build event: use blank_frame as a snapshot if include_snapshot else pass None
            frame_for_event = blank_frame if INCLUDE_SNAPSHOT else None

            event_wrapper = generate_event_object_from_yolo(
                target_id=target_id,
                frame=frame_for_event,
                detections=detections,
                model_names=None,
                face_results=[face],
                include_snapshot=False,
                include_face_crops=False
            )

            # Debug: print metadata objects
            logger.info("---- METADATA OBJECTS SENT TO EVO ----")
            for m in event_wrapper.event.metadataObjects:
                logger.info(
                    f"CLASS={m.className}, BOX=({m.x:.3f}, {m.y:.3f}, {m.width:.3f}, {m.height:.3f}), kind={m.kind}"
                )
            logger.info("---- END METADATA ----")

            # Push event to EVO using the same working method from your app.py
            try:
                service.trigger_external_service_event(event_wrapper.event)
                logger.info("📤 Sent event: %s", face.get("name"))
            except Exception as e:
                logger.exception("Failed to trigger external service event: %s", e)

            # Optional: save event to DB for auditing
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

            # small yield before next iteration
            await asyncio.sleep(0.5)

    except asyncio.CancelledError:
        logger.info("run_service_for_server cancelled.")
    except Exception:
        logger.exception("Error in run_service_for_server loop")
    finally:
        try:
            await service.close()
        except Exception:
            pass


async def main():
    # create controllers and read registration
    app_controller = AppController()
    db_controller = DatabaseController("events.db")  # file for event DB
    registration_data = read_registration_data()

    # iterate configured servers and start tasks
    servers_config = app_controller.get_servers()
    tasks = []
    for server_cfg in servers_config:
        if not server_cfg.get("enabled", True):
            continue
        server_uid = server_cfg.get("uid")
        if not server_uid:
            logger.warning("Server config missing uid, skipping: %s", server_cfg)
            continue
        # start a per-server task
        tasks.append(run_service_for_server(app_controller, db_controller, server_uid, registration_data))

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
