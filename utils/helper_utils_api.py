# === helper_utils.py ===
# Simplified, robust helper utilities for testing (Option A)
# - Keeps person bounding boxes (working format)
# - Adds face metadata to eventData only (no face boxes)

import base64
import cv2
from typing import List, Optional, Dict, Any, Sequence

from utils.es_dataclasses import EsMetadataObject, EsEvent, EsEventWrapper
from utils.date_utils import oadate_now, unix_time_now_utc_ms

import logging
logger = logging.getLogger(__name__)


def encode_frame_to_data_uri(frame, image_format: str = ".jpg") -> str:
    if frame is None:
        raise RuntimeError("encode_frame_to_data_uri(): frame is None")
    ret, buf = cv2.imencode(image_format, frame)
    if not ret:
        raise RuntimeError("Failed to encode frame to image")
    b64 = base64.b64encode(buf).decode("utf-8")
    mime = "image/jpeg" if image_format in [".jpg", ".jpeg"] else "image/png"
    return f"data:{mime};base64,{b64}"


# --- Person metadata (exact working format) ---
def yolo_person_to_metadata(frame, detections) -> List[EsMetadataObject]:
    if frame is None:
        return []

    if detections is None:
        detections = []

    h, w = frame.shape[:2]
    metadata = []

    for det in detections:

        # -----------------------------
        # SUPPORT BOTH tuple AND dict
        # -----------------------------
        if isinstance(det, (list, tuple)) and len(det) >= 6:
            x1, y1, x2, y2, conf, cls = det

        elif isinstance(det, dict):
            try:
                x1, y1, x2, y2 = det["bbox"]
                conf = det.get("conf", 0.9)
                cls = det.get("class_id", 0)
            except Exception:
                continue

        else:
            continue

        # only track persons
        if int(cls) != 0:
            continue

        # normalize
        nx = float(x1 / w)
        ny = float(y1 / h)
        nwidth = float((x2 - x1) / w)
        nheight = float((y2 - y1) / h)
        nwidth = max(nwidth, 0.001)
        nheight = max(nheight, 0.001)

        obj = EsMetadataObject(
            x=nx,
            y=ny,
            width=nwidth,
            height=nheight,
            id="0",                 # keep consistent with EVO working format
            classId=0,
            className="person",
            value="person",
            attributes="",
            accuracy=float(conf),
            displayTimeLive=5000,
            displayTimeArchive=5000
        )

        metadata.append(obj)

    return metadata



# --- convert detections to text for eventData ---
def detections_to_string(detections, model_names: Optional[Dict[int, str]] = None) -> str:
    if detections is None:
        return ""
    lines = []
    for det in detections:
        try:
            x1, y1, x2, y2, conf, cls = det
        except Exception:
            # support dict form
            try:
                x1, y1, x2, y2 = det["bbox"]
                conf = det.get("conf", 0.0)
                cls = det.get("class_id", 0)
            except Exception:
                continue
        class_name = model_names[cls] if (model_names and cls in model_names) else ("person" if int(cls) == 0 else str(int(cls)))
        lines.append(f"{class_name}:{conf:.3f}:{int(x1)},{int(y1)},{int(x2)},{int(y2)}")
    return "\r\n".join(lines)


def dict_to_eventdata_string(d: dict) -> str:
    return "".join([f"{k}:{v}\r\n" for k, v in d.items()])


# --- Final event builder: Person boxes kept; faces => eventData only (Option A) ---

def generate_event_object_from_yolo(
    target_id: int,
    frame,
    detections,
    model_names: Optional[Dict[int, str]] = None,
    face_results: Optional[Sequence] = None,
    include_snapshot: bool = False,
    include_face_crops: bool = False
) -> EsEventWrapper:

    if detections is None:
        detections = []
    if face_results is None:
        face_results = []

    yolo_metadata = yolo_person_to_metadata(frame, detections)

    event_data_dict: Dict[str, Any] = {
        "Detections": detections_to_string(detections, model_names),
        "FrameTime": str(unix_time_now_utc_ms())
    }

    # Add face textual metadata only (no face boxes)
    if face_results and len(face_results) > 0:
        first = face_results[0]
        event_data_dict["PersonName"] = (first.get("name") or "Unknown")
        event_data_dict["PersonID"] = first.get("person_id", "")
        if "category" in first:
            event_data_dict["Category"] = first["category"]
        if "role" in first:
            event_data_dict["Role"] = first["role"]
        if "status" in first:
            event_data_dict["Status"] = first["status"]

        for i, f in enumerate(face_results):
            name = f.get("name") or "Unknown"
            person_id = f.get("person_id", "")
            status = f.get("status", "")
            category = f.get("category", "")
            role = f.get("role", "")
            event_data_dict[f"Face{i}_Name"] = str(name)
            event_data_dict[f"Face{i}_ID"] = str(person_id)
            if status != "":
                event_data_dict[f"Face{i}_Status"] = str(status)
            if category != "":
                event_data_dict[f"Face{i}_Category"] = str(category)
            if role != "":
                event_data_dict[f"Face{i}_Role"] = str(role)

    if include_snapshot and frame is not None:
        try:
            event_data_dict["Picture"] = encode_frame_to_data_uri(frame, image_format=".jpg")
        except Exception as e:
            logger.exception("Failed to encode snapshot: %s", e)

    metadata_objects = yolo_metadata
    event_data_string = dict_to_eventdata_string(event_data_dict)

    externalEvent = EsEvent(
        targetId=target_id,
        eventData=event_data_string,
        targetEvents=['_evt_any'],
        metadataObjects=metadata_objects,
        time=oadate_now()
    )

    wrapper = EsEventWrapper(
        event=externalEvent,
        text=event_data_dict["Detections"],
        unix_time_ms=unix_time_now_utc_ms()
    )

    # debug
    try:
        import json
        logger.debug("\n\n===== FULL EVENT SENT TO EVO =====")
        logger.debug(json.dumps(externalEvent.to_dict(), indent=2))
        logger.debug("===== END EVENT =====\n\n")
    except Exception:
        pass

    return wrapper