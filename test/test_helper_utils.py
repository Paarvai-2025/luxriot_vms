# # import random

# # from utils.date_utils import oadate_now, unix_time_now_utc_ms
# # from utils.es_dataclasses import EsMetadataObject, EsEvent, EsEventWrapper

# # from typing import List


# # def generate_random_color():
# #     """
# #     Generates a random color in hexadecimal format.

# #     Returns:
# #         str: The hexadecimal color string.
# #     """
# #     return f"#{random.randint(0, 0xFFFFFF):06X}"


# # def generate_event_data():
# #     """
# #     Generates a dictionary with event data for a license plate recognition system.

# #     Returns:
# #         dict: The event data dictionary.
# #     """
# #     # Generate a random license plate number
# #     plate = "".join([chr(random.randint(65, 90)) for _ in range(2)]) + \
# #             "".join([str(random.randint(0, 9)) for _ in range(4)])

# #     # Generate a random car make and model
# #     car = random.choice(["Audi 100", "Ford Crown Victoria", "Toyota Camry", "Mercedes Benz S550", "Honda Accord", "Chevrolet Impala", "Nissan Altima", "BMW 3 Series", "Volkswagen Jetta", "Hyundai Elantra", "Subaru Outback", "Kia Optima", "Mazda 6", "Volvo S60", "Chrysler 300", "Buick Regal", "Lexus ES", "Acura TLX", "Infiniti Q50", "Genesis G80", "Cadillac CTS", "Lincoln MKZ", "Jaguar XF", "Porsche Panamera", "Tesla Model S", "Chevrolet Bolt", "Nissan Leaf", "BMW i3", "Volkswagen e-Golf", "Hyundai Ioniq", "Kia Soul EV", "Ford Mustang Mach-E", "Audi e-tron", "Jaguar I-PACE", "Tesla Model X", "Chevrolet Tahoe", "Ford Explorer",
# #                         "Toyota Highlander", "Jeep Grand Cherokee", "Subaru Ascent", "Kia Telluride", "Mazda CX-9", "Hyundai Palisade", "Volkswagen Atlas", "Buick Enclave", "Acura MDX", "Lexus RX", "Infiniti QX60", "Genesis GV80", "Cadillac Escalade", "Lincoln Navigator", "Jaguar F-PACE", "Porsche Cayenne", "Tesla Model Y", "Chevrolet Corvette", "Ford Mustang", "Toyota Supra", "Nissan GT-R", "BMW Z4", "Volkswagen Golf GTI", "Hyundai Veloster N", "Kia Stinger", "Mazda MX-5 Miata", "Volvo V60", "Acura NSX", "Lexus LC", "Infiniti Q60", "Genesis G70", "Cadillac CT5", "Lincoln Continental", "Jaguar XE", "Porsche 911", "Tesla Roadster"])

# #     # Передача изображиния в Монитор (от Vadim Bekker):
# #     # ...eventData":"Plate:U1\r\nPicture:data:image/png;base64,iVBORw0KGgoAAAAN...SuQmCC\r\n__background_color:\r\n","timestamp":1651480777548...

# #     # Generate a random car image
# #     picture = random.choice([
# #         "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAIAAAD8GO2jAAAACXBIWXMAAC4jAAAuIwF4pT92AAACBUlEQVRIx+2Vv2sTYRjHP3dvfjR3h0kcSiFKSdpIu9gOLopDQUUn/wFBiqA4uVhwMqI4Fa0gqYOCOuigg0PB4I9WFARBOlSFpoHiohaF2jQ5k8upl3NIPS7tEQ9qBjHP9Nz78n4/z/O8z/ucZNs27TS5reodQAfQAQAQaLH3/f2iWZhftyhSO7qSSTkU3hRg9f7d5fGLQKZq8nuUXFDDmYo5FJQPBgOaJAHJmVciGmsNkDbOouLtG1+zEw3/QKnqrE9Hlf2uTxseR5UA9M3mWwDW38FydsJRD0nNFavbhjs0OFSqHtGNxV2DfjNYuXV9ZfKKe/vTj7rjK7IkSVQsj+mbCMo9l7LayL4/AFrH4tPCA4Pb7zzwKNHz/v7NqwN6KjWfGfMAIP+dNxHKPZRV7e3UvaYS6bmpL5kzQP5n/VSlBuwU8mWty7/u3lI1AsCjqCIAiHR3J3Iv1gDPEoltPVveWdZYxXTOGDYvY4of9UY3CyEsywKmo4oNNqRn82sPTVbVJd06bZsSDA8NAwuFBWq1j2XLZwaNU8Dcm7nDZWOSEJB27mCkUADcfa9EfMXuaYarM5va9MTJ409nngghVEUt62Xg5uo3P4rHYhoQj8eLxSLw+uq1rbv3iFicjaOib6C3bgGYNXPpw2f/USfTvQ1n9OjoubPnvTNoh/37P5wO4D8A/AL3XLPW62IQkQAAAABJRU5ErkJggg==",  # Red car image
# #         "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAIAAAD8GO2jAAAACXBIWXMAAAsTAAALEwEAmpwYAAACFElEQVRIx+2Wy2sTURSHv5lJM3m1GAsiBinRRIwL60qoCy0EkUIR/QNa3BlXSijoxqDi1hTEQrHu1IUbEa0LlULtQhdx0aQ1Y0JEwVZUmiY0tmkek3GRIYm16tTa3dzVuefc+/vOfV9B0zS2sohbqm4CTIAJAMDyh1hmqZzMl9Y497VL3g6bLBnNbH3A/ff56zMLQGk00nDKoWul0Yjo67b0nBCcLuB1n3ebLG0YMJbORZNZfQaVWDOgCaISQ4lVn9wBBOhRxxEtyum9GwBEZxfGMnm9IllbQ5paFkormuzQq1AJ91c7OgPCPeWU73cAofU2vZ1aHFYWW8O17HyzqdUBglZe/lVF7PTcOrwzuMv1F0DgUYZNl0C7/DC4u8luWL67k5tXB/ZUC0PPkusA/teJeFq0utrEB1OJn6bo8Vzh4puvQO2jog6HAdV7wHbhhnHdauhYff3bouNIErDDaX953KPnfe5FjFpNTcfr6oD0IVkJHTWoXjnfp8kOSZKASrgfTQC+FVZobFOnRVSXP2sjl4CDh7qB9LvUKqiFOYOMei8gMR0vDp20XhkBwK+PIDXQC7Q+/zaH/Z+XQaqWG7Y+AgHSA71np4ITzyfezszanY7vSwUgWzb053BDYjrudrtzuRxwc/LVEc92t1VizTkA/F37NVSgWFqd//LJeNa+Ln/dGDwzGLl6ueEXzH+RCTAB/ABc/LnHTmZFyAAAAABJRU5ErkJggg==",  # Blue car image
# #         "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAIAAAD8GO2jAAAACXBIWXMAAAsTAAALEwEAmpwYAAACEUlEQVRIx+2WwU8TQRTGv9lZd9vSiNUEmjSGUCmhF+lNghwIjeXA/0A8FTVNNcbEkwSNV9AQYgg9c/AiCQkHGiB44gAJbVEqpbEGFdEAJbRQpnR3PaxdKCAsKdz2nd68yXy/mTdvXoYoioLLNO5S1Q2AATAAAAD+lLl8Nskyi0eC1FRvulrLUbEswNbK8Hr8NYDuEEOxlbzyi91DrLGea7/DW80EQG3bDL1y7XQAOd6L0qnQRqJP9b0BpsWn3oltj9jhteF+gedx6178HCdYT/RtpUKqLwilGcsrrEBFXioGFF+Q2W/Iw7K7rv2/jJITbH4d2lx+c3j655qs+RYLIQQ7Oyd0X4eds3sGrNXeMwDJcTfKNrHSfbPpgzY8KNPpwbry1QFkFOfizLMTACAX8yaE7TGOt8Yi70tSlFkd/b3wHEA8JQd69wF4XErvY5N+3ZYHBfX+w/0i5QDAbK1y3P34b9ezIw9lGdGkpKoDiCyTlq59nereABN5iVIKwBdkai52s3+glSnHV6yuSE/fSgA8jbcBfFlKAHs/vkk6GeoqAJForONJbjAoAHBpd9DqXwIAHFSUxXyO/ByxXJ5ofvGhEdLalfDN+8OTEwufPldYzNuZLAClsKFPszISjdlstnQ6DWAuPHDd0UwFG463ipoGJyQAYHu5te+/9O+6xuVUnfudnS9f9GhxYvyLDIABwF9yyLg+Z8UZGAAAAABJRU5ErkJggg==",  # Yellow car image
# #         "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAIAAAD8GO2jAAAACXBIWXMAAC4jAAAuIwF4pT92AAACFUlEQVRIx+2VT0gUURzHv2/eOLPuDNQuJQsSYq6xS4FeDaGgwkCIDp2zi2CniP5dVFK6VeqhDjlXJYpFKNyKamONQNggNMo/sDczdkV3xFXZ2Z2Z12Ha0ZWtxrY9SPs7/d7vx/t+3nu/33uPMMZQTuPKql4BVAAVAACA/00ukY0vajM7gj56pMZVX8WJJQE+rI4+W74DINqrkXzwRL840asdbOIa2nhRJgBu109KdP+uAe9U5eXKgOUvxagdZwTJGE3G8EUxAIDBfNFCeNxrmN0FILw8EF1VLJ8IBSkzy7LrEOT8mCDUrgsHcmQkeNf/SwbZ/ppGUsOvUoPb0xuLpu1TNwGBsVHk9ZVquQ7fg2PyqT8AbsSDKNl8YvDaoTF7uNWmV6L+0tUByOnDj2auFwGQf3Qn4kLYxcnjn58UHNGn9PPHyVsAVmbNyFUTgPeofvq+y7nuSKtu1f9CmOcoAOyrrumunfi5auXjZWYiMW1Y6gBSX/nR1pxD9adndUEGpRRAqF1nBADUzSXYbSpykv7deH+TgaC5uQnA3Nw8kMl9MxwyrFkApqamQ+cy5x9WAUBj/tyHTs5bdbDN7a7+6zKw7Nb1KmjTzq6u128jlFJJcq+tpQGcUVJOFN90egF4PB5VVQGMTQ4FvMcl6tkJAFAXCEA3AGhaJrGw4HzVdf5Gy7nUcbGvp6f4Dsphe//DqQD+A8AP5DiyrzpIY+IAAAAASUVORK5CYII=",  # Green car image
# #         "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAIAAAD8GO2jAAAACXBIWXMAAAsTAAALEwEAmpwYAAACGklEQVRIx+2WS2gTURiFvzsz5o2aKCIWLdFUDYJmq1AoKKgUXOrGou7UrqQ+VgYMbqS2IqgLs1QXEXUhVEQiWBCrETWmtImh0IJt0NomfVjTvGZcjB3bqk2qdpe7OvNf7vnm3jP/cIWmaSzlkJbUvQqoAqoAAJQF5vJ96Vzvl3lFebPL4nZK5oUWlgeM3YmNXHwO+HMhEHoxYD7oz93dIW3Yq/gcwgK4u47JK62LBmSCb0fbX+o6Ig8YdYEWkfsj9AdLnYAGj3aqCmJTvHkRgJH2rrHgO12b5iaU19QpcnbMMzwai62rC7bbXuGJn/wTQMz+m6ZvvklfeTV7ekgdN7RNKAIxpRV+damRVqy9tt+x210G0Oe9UUFsZYbZu2r9g0PG489DeOa5/O/uwORGuff0vd8AkMR/AZg6hiXHslgoPOeIJh8mP58LA3E1dUq9BWwrrmuzNFXuW18M6Pl3KGdkJMC6ZnlN5+EfO3h94r6K9r40oLsDPUqqvhCo0H1f8ZIdsyzLQGOxVaAB34bHMT5TyW5KlabPaiEBvu0+IJFMMM1gKVshQ18FRGPRA9m266ZmoM7IoOFDC0bLAmCz2P46hrxSMvRMowkaki17jifCT59093TbrfaJrxOANlrZDlxEY1Gn05nJZIAXVx+7drllp4V5fQBs3VJbVAFy2dzHwU+Vv7WnrlYXR5qOnvdfMOqiei+qAqoAvgMa5rWYYM9c0AAAAABJRU5ErkJggg==",  # Purple car image
# #         "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAIAAAD8GO2jAAAACXBIWXMAAAsTAAALEwEAmpwYAAACOElEQVRIx+2Vy2sTYRTFzzySa2bGtiG2ipXaWEqQQrULNYJ/QgQRu9GFihsXajfishVcaKtFIUJ1U1BRLFTRWh8Lg4hatWKUErWllZKWtDYPJtEkzUQz42IkDy1xas1CzF2d7144v7lz78zHaJqGUgZbUvcyoAwoAwAAfJFadNYf8o+alwkA0qmknrTVOSqqV/Mm85IAPs+Ne2fbAfRPJqttVQBCkeguu9A/mXSur6uKhyUeANr6npNYsWiA9+7lhz2dup6OpYIpGYCiKIAwHUsF3/gVRQEAMN9anTzLHBt8twjAUN/5p1d6dG3iufzSV1XLqCwAItIz7hFZMnNwNRVhMPl/09eDlzwXuvLLn+bVrLbwLDTMZ9RfXVZZ2NYTF+0t234D6HI1GRxdkah1OPZ038wec2t6aGvD0t0BcDVrrnceWQAAMH8FMPXEQ1Kl5861glc09uz+7ZNHAXyMqwMTUQArRfPuRsm47xlvlGNVAIebrTzLALDVrDjQ+/hHB91tBzOq9jaUHJiIEhERzSXSp4ZDBt1PvwpyrCoIAhG5R2Q9GZoLI7umZpMpIKcfBRQiatmwEcCHsdFIODIVUQwynJu36OLF8Mtz3uDOtZUFM3APjQMAchslWoQ/mwERgc19XgVr6tru8r33cRwnCWLsy+dEPLGjloyY3goooiRarVZZlgE8uNprb95EwvKfAQDWNdpVVQOQTikzgVnjD17fUK+L/Xv3dbQfX7iDUsS/f+GUAf8B4DsHs8mQNLIvVgAAAABJRU5ErkJggg==",  # Brown car image
# #         "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAIAAAD8GO2jAAAACXBIWXMAAAsTAAALEwEAmpwYAAACPklEQVRIx+2VTUwTURSFz3Smc5lphRYEjRpjIciCBSZGxETjyh0mLmpMdIGJC038W2h017AxURQ3NTEuTKxRZFEMkvizaDUlhkYSiFEwNMQFRdLSoXQQqcyUdlwMKa1iHdQujL2r895NznffuzfvMZqmoZhhKqp7CVAClAAAAK5ALj4hT49JvMgDUJOqvlnTUGXbVM7xnBH3nwKGeka6XM8ABJLeals1AEmW9ovOQNK7c2sLO2MTYAVwJXi+rJzWDAjeH/Ze8+k6qkwm5BgARVEgIqpM+sIxRVEAgEG6ZYlluM7RS2sAvLw18PT2a12bWXNuKq2llpg0AUTLVXtlt2CyoBEFGEzuazrgGerp8OemZzPRrCaToAFq5uuPLpWmjSfvHN6+1/ELwIXGDoOtKxC1DZtPPz6WXa6M6ZG6M3/uDsC6hfWc614FAOav+OOdPyxUkK/Ln3dF75+H7l18AiCS+dg/1weg0rzhgPWocd+H8g1OYwE4bWdZhgNQs77qcuDE8glcpzrTWno8+bZ/ro+IiGg2Ne2Rrhp0fyBd5zRWFEUi8spufTM6IyE7pryZj6hTw+orImpq2gEgFBpLxeOflLBBRnPzbl0MDr55FLu5r8KZ14PucTcA5Pz/giD+Xg+IyMSt9DNvTA+2tn4YHWFZVhQt8/Ofvyws7OEPGTENqr1Wi8VutycSCQC9d1/U73KUraPvAQDqax0ZTQOwuKhMRSLGC69zbNNFW9txV3v76icoRvz7H04J8B8AvgHlpsgSmX99ngAAAABJRU5ErkJggg==",  # Violet car image
# #         "",  # No image
# #     ])

# #     # comment = "This is a test comment."

# #     # Generate a random background color
# #     background_color = generate_random_color()

# #     # Create the event data dictionary
# #     event_data = {
# #         "Plate": plate,
# #         "Car": car,
# #         "Picture": picture,
# #         # "__Comment": comment,
# #         "__background_color": background_color,
# #     }
# #     return event_data


# # def generate_metadata_object() -> EsMetadataObject:
# #     """
# #     Generates a dictionary with metadata object data for a license plate recognition system.

# #     Returns:
# #         dict: The metadata object dictionary.
# #     """
# #     # Generate random metadata object values
# #     x = random.random()
# #     y = random.random()
# #     width = random.random()
# #     height = random.random()
# #     id = str(random.randint(1, 100))
# #     classId = random.randint(0, 255)
# #     className = random.choice(["person", "car", "truck", "bus", "motorcycle",
# #                               "bicycle", "UFO", "animal", "building", "sign", "tree", "other"])
# #     value = "".join([chr(random.randint(65, 90)) for _ in range(10)])
# #     attributes = "".join([chr(random.randint(97, 122)) for _ in range(5)])
# #     accuracy = random.random()
# #     displayTimeLive = random.randint(1000, 10000)
# #     displayTimeArchive = random.randint(1000, 10000)

# #     # Create the metadata object

# #     metadata_object = EsMetadataObject(
# #         x=x,
# #         y=y,
# #         width=width,
# #         height=height,
# #         id=id,
# #         classId=classId,
# #         className=className,
# #         value=value,
# #         attributes=attributes,
# #         accuracy=accuracy,
# #         displayTimeLive=displayTimeLive,
# #         displayTimeArchive=displayTimeArchive
# #     )

# #     return metadata_object


# # def dictToString(eventData: dict) -> str:
# #     # Function can take any dictionary and convert it to string representation by joining key-value pairs with a newline character
# #     str = ""
# #     for key, value in eventData.items():
# #         str += f"{key}:{value}\r\n"
# #     return str


# # # def generate_event_object(target_id) -> EsEventWrapper:
# # #     """
# # #     Generates a dictionary with event data for a license plate recognition system.

# # #     Returns:
# # #         dict: The event dictionary.
# # #     """
# # #     # Generate the event data and metadata object
# # #     event_data = generate_event_data()
# # #     # metadata_object = generate_metadata_object2()

# # #     # Generate randomly from 1 to 5 metadata objects and add them to a list
# # #     metadata_objects_list: List[EsMetadataObject] = [
# # #         generate_metadata_object() for _ in range(random.randint(1, 5))
# # #     ]

# # #     # Create the external event dictionary, it will be parsed to JSON and sent to the VMS server
# # #     externalEvent = EsEvent(
# # #         targetId=target_id,
# # #         eventData=dictToString(event_data),
# # #         targetEvents=['_evt_any'],
# # #         metadataObjects=metadata_objects_list,
# # #         time=oadate_now()  # Date/time in OADate format
# # #     )

# # #     eventWrapper = EsEventWrapper(
# # #         event=externalEvent,
# # #         text=event_data['Plate'],
# # #         unix_time_ms=unix_time_now_utc_ms()
# # #     )


# # def generate_event_object(target_id, frame=None, detections=None) -> EsEventWrapper:
# #     """
# #     Generates an event object including YOLO detection results for the EVO monitor.
# #     """
# #     # Generate the base event data
# #     event_data = generate_event_data()

# #     # If detections are provided, add them to event_data
# #     if detections:
# #         detection_str = ""
# #         for det in detections:
# #             # det.xyxy gives [x1, y1, x2, y2, confidence, class]
# #             x1, y1, x2, y2, conf, cls = det
# #             detection_str += f"{cls}:{conf:.2f}:{x1},{y1},{x2},{y2}\r\n"
# #         event_data["Detections"] = detection_str

# #     # Generate metadata objects
# #     metadata_objects_list: List[EsMetadataObject] = [
# #         generate_metadata_object() for _ in range(random.randint(1, 5))
# #     ]

# #     # Create the external event dictionary
# #     externalEvent = EsEvent(
# #         targetId=target_id,
# #         eventData=dictToString(event_data),
# #         targetEvents=['_evt_any'],
# #         metadataObjects=metadata_objects_list,
# #         time=oadate_now()
# #     )

# #     eventWrapper = EsEventWrapper(
# #         event=externalEvent,
# #         text=event_data['Plate'],
# #         unix_time_ms=unix_time_now_utc_ms()
# #     )

# #     return eventWrapper



# # ###################### Using yolo model #########################

# """
# helper_utils.py
# YOLO-based event generator utilities for the ExternalService pipeline.

# Replaces random-event generation with functions that convert YOLO detections
# and a video frame into EsEvent / EsEventWrapper objects used by ExternalService.
# """

# import base64
# import cv2
# from typing import List, Optional, Dict, Any

# from utils.es_dataclasses import EsMetadataObject, EsEvent, EsEventWrapper
# from utils.date_utils import oadate_now, unix_time_now_utc_ms

# # If you want a small debug logger, import logging
# import logging
# logger = logging.getLogger(__name__)


# def encode_frame_to_data_uri(frame, image_format: str = ".jpg") -> str:
#     """
#     Encode BGR frame (numpy array) to a data URI base64 string.
#     """
#     ret, buf = cv2.imencode(image_format, frame)
#     if not ret:
#         raise RuntimeError("Failed to encode frame to image")
#     b64 = base64.b64encode(buf).decode("utf-8")
#     mime = "image/jpeg" if image_format.lower().endswith("jpg") or image_format.lower().endswith("jpeg") else "image/png"
#     return f"data:{mime};base64,{b64}"


# def detections_to_metadata_objects(frame, detections, model_names: Optional[Dict[int, str]] = None) -> List[EsMetadataObject]:
#     """
#     Convert YOLO detections into a list of EsMetadataObject.

#     detections: iterable of [x1, y1, x2, y2, conf, class_id]
#     model_names: dict (class_id -> name) from model.names (optional)
#     Coordinates created here are normalized (0..1). If you need pixel coords,
#     adjust accordingly.
#     """
#     h, w = frame.shape[:2]
#     metadata = []

#     for det in detections:
#         # Ensure values are floats/ints
#         x1, y1, x2, y2, conf, cls = det
#         x1, y1, x2, y2 = float(x1), float(y1), float(x2), float(y2)
#         conf = float(conf)
#         cls = int(cls)

#         # normalize
#         nx = x1 / w
#         ny = y1 / h
#         nwidth = (x2 - x1) / w
#         nheight = (y2 - y1) / h

#         classname = model_names[cls] if model_names and cls in model_names else str(cls)

#         obj = EsMetadataObject(
#             x=nx,
#             y=ny,
#             width=max(0.0, nwidth),
#             height=max(0.0, nheight),
#             id=str(cls),
#             classId=cls,
#             className=classname,
#             value=f"{conf:.4f}",
#             attributes="",
#             accuracy=conf,
#             displayTimeLive=3000,
#             displayTimeArchive=3000,
#             kind="object"     #  tells EVO to draw a bounding box

#         )
#         metadata.append(obj)

#     return metadata


# def detections_to_string(detections, model_names: Optional[Dict[int, str]] = None) -> str:
#     """
#     Convert detections into a human-readable line string used inside eventData.
#     Format per line: "<className>:<confidence>:x1,y1,x2,y2"
#     """
#     lines = []
#     for det in detections:
#         x1, y1, x2, y2, conf, cls = det
#         cls = int(cls)
#         class_name = model_names[cls] if model_names and cls in model_names else str(cls)
#         lines.append(f"{class_name}:{conf:.3f}:{int(x1)},{int(y1)},{int(x2)},{int(y2)}")
#     return "\r\n".join(lines)


# def dict_to_eventdata_string(d: dict) -> str:
#     """
#     Convert simple dict to the "key:value\r\n" string form used previously.
#     """
#     parts = []
#     for k, v in d.items():
#         # if v is large (like picture), we keep as-is
#         parts.append(f"{k}:{v}")
#     return "\r\n".join(parts) + "\r\n"


# def generate_event_object_from_yolo(
#     target_id: int,
#     frame,
#     detections,
#     model_names: Optional[Dict[int, str]] = None,
#     include_snapshot: bool = True
# ) -> EsEventWrapper:
#     """
#     Build an EsEventWrapper from YOLO detections and the current frame.

#     - target_id: channel/target id to report
#     - frame: numpy BGR image (OpenCV)
#     - detections: list of [x1,y1,x2,y2,conf,class_id]
#     - model_names: optional mapping class_id -> class_name (model.names)
#     - include_snapshot: whether to include base64 snapshot in eventData (can be heavy)
#     """

#     # Prepare detection string and metadata
#     detection_text = detections_to_string(detections, model_names)
#     metadata_objects = detections_to_metadata_objects(frame, detections, model_names)

#     event_data_dict = {
#         "Detections": detection_text,
#         "FrameTime": str(unix_time_now_utc_ms())
#     }

#     if include_snapshot and frame is not None:
#         try:
#             # consider resizing snapshot if frames are big to reduce payload:
#             # small = cv2.resize(frame, (640, 360))
#             snapshot_uri = encode_frame_to_data_uri(frame, image_format=".jpg")
#             event_data_dict["Picture"] = snapshot_uri
#         except Exception as e:
#             logger.exception("Failed to encode snapshot for event: %s", e)

#     # Convert event_data to the string format App expects (key:value\r\n)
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


# # --- backward compatibility: export original name used elsewhere in the project ---
# # generate_event_object was originally used in app.py; we expose a function with that name
# # but prefer to use the explicit generate_event_object_from_yolo in new code.
# def generate_event_object(target_id, frame=None, detections=None):
#     """
#     Backward-compatible wrapper.
#     If detections provided, uses YOLO generator; else raises to avoid accidental random generation.
#     """
#     if detections is None:
#         raise RuntimeError("generate_event_object() random mode removed. Provide YOLO detections.")
#     return generate_event_object_from_yolo(target_id, frame, detections)


# # ################### yolo detection + face recognition without face validation  ###########################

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


# def encode_frame_to_data_uri(frame, image_format: str = ".jpg") -> str:
#     """
#     Encode BGR frame (numpy array) to a data URI base64 string.
#     """
#     ret, buf = cv2.imencode(image_format, frame)
#     if not ret:
#         raise RuntimeError("Failed to encode frame to image")
#     b64 = base64.b64encode(buf).decode("utf-8")
#     mime = "image/jpeg" if image_format.lower().endswith("jpg") or image_format.lower().endswith("jpeg") else "image/png"
#     return f"data:{mime};base64,{b64}"


# def detections_to_metadata_objects(
#     frame,
#     detections: Sequence,
#     model_names: Optional[Dict[int, str]] = None,
#     display_time_ms: int = 3000
# ) -> List[EsMetadataObject]:
#     """
#     Convert YOLO detections into a list of EsMetadataObject.

#     detections: iterable of [x1, y1, x2, y2, conf, class_id]
#     model_names: dict (class_id -> name) from model.names (optional)
#     display_time_ms: how long EVO should show the box (ms) - must be >0 for visualization
#     Coordinates created here are normalized (0..1).
#     """
#     h, w = frame.shape[:2]
#     metadata = []

#     for det in detections:
#         # Ensure values are floats/ints
#         x1, y1, x2, y2, conf, cls = det
#         x1, y1, x2, y2 = float(x1), float(y1), float(x2), float(y2)
#         conf = float(conf)
#         cls = int(cls)

#         # normalize (EVO expects top-left normalized coords)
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
#     """
#     Convert face recognizer results into EsMetadataObject list.
#     face result format expected (per FaceRecognizer.detect_and_identify):
#       {
#         "bbox": (x1,y1,x2,y2),
#         "name": name,
#         "person_id": person_id,
#         "yaw": yaw,
#         "landmarks": {...}
#       }
#     """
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

#         # attributes string to appear in metadata panel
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
#             # id=str(person_id),
#             id=f"{person_id}_{unix_time_now_utc_ms()}",   # 🔥 UNIQUE ID FIX
#             classId=999,  # custom class id for face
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
#     """
#     Convert detections into a human-readable line string used inside eventData.
#     Format per line: "<className>:<confidence>:x1,y1,x2,y2"
#     """
#     lines = []
#     for det in detections:
#         x1, y1, x2, y2, conf, cls = det
#         cls = int(cls)
#         class_name = model_names[cls] if model_names and cls in model_names else str(cls)
#         lines.append(f"{class_name}:{conf:.3f}:{int(x1)},{int(y1)},{int(x2)},{int(y2)}")

#     return "\r\n".join(lines)


# def dict_to_eventdata_string(d: dict) -> str:
#     """
#     Convert simple dict to the "key:value\r\n" string form used previously.
#     """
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
#     """
#     Build an EsEventWrapper from YOLO detections, optional face recognition results, and the current frame.
#     """
#     detection_text = detections_to_string(detections, model_names)
#     yolo_metadata = detections_to_metadata_objects(frame, detections, model_names) if detections else []
#     face_metadata = faces_to_metadata_objects(frame, face_results or []) if face_results else []

#     # Merge metadata (YOLO first, faces appended)
#     metadata_objects = yolo_metadata + face_metadata

#     event_data_dict: Dict[str, Any] = {
#         "Detections": detection_text,
#         "FrameTime": str(unix_time_now_utc_ms())
#     }

#     # ✅ NEW — add recognized faces to EVO event data
#     if face_results:
#         recognized_list = []
#         for f in face_results:
#             nm = f.get("name", "Unknown")
#             pid = f.get("person_id", "")
#             if pid:
#                 recognized_list.append(f"{nm} ({pid})")
#             else:
#                 recognized_list.append(nm)
#         event_data_dict["RecognizedFaces"] = ", ".join(recognized_list)

#     # include full frame snapshot (optional)
#     if include_snapshot and frame is not None:
#         try:
#             snapshot_uri = encode_frame_to_data_uri(frame, image_format=".jpg")
#             event_data_dict["Picture"] = snapshot_uri
#         except Exception as e:
#             logger.exception("Failed to encode snapshot for event: %s", e)

#     # include face crops snapshots
#     if include_face_crops and face_results:
#         h, w = frame.shape[:2]
#         for i, f in enumerate(face_results):
#             try:
#                 x1, y1, x2, y2 = f["bbox"]
#                 x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
#                 x1, y1 = max(0, x1), max(0, y1)
#                 x2, y2 = min(w - 1, x2), min(h - 1, y2)
#                 if x2 <= x1 or y2 <= y1:
#                     continue
#                 crop = frame[y1:y2, x1:x2]
#                 uri = encode_frame_to_data_uri(crop, image_format=".jpg")
#                 event_data_dict[f"Face_{i}"] = uri
#             except Exception:
#                 logger.exception("Failed to create face crop for face %s", i)
#                 continue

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



# # def generate_event_object_from_yolo(
# #     target_id: int,
# #     frame,
# #     detections,
# #     model_names: Optional[Dict[int, str]] = None,
# #     face_results: Optional[Sequence] = None,
# #     include_snapshot: bool = False,
# #     include_face_crops: bool = False
# # ) -> EsEventWrapper:
# #     """
# #     Build an EsEventWrapper from YOLO detections, optional face recognition results, and the current frame.
# #     """
# #     detection_text = detections_to_string(detections, model_names)
# #     yolo_metadata = detections_to_metadata_objects(frame, detections, model_names) if detections else []
# #     face_metadata = faces_to_metadata_objects(frame, face_results or []) if face_results else []

# #     # Merge metadata (YOLO first, faces appended)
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

# #     # include face crops snapshots
# #     if include_face_crops and face_results:
# #         h, w = frame.shape[:2]
# #         for i, f in enumerate(face_results):
# #             try:
# #                 x1, y1, x2, y2 = f["bbox"]
# #                 x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
# #                 x1, y1 = max(0, x1), max(0, y1)
# #                 x2, y2 = min(w - 1, x2), min(h - 1, y2)
# #                 if x2 <= x1 or y2 <= y1:
# #                     continue
# #                 crop = frame[y1:y2, x1:x2]
# #                 uri = encode_frame_to_data_uri(crop, image_format=".jpg")
# #                 event_data_dict[f"Face_{i}"] = uri
# #             except Exception:
# #                 logger.exception("Failed to create face crop for face %s", i)
# #                 continue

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


# # Backwards-compatible wrapper
# def generate_event_object(target_id, frame=None, detections=None):
#     if detections is None:
#         raise RuntimeError("generate_event_object() random mode removed. Provide YOLO detections.")
#     return generate_event_object_from_yolo(target_id, frame, detections)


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

def encode_frame_to_data_uri(frame, image_format: str = ".jpg") -> str:
    """
    Encode BGR frame (numpy array) to a data URI base64 string.
    Keep use minimal (only full-frame snapshot if requested).
    """
    ret, buf = cv2.imencode(image_format, frame)
    if not ret:
        raise RuntimeError("Failed to encode frame to image")
    b64 = base64.b64encode(buf).decode("utf-8")
    mime = "image/jpeg" if image_format.lower().endswith(("jpg","jpeg")) else "image/png"
    return f"data:{mime};base64,{b64}"

def detections_to_metadata_objects(
    frame,
    detections: Sequence,
    model_names: Optional[Dict[int, str]] = None,
    display_time_ms: int = 3000
) -> List[EsMetadataObject]:
    h, w = frame.shape[:2]
    metadata = []

    for det in detections:
        x1, y1, x2, y2, conf, cls = det
        x1, y1, x2, y2 = float(x1), float(y1), float(x2), float(y2)
        conf = float(conf)
        cls = int(cls)

        nx = x1 / w
        ny = y1 / h
        nwidth = (x2 - x1) / w
        nheight = (y2 - y1) / h

        classname = model_names[cls] if model_names and cls in model_names else str(cls)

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
        metadata.append(obj)

    return metadata

def faces_to_metadata_objects(
    frame,
    faces: Sequence,
    display_time_ms: int = 5000
) -> List[EsMetadataObject]:
    """
    Convert face recognizer results into EsMetadataObject list.
    Important: do NOT include face crop base64 URIs here (they are large).
    """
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

        obj = EsMetadataObject(
            x=nx,
            y=ny,
            width=nwidth,
            height=nheight,
            id=f"{person_id}_{unix_time_now_utc_ms()}",
            classId=999,
            className=name,
            value=name,
            attributes=attributes_str,
            accuracy=1.0,
            displayTimeLive=display_time_ms,
            displayTimeArchive=display_time_ms,
            kind="object"
        )
        metadata.append(obj)

    return metadata

def detections_to_string(detections, model_names: Optional[Dict[int, str]] = None) -> str:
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
    detection_text = detections_to_string(detections, model_names)
    yolo_metadata = detections_to_metadata_objects(frame, detections, model_names) if detections else []
    face_metadata = faces_to_metadata_objects(frame, face_results or []) if face_results else []

    metadata_objects = yolo_metadata + face_metadata

    event_data_dict: Dict[str, Any] = {
        "Detections": detection_text,
        "FrameTime": str(unix_time_now_utc_ms())
    }

    # include full frame snapshot (optional)
    if include_snapshot and frame is not None:
        try:
            snapshot_uri = encode_frame_to_data_uri(frame, image_format=".jpg")
            event_data_dict["Picture"] = snapshot_uri
        except Exception as e:
            logger.exception("Failed to encode snapshot for event: %s", e)

    # IMPORTANT: we removed attaching face crop base64 strings to event_data to avoid large payloads.
    # If you need face crops in EVO, prefer saving to disk or a separate thumbnail URL and include the URL only.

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

    return wrapper

# Backwards-compatible wrapper
def generate_event_object(target_id, frame=None, detections=None):
    if detections is None:
        raise RuntimeError("generate_event_object() random mode removed. Provide YOLO detections.")
    return generate_event_object_from_yolo(target_id, frame, detections)


#########################################################################################
