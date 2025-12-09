
# # ##################### With face validation ################################

# # """
# # helper_utils.py
# # YOLO + Face recognition event generator utilities for the ExternalService pipeline.

# # Produces EsEvent / EsEventWrapper objects consumable by Luxriot EVO.
# # """

# # import base64
# # import cv2
# # from typing import List, Optional, Dict, Any, Sequence

# # from utils.es_dataclasses import EsMetadataObject, EsEvent, EsEventWrapper
# # from utils.date_utils import oadate_now, unix_time_now_utc_ms

# # import logging
# # logger = logging.getLogger(__name__)

# # def encode_frame_to_data_uri(frame, image_format: str = ".jpg") -> str:
# #     """
# #     Encode BGR frame (numpy array) to a data URI base64 string.
# #     Keep use minimal (only full-frame snapshot if requested).
# #     """
# #     ret, buf = cv2.imencode(image_format, frame)
# #     if not ret:
# #         raise RuntimeError("Failed to encode frame to image")
# #     b64 = base64.b64encode(buf).decode("utf-8")
# #     mime = "image/jpeg" if image_format.lower().endswith(("jpg","jpeg")) else "image/png"
# #     return f"data:{mime};base64,{b64}"

# # def detections_to_metadata_objects(
# #     frame,
# #     detections: Sequence,
# #     model_names: Optional[Dict[int, str]] = None,
# #     display_time_ms: int = 3000
# # ) -> List[EsMetadataObject]:
# #     h, w = frame.shape[:2]
# #     metadata = []

# #     for det in detections:
# #         x1, y1, x2, y2, conf, cls = det
# #         x1, y1, x2, y2 = float(x1), float(y1), float(x2), float(y2)
# #         conf = float(conf)
# #         cls = int(cls)

# #         nx = x1 / w
# #         ny = y1 / h
# #         nwidth = (x2 - x1) / w
# #         nheight = (y2 - y1) / h

# #         classname = model_names[cls] if model_names and cls in model_names else str(cls)

# #         obj = EsMetadataObject(
# #             x=max(0.0, nx),
# #             y=max(0.0, ny),
# #             width=max(0.0, nwidth),
# #             height=max(0.0, nheight),
# #             id=str(cls),
# #             classId=cls,
# #             className=classname,
# #             value=f"{conf:.4f}",
# #             attributes="",
# #             accuracy=conf,
# #             displayTimeLive=display_time_ms,
# #             displayTimeArchive=display_time_ms,
# #             kind="object"
# #         )
# #         metadata.append(obj)

# #     return metadata

# # def faces_to_metadata_objects(
# #     frame,
# #     faces: Sequence,
# #     display_time_ms: int = 5000
# # ) -> List[EsMetadataObject]:
# #     """
# #     Convert face recognizer results into EsMetadataObject list.
# #     Important: do NOT include face crop base64 URIs here (they are large).
# #     """
# #     h, w = frame.shape[:2]
# #     metadata = []

# #     for i, f in enumerate(faces):
# #         x1, y1, x2, y2 = f["bbox"]
# #         x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

# #         nx = max(0.0, x1 / w)
# #         ny = max(0.0, y1 / h)
# #         nwidth = max(0.0, (x2 - x1) / w)
# #         nheight = max(0.0, (y2 - y1) / h)

# #         person_id = f.get("person_id") if f.get("person_id") is not None else f"face_{i}"
# #         name = f.get("name", "Unknown")
# #         yaw = f.get("yaw", 0.0)
# #         landmarks = f.get("landmarks", None)

# #         attrs = []
# #         attrs.append(f"yaw:{yaw:.1f}")
# #         if landmarks:
# #             try:
# #                 le = landmarks.get("left_eye")
# #                 re = landmarks.get("right_eye")
# #                 if le is not None and re is not None:
# #                     attrs.append("eyes")
# #             except Exception:
# #                 pass

# #         attributes_str = ",".join(attrs)

# #         obj = EsMetadataObject(
# #             x=nx,
# #             y=ny,
# #             width=nwidth,
# #             height=nheight,
# #             id=f"{person_id}_{unix_time_now_utc_ms()}",
# #             classId=999,
# #             className=name,
# #             value=name,
# #             attributes=attributes_str,
# #             accuracy=1.0,
# #             displayTimeLive=display_time_ms,
# #             displayTimeArchive=display_time_ms,
# #             kind="object"
# #         )
# #         metadata.append(obj)

# #     return metadata

# # def detections_to_string(detections, model_names: Optional[Dict[int, str]] = None) -> str:
# #     lines = []
# #     for det in detections:
# #         x1, y1, x2, y2, conf, cls = det
# #         cls = int(cls)
# #         class_name = model_names[cls] if model_names and cls in model_names else str(cls)
# #         lines.append(f"{class_name}:{conf:.3f}:{int(x1)},{int(y1)},{int(x2)},{int(y2)}")
# #     return "\r\n".join(lines)

# # def dict_to_eventdata_string(d: dict) -> str:
# #     parts = []
# #     for k, v in d.items():
# #         parts.append(f"{k}:{v}")
# #     return "\r\n".join(parts) + "\r\n"

# # def generate_event_object_from_yolo(
# #     target_id: int,
# #     frame,
# #     detections,
# #     model_names: Optional[Dict[int, str]] = None,
# #     face_results: Optional[Sequence] = None,
# #     include_snapshot: bool = False,
# #     include_face_crops: bool = False
# # ) -> EsEventWrapper:
# #     detection_text = detections_to_string(detections, model_names)
# #     yolo_metadata = detections_to_metadata_objects(frame, detections, model_names) if detections else []
# #     face_metadata = faces_to_metadata_objects(frame, face_results or []) if face_results else []

# #     metadata_objects = yolo_metadata + face_metadata

# #     event_data_dict: Dict[str, Any] = {
# #         "Detections": detection_text,
# #         "FrameTime": str(unix_time_now_utc_ms())
# #     }

# #     # include full frame snapshot (optional)
# #     if include_snapshot and frame is not None:
# #         try:
# #             snapshot_uri = encode_frame_to_data_uri(frame, image_format=".jpg")
# #             event_data_dict["Picture"] = snapshot_uri
# #         except Exception as e:
# #             logger.exception("Failed to encode snapshot for event: %s", e)

# #     # IMPORTANT: we removed attaching face crop base64 strings to event_data to avoid large payloads.
# #     # If you need face crops in EVO, prefer saving to disk or a separate thumbnail URL and include the URL only.

# #     event_data_string = dict_to_eventdata_string(event_data_dict)

# #     externalEvent = EsEvent(
# #         targetId=target_id,
# #         eventData=event_data_string,
# #         targetEvents=['_evt_any'],
# #         metadataObjects=metadata_objects,
# #         time=oadate_now()
# #     )

# #     wrapper = EsEventWrapper(
# #         event=externalEvent,
# #         text=detection_text,
# #         unix_time_ms=unix_time_now_utc_ms()
# #     )

# #     return wrapper

# # # Backwards-compatible wrapper
# # def generate_event_object(target_id, frame=None, detections=None):
# #     if detections is None:
# #         raise RuntimeError("generate_event_object() random mode removed. Provide YOLO detections.")
# #     return generate_event_object_from_yolo(target_id, frame, detections)


# # #########################################################################################


# ##################### With face validation ################################

# """
# helper_utils.py
# YOLO + Face recognition event generator utilities for the ExternalService pipeline.

# Produces EsEvent / EsEventWrapper objects consumable by Luxriot EVO.
# """

# import base64
# import cv2
# from typing import List, Optional, Dict, Any, Sequence

# from utils.es_dataclasses import EsMetadataObject, EsEvent, EsEventWrapper
# from utils.date_utils import oadate_now, unix_time_now_utc_ms

# import logging
# logger = logging.getLogger(__name__)


# # ============================================================
# # Safety-Added Version
# # ============================================================

# def encode_frame_to_data_uri(frame, image_format: str = ".jpg") -> str:
#     if frame is None:
#         raise RuntimeError("encode_frame_to_data_uri(): frame is None")

#     ret, buf = cv2.imencode(image_format, frame)
#     if not ret:
#         raise RuntimeError("Failed to encode frame to image")
#     b64 = base64.b64encode(buf).decode("utf-8")
#     mime = "image/jpeg" if image_format.lower().endswith(("jpg","jpeg")) else "image/png"
#     return f"data:{mime};base64,{b64}"


# def detections_to_metadata_objects(
#     frame,
#     detections: Sequence,
#     model_names: Optional[Dict[int, str]] = None,
#     display_time_ms: int = 3000
# ) -> List[EsMetadataObject]:

#     # --- SAFETY FIX ---
#     if frame is None:
#         return []
#     if detections is None:
#         detections = []
#     # -------------------

#     h, w = frame.shape[:2]
#     metadata = []

#     for det in detections:
#         x1, y1, x2, y2, conf, cls = det
#         x1, y1, x2, y2 = float(x1), float(y1), float(x2), float(y2)
#         conf = float(conf)
#         cls = int(cls)

#         nx = x1 / w
#         ny = y1 / h
#         nwidth = (x2 - x1) / w
#         nheight = (y2 - y1) / h

#         classname = model_names[cls] if model_names and cls in model_names else str(cls)

#         obj = EsMetadataObject(
#             x=max(0.0, nx),
#             y=max(0.0, ny),
#             width=max(0.0, nwidth),
#             height=max(0.0, nheight),
#             id=str(cls),
#             classId=cls,
#             className=classname,
#             value=f"{conf:.4f}",
#             attributes="",
#             accuracy=conf,
#             displayTimeLive=display_time_ms,
#             displayTimeArchive=display_time_ms,
#             kind="object"
#         )
#         metadata.append(obj)

#     return metadata


# def faces_to_metadata_objects(
#     frame,
#     faces: Sequence,
#     display_time_ms: int = 5000
# ) -> List[EsMetadataObject]:

#     # --- SAFETY FIX ---
#     if frame is None:
#         return []
#     if faces is None:
#         faces = []
#     # -------------------

#     h, w = frame.shape[:2]
#     metadata = []

#     for i, f in enumerate(faces):
#         x1, y1, x2, y2 = f["bbox"]
#         x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

#         nx = max(0.0, x1 / w)
#         ny = max(0.0, y1 / h)
#         nwidth = max(0.0, (x2 - x1) / w)
#         nheight = max(0.0, (y2 - y1) / h)

#         person_id = f.get("person_id") if f.get("person_id") is not None else f"face_{i}"
#         name = f.get("name", "Unknown")
#         yaw = f.get("yaw", 0.0)
#         landmarks = f.get("landmarks", None)

#         attrs = []
#         attrs.append(f"yaw:{yaw:.1f}")
#         if landmarks:
#             try:
#                 le = landmarks.get("left_eye")
#                 re = landmarks.get("right_eye")
#                 if le is not None and re is not None:
#                     attrs.append("eyes")
#             except Exception:
#                 pass

#         attributes_str = ",".join(attrs)

#         obj = EsMetadataObject(
#             x=nx,
#             y=ny,
#             width=nwidth,
#             height=nheight,
#             id=f"{person_id}_{unix_time_now_utc_ms()}",
#             classId=999,
#             className=name,
#             value=name,
#             attributes=attributes_str,
#             accuracy=1.0,
#             displayTimeLive=display_time_ms,
#             displayTimeArchive=display_time_ms,
#             kind="object"
#         )
#         metadata.append(obj)

#     return metadata


# def detections_to_string(detections, model_names: Optional[Dict[int, str]] = None) -> str:
#     if detections is None:
#         return ""

#     lines = []
#     for det in detections:
#         x1, y1, x2, y2, conf, cls = det
#         cls = int(cls)
#         class_name = model_names[cls] if model_names and cls in model_names else str(cls)
#         lines.append(f"{class_name}:{conf:.3f}:{int(x1)},{int(y1)},{int(x2)},{int(y2)}")
#     return "\r\n".join(lines)


# def dict_to_eventdata_string(d: dict) -> str:
#     parts = []
#     for k, v in d.items():
#         parts.append(f"{k}:{v}")
#     return "\r\n".join(parts) + "\r\n"


# def generate_event_object_from_yolo(
#     target_id: int,
#     frame,
#     detections,
#     model_names: Optional[Dict[int, str]] = None,
#     face_results: Optional[Sequence] = None,
#     include_snapshot: bool = False,
#     include_face_crops: bool = False
# ) -> EsEventWrapper:

#     # Safety fixes
#     if detections is None:
#         detections = []
#     if face_results is None:
#         face_results = []
#     if frame is None:
#         # avoid crash, but cannot encode snapshot
#         logger.warning("Frame is None in event generation — skipping metadata.")
#         yolo_metadata = []
#         face_metadata = []
#         detection_text = ""
#     else:
#         detection_text = detections_to_string(detections, model_names)
#         yolo_metadata = detections_to_metadata_objects(frame, detections, model_names)
#         face_metadata = faces_to_metadata_objects(frame, face_results)

#     metadata_objects = yolo_metadata + face_metadata

#     event_data_dict: Dict[str, Any] = {
#         "Detections": detection_text,
#         "FrameTime": str(unix_time_now_utc_ms())
#     }

#     if include_snapshot and frame is not None:
#         try:
#             snapshot_uri = encode_frame_to_data_uri(frame, image_format=".jpg")
#             event_data_dict["Picture"] = snapshot_uri
#         except Exception as e:
#             logger.exception("Failed to encode snapshot: %s", e)

#     event_data_string = dict_to_eventdata_string(event_data_dict)

#     externalEvent = EsEvent(
#         targetId=target_id,
#         eventData=event_data_string,
#         targetEvents=['_evt_any'],
#         metadataObjects=metadata_objects,
#         time=oadate_now()
#     )

#     wrapper = EsEventWrapper(
#         event=externalEvent,
#         text=detection_text,
#         unix_time_ms=unix_time_now_utc_ms()
#     )

#     return wrapper


# def generate_event_object(target_id, frame=None, detections=None):
#     if detections is None:
#         raise RuntimeError("generate_event_object() requires detections.")
#     return generate_event_object_from_yolo(target_id, frame, detections)



###########################################


##################### With face validation ################################

"""
helper_utils.py
YOLO + Face recognition event generator utilities for the ExternalService pipeline.

Produces EsEvent / EsEventWrapper objects consumable by Luxriot EVO.
"""

import base64
import cv2
from typing import List, Optional, Dict, Any, Sequence

from utils.es_dataclasses import EsMetadataObject, EsEvent, EsEventWrapper
from utils.date_utils import oadate_now, unix_time_now_utc_ms

import logging
logger = logging.getLogger(__name__)


# ============================================================
# Safety-Added Version
# ============================================================

def encode_frame_to_data_uri(frame, image_format: str = ".jpg") -> str:
    if frame is None:
        raise RuntimeError("encode_frame_to_data_uri(): frame is None")

    ret, buf = cv2.imencode(image_format, frame)
    if not ret:
        raise RuntimeError("Failed to encode frame to image")
    b64 = base64.b64encode(buf).decode("utf-8")
    mime = "image/jpeg" if image_format.lower().endswith(("jpg","jpeg")) else "image/png"
    return f"data:{mime};base64,{b64}"

###########################################################3
# def detections_to_metadata_objects(
#     frame,
#     detections: Sequence,
#     model_names: Optional[Dict[int, str]] = None,
#     display_time_ms: int = 5000
# ) -> List[EsMetadataObject]:

#     # --- SAFETY FIX ---
#     if frame is None:
#         return []
#     if detections is None:
#         detections = []
#     # -------------------

#     h, w = frame.shape[:2]
#     metadata = []

#     for det in detections:
#         # x1, y1, x2, y2, conf, cls = det
# ##################################################################      
#         x1, y1, x2, y2, conf, cls = map(float, det[:6])

#         x1, y1, x2, y2 = float(x1), float(y1), float(x2), float(y2)
#         conf = float(conf)
#         cls = int(cls)


#         nx = float(x1 / w)
#         ny = float(y1 / h)
#         nwidth = float((x2 - x1) / w)
#         nheight = float((y2 - y1) / h)
# #################################################################

#         # nx = x1 / w
#         # ny = y1 / h
#         # nwidth = (x2 - x1) / w
#         # nheight = (y2 - y1) / h

#         # classname = model_names[cls] if model_names and cls in model_names else str(cls)

#         # if model_names and cls in model_names:
#         #     classname = model_names[cls]
#         # else:
#         #     classname = "person" if cls == 0 else str(cls)


#                 # SAFE class name mapping for EVO
#         if model_names and int(cls) in model_names:
#             classname = model_names[int(cls)]
#         else:
#             # Always mark person detections as "person"
#             if int(cls) == 0:
#                 classname = "person"
#             else:
#                 classname = f"class_{cls}"


#         # color_attr = "color=0,255,0"
#         obj = EsMetadataObject(
#             x=max(0.0, nx),
#             y=max(0.0, ny),
#             width=max(0.0, nwidth),
#             height=max(0.0, nheight),
#             id=str(cls),
#             classId=cls,
#             className=classname,
#             value=f"{conf:.4f}",
#             attributes="",
#             accuracy=conf,
#             displayTimeLive=display_time_ms,
#             displayTimeArchive=display_time_ms,
#             kind="object"
            
#         )
#         metadata.append(obj)

#     return metadata

############################################

def detections_to_metadata_objects(
    frame,
    detections: Sequence,
    model_names: Optional[Dict[int, str]] = None,
    display_time_ms: int = 5000
) -> List[EsMetadataObject]:

    if frame is None:
        return []
    if detections is None:
        detections = []

    h, w = frame.shape[:2]
    metadata = []

    for det in detections:

        # --- FORCE PYTHON TYPES ---
        x1, y1, x2, y2, conf, cls = map(float, det[:6])
        cls = int(cls)
        conf = float(conf)

        # --- NORMALIZE ---
        nx = float(x1 / w)
        ny = float(y1 / h)
        nwidth = float((x2 - x1) / w)
        nheight = float((y2 - y1) / h)

        # --- CLAMP VALUES (EVO cannot handle zero width/height) ---
        nwidth = max(nwidth, 0.001)
        nheight = max(nheight, 0.001)

        # --- CLASS NAME ---
        if model_names and cls in model_names:
            classname = model_names[cls]
        else:
            classname = "person" if cls == 0 else f"class_{cls}"

        # --- EVO-SAFE METADATA OBJECT ---
        # obj = EsMetadataObject(
        #     x=float(nx),
        #     y=float(ny),
        #     width=float(nwidth),
        #     height=float(nheight),
        #     id=str(cls),
        #     classId=int(cls),                # must be int
        #     className=classname,
        #     value=classname,                 # EVO expects string label
        #     attributes="",                   # must be simple string
        #     # description="object detection",  # required based on your working file
        #     accuracy=float(conf),
        #     displayTimeLive=int(display_time_ms),
        #     displayTimeArchive=int(display_time_ms)
        #     # kind="object"
        #     # ❌ kind removed — EVO does not support it
        # )



        obj = EsMetadataObject(
        x=max(0.0, nx),
        y=max(0.0, ny),
        width=max(0.0, nwidth),
        height=max(0.0, nheight),
        id=str(cls),
        classId=cls,
        className=classname,
        value=f"{conf:.4f}",
        attributes="",
        accuracy=conf,
        displayTimeLive=display_time_ms,
        displayTimeArchive=display_time_ms,
        kind="object"
    )

        # obj = EsMetadataObject(
        # x=float(nx),
        # y=float(ny),
        # width=float(nwidth),
        # height=float(nheight),


        # id=str(cls),
        # classId=cls,                       # FIXED
        # className=classname,
        # value=classname,

        # # id=str(cls),
        # # classId=1,                # FIXED
        # # className="person",
        # # value="person",
        # attributes="",            
        # # description="person",     # REQUIRED
        # accuracy=conf,
        # displayTimeLive=5000,
        # displayTimeArchive=5000)


        metadata.append(obj)

    return metadata

########################################
def faces_to_metadata_objects(
    frame,
    faces: Sequence,
    display_time_ms: int = 5000
) -> List[EsMetadataObject]:

    # --- SAFETY FIX ---
    if frame is None:
        return []
    if faces is None:
        faces = []
    # -------------------

    h, w = frame.shape[:2]
    metadata = []

    for i, f in enumerate(faces):
        x1, y1, x2, y2 = f["bbox"]
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

        nx = max(0.0, x1 / w)
        ny = max(0.0, y1 / h)
        nwidth = max(0.0, (x2 - x1) / w)
        nheight = max(0.0, (y2 - y1) / h)

        person_id = f.get("person_id") if f.get("person_id") is not None else f"face_{i}"
        name = f.get("name", "Unknown")
        yaw = f.get("yaw", 0.0)
        landmarks = f.get("landmarks", None)

        attrs = []
        attrs.append(f"yaw:{yaw:.1f}")
        if landmarks:
            try:
                le = landmarks.get("left_eye")
                re = landmarks.get("right_eye")
                if le is not None and re is not None:
                    attrs.append("eyes")
            except Exception:
                pass

        attributes_str = ",".join(attrs)

        name = f.get("name", "Unknown")
        status = f.get("status", "").lower() if f.get("status") else ""

        # --- SELECT METADATA COLOR ---
        if status == "blocked":
            color_attr = "color=255,0,0"          # red
        elif name != "Unknown":
            color_attr = "color=0,0,255"          # blue (known face)
        else:
            color_attr = "color=0,255,255"        # yellow (unknown)

        # merge with yaw/landmarks attributes
        if attributes_str:
            attributes_str += "," + color_attr
        else:
            attributes_str = color_attr

        # obj = EsMetadataObject(
        #     x=nx,
        #     y=ny,
        #     width=nwidth,
        #     height=nheight,
        #     id=f"{person_id}_{unix_time_now_utc_ms()}",
        #     classId=3,
        #     className=name,
        #     value=name,
        #     attributes=attributes_str,
        #     accuracy=1.0,
        #     displayTimeLive=display_time_ms,
        #     displayTimeArchive=display_time_ms
        #     # kind="object"
        # )
        obj = EsMetadataObject(
        x=float(nx),
        y=float(ny),
        width=float(nwidth),
        height=float(nheight),
        id=str(person_id or 2),
        classId=2,                # FIXED
        className=name,
        value=name,
        attributes="",            # FIXED
        # description="face",       # REQUIRED (your working metadata uses it)
        accuracy=1.0,
        displayTimeLive=5000,
        displayTimeArchive=5000
    )



        metadata.append(obj)

    return metadata


def detections_to_string(detections, model_names: Optional[Dict[int, str]] = None) -> str:
    if detections is None:
        return ""

    lines = []
    for det in detections:
        x1, y1, x2, y2, conf, cls = det
        cls = int(cls)
        class_name = model_names[cls] if model_names and cls in model_names else str(cls)
        lines.append(f"{class_name}:{conf:.3f}:{int(x1)},{int(y1)},{int(x2)},{int(y2)}")
    return "\r\n".join(lines)


def dict_to_eventdata_string(d: dict) -> str:
    parts = []
    for k, v in d.items():
        parts.append(f"{k}:{v}")
    return "\r\n".join(parts) + "\r\n"


def generate_event_object_from_yolo(
    target_id: int,
    frame,
    detections,
    model_names: Optional[Dict[int, str]] = None,
    face_results: Optional[Sequence] = None,
    include_snapshot: bool = False,
    include_face_crops: bool = False
) -> EsEventWrapper:

    # Safety fixes
    if detections is None:
        detections = []
    if face_results is None:
        face_results = []
    if frame is None:
        # avoid crash, but cannot encode snapshot
        logger.warning("Frame is None in event generation — skipping metadata.")
        yolo_metadata = []
        face_metadata = []
        detection_text = ""
    else:
        detection_text = detections_to_string(detections, model_names)
        yolo_metadata = detections_to_metadata_objects(frame, detections, model_names)
        face_metadata = faces_to_metadata_objects(frame, face_results)

    metadata_objects = yolo_metadata + face_metadata

    # event_data_dict: Dict[str, Any] = {
    #     "Detections": detection_text,
    #     "FrameTime": str(unix_time_now_utc_ms())
    # }

    event_data_dict: Dict[str, Any] = {
        "Detections": detection_text,
        "FrameTime": str(unix_time_now_utc_ms())
    }

    # -------------------------------
    # ADD FACE DETAILS HERE
    # -------------------------------
    if face_results and len(face_results) > 0:
        f = face_results[0]
        event_data_dict["PersonName"] = f.get("name", "Unknown")
        event_data_dict["PersonID"] = f.get("person_id", "")
        # event_data_dict["Yaw"] = f.get("yaw", 0.0)

        # Optional extra attributes from your DB (role, status…)
        if "category" in f:
            event_data_dict["Category"] = f["category"]
        if "role" in f:
            event_data_dict["Role"] = f["role"]
        if "status" in f:
            event_data_dict["Status"] = f["status"]


    if include_snapshot and frame is not None:
        try:
            snapshot_uri = encode_frame_to_data_uri(frame, image_format=".jpg")
            event_data_dict["Picture"] = snapshot_uri
        except Exception as e:
            logger.exception("Failed to encode snapshot: %s", e)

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
        text=detection_text,
        unix_time_ms=unix_time_now_utc_ms()
    )


    # ==========================
    # DEBUG: FULL EVENT PAYLOAD
    # ==========================
    try:
        import json
        logger.error("\n\n===== FULL EVENT SENT TO EVO =====")
        logger.error(json.dumps(externalEvent.to_dict(), indent=2))
        logger.error("===== END EVENT =====\n\n")
    except Exception as e:
        logger.exception(f"Failed to dump event JSON: {e}")

    return wrapper


def generate_event_object(target_id, frame=None, detections=None):
    if detections is None:
        raise RuntimeError("generate_event_object() requires detections.")
    return generate_event_object_from_yolo(target_id, frame, detections)


########################### with bounding box + metadta 


import base64
import cv2
from typing import List, Optional, Dict, Any, Sequence

from utils.es_dataclasses import EsMetadataObject, EsEvent, EsEventWrapper
from utils.date_utils import oadate_now, unix_time_now_utc_ms

import logging
logger = logging.getLogger(__name__)

# snapshot encoder (same as your working file)
def encode_frame_to_data_uri(frame, image_format: str = ".jpg") -> str:
    if frame is None:
        raise RuntimeError("encode_frame_to_data_uri(): frame is None")
    ret, buf = cv2.imencode(image_format, frame)
    if not ret:
        raise RuntimeError("Failed to encode frame to image")
    b64 = base64.b64encode(buf).decode("utf-8")
    mime = "image/jpeg" if image_format in [".jpg", ".jpeg"] else "image/png"
    return f"data:{mime};base64,{b64}"

# working person->metadata (unchanged)
def yolo_person_to_metadata(frame, detections) -> List[EsMetadataObject]:
    if frame is None:
        return []
    if detections is None:
        detections = []

    h, w = frame.shape[:2]
    metadata = []

    for det in detections:
        x1, y1, x2, y2, conf, cls = det
        cls = int(cls)
        if cls != 0:
            continue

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
            id="0",                     # keep same working ID (your working code)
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

# detections -> text (unchanged)
def detections_to_string(detections, model_names: Optional[Dict[int, str]] = None) -> str:
    if detections is None:
        return ""
    lines = []
    for det in detections:
        x1, y1, x2, y2, conf, cls = det
        class_name = "person" if int(cls) == 0 else str(int(cls))
        lines.append(f"{class_name}:{conf:.3f}:{int(x1)},{int(y1)},{int(x2)},{int(y2)}")
    return "\r\n".join(lines)

# dict -> event string (unchanged)
def dict_to_eventdata_string(d: dict) -> str:
    return "".join([f"{k}:{v}\r\n" for k, v in d.items()])

# FINAL: generate event object that includes only person metadata objects,
# and places face metadata (no boxes) into eventData fields.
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

    # Person metadata (keeps working behavior + bounding boxes)
    yolo_metadata = yolo_person_to_metadata(frame, detections)

    # IMPORTANT: do NOT create EsMetadataObject entries for faces (no bounding boxes).
    # Instead, include face metadata in the eventData dictionary only.
    event_data_dict: Dict[str, Any] = {
        "Detections": detections_to_string(detections, model_names),
        "FrameTime": str(unix_time_now_utc_ms())
    }

    # If there are face results, put them into event_data_dict as text fields.
    # We still protect against None/empty values so EVO doesn't receive nulls.
    if face_results and len(face_results) > 0:
        # first face fields for backward compatibility
        first = face_results[0]
        event_data_dict["PersonName"] = (first.get("name") or "Unknown")
        event_data_dict["PersonID"] = first.get("person_id", "")

        # Add optional extras for the first face if present
        if "category" in first:
            event_data_dict["Category"] = first["category"]
        if "role" in first:
            event_data_dict["Role"] = first["role"]
        if "status" in first:
            event_data_dict["Status"] = first["status"]

        # Add enumerated face metadata (no boxes). Keys: Face0_Name, Face0_ID, Face0_Status...
        for i, f in enumerate(face_results):
            name = f.get("name") or "Unknown"
            person_id = f.get("person_id", "")
            status = f.get("status", "")
            category = f.get("category", "")
            role = f.get("role", "")
            # Add safe string values (no None)
            event_data_dict[f"Face{i}_Name"] = str(name)
            event_data_dict[f"Face{i}_ID"] = str(person_id)
            if status != "":
                event_data_dict[f"Face{i}_Status"] = str(status)
            if category != "":
                event_data_dict[f"Face{i}_Category"] = str(category)
            if role != "":
                event_data_dict[f"Face{i}_Role"] = str(role)

    # Optionally include snapshot
    if include_snapshot and frame is not None:
        try:
            event_data_dict["Picture"] = encode_frame_to_data_uri(frame, image_format=".jpg")
        except Exception as e:
            logger.exception("Failed to encode snapshot: %s", e)

    # Only person metadata objects are sent; face bounding boxes are NOT included.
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

    # debug dump to inspect
    try:
        import json
        logger.debug("\n\n===== FULL EVENT SENT TO EVO =====")
        logger.debug(json.dumps(externalEvent.to_dict(), indent=2))
        logger.debug("===== END EVENT =====\n\n")
    except Exception:
        pass

    return wrapper

# legacy entrypoint
def generate_event_object(target_id, frame=None, detections=None):
    return generate_event_object_from_yolo(target_id, frame, detections)
