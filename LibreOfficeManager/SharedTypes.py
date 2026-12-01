
from enum import Enum
from pathlib import Path

from typing import get_type_hints, ClassVar, Self
import json
from uuid import uuid4
import threading
from dataclasses import dataclass, asdict, fields, field
from enum import Enum
import json

class MessageType(Enum):
    REQUEST = "request"
    RESPONSE = "response"

class Command(Enum):
    START_SERVER = "startServer"
    START_CONVERSION = "startConversion"
    STOP_CONVERSION = "stopConversion"
    GET_CONVERSION_STATUS = "getConversionStatus"
    SHUTDOWN_SERVER = "shutdownServer"
    EXIT = "exit"

@dataclass(kw_only=True)
class Message:

    type Id = str

    id: Id = field(default_factory=lambda: str(uuid4()))
    type: ClassVar[MessageType]
    command: ClassVar[Command]

    def toJson(self) -> str:
        data = asdict(self)
        data["type"] = self.type.value
        data["command"] = self.command.value
        return json.dumps(
            data,
            default=str
        )

    @classmethod
    def fromJson(cls, jsonMessage: str) -> Self:

        data = json.loads(jsonMessage)

        data.pop("type", None)
        data.pop("command", None)

        typeHints = get_type_hints(cls)

        for messageField in fields(cls):

            if (
                messageField.name in data and
                typeHints.get(messageField.name) is Path
            ):
                data[messageField.name] = Path(data[messageField.name])

        return cls(**data)

@dataclass(kw_only=True)
class Request(Message):
    type: ClassVar[MessageType] = MessageType.REQUEST

@dataclass(kw_only=True)
class Response(Message):
    type: ClassVar[MessageType] = MessageType.RESPONSE
    success: bool = False
    error: str | None = None

@dataclass(kw_only=True)
class StartServerRequest(Request):
    command = Command.START_SERVER

@dataclass(kw_only=True)
class StartServerResponse(Response):
    command = Command.START_SERVER

@dataclass(kw_only=True)
class StartConversionRequest(Request):
    command = Command.START_CONVERSION
    inputDocxFilePath: Path
    outputFilePath: Path

@dataclass(kw_only=True)
class StartConversionResponse(Response):
    command = Command.START_CONVERSION
    inputDocxFilePath: Path
    outputFilePath: Path

@dataclass(kw_only=True)
class StopConverionRequest(Request):
    command = Command.STOP_CONVERSION

@dataclass(kw_only=True)
class StopConversionResponse(Response):
    command = Command.STOP_CONVERSION

@dataclass(kw_only=True)
class ConversionStatus:
    class State(Enum):
        IDLE = "idle"
        RUNNING = "running"
        COMPLETED = "completed"
        CANCELLED = "cancelled"
        FAILED = "failed"
    state: State = State.IDLE
    inputDocxFilePath: Path | None = None
    outputFilePath: Path | None = None
    error: str | None = None

@dataclass(kw_only=True)
class GetConversionStatusRequest(Request):
    command = Command.GET_CONVERSION_STATUS

@dataclass(kw_only=True)
class GetConversionStatusResponse(Response):
    command = Command.GET_CONVERSION_STATUS
    conversionStatus: ConversionStatus | None = None

@dataclass(kw_only=True)
class ShutdownServerRequest(Request):
    command = Command.SHUTDOWN_SERVER

@dataclass(kw_only=True)
class ShutdownServerResponse(Response):
    command = Command.SHUTDOWN_SERVER

@dataclass(kw_only=True)
class ExitRequest(Request):
    command = Command.EXIT

@dataclass(kw_only=True)
class ExitResponse(Response):
    command = Command.EXIT

@dataclass
class PendingRequest:
    response: str | None = None
    event: threading.Event = field(default_factory=threading.Event)

type PendingRequests = dict[
    Message.Id,
    PendingRequest
]
