# Description: Dataclasses for the External Service module.

from dataclasses import dataclass
from .dataclass_addons import DataClassJsonSerializable
from typing import List


@dataclass
class EsEventData(DataClassJsonSerializable):
    plate: str
    car: str
    picture: str
    background_color: str


@dataclass
class EsMetadataObject(DataClassJsonSerializable):
    x: float
    y: float
    width: float
    height: float
    id: str
    classId: int
    className: str
    value: str
    attributes: str
    accuracy: float
    displayTimeLive: int
    displayTimeArchive: int
    kind: str = "object"


@dataclass
class EsEvent(DataClassJsonSerializable):
    targetId: int
    eventData: str
    targetEvents: List[str]
    metadataObjects: List[EsMetadataObject]
    time: float


@dataclass
class EsEventWrapper(DataClassJsonSerializable):
    event: EsEvent
    text: str
    unix_time_ms: int


@dataclass
class EsEventDB(DataClassJsonSerializable):
    time: float
    time2: int
    server_uid: str
    service_id: int
    channel_id: int
    text: str
