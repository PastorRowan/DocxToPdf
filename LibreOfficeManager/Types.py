
from enum import Enum, auto
from getPlatformInfo import getPlatformInfo
import Paths
from pathlib import Path

from urllib.request import urlretrieve
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from typing import Callable, get_type_hints, ClassVar, Self
import time
import subprocess
import shutil
import tempfile
import json
from uuid import uuid4

from dataclasses import dataclass, asdict, fields, field
from enum import Enum

import json

class OperatingSystems(Enum):
    WINDOWS = "windows"
    LINUX = "linux"
    DARWIN = "darwin"

OPERATING_SYSTEMS = tuple(OperatingSystems)
OPERATING_SYSTEM_STRS = tuple(operatingSystem.value for operatingSystem in OperatingSystems)

def isOperatingSystemSupported(operatingSystem: str) -> bool:
    return operatingSystem in OPERATING_SYSTEM_STRS

class WindowsVersions(Enum):
    V10 = "10"
    V11 = "11"

class LinuxVersions(Enum):
    # Minimum supported Linux kernel version
    KERNEL_4_18 = "4.18"

class DarwinVersions(Enum):
    V10_0 = "10.0"  # Cheetah
    V10_1 = "10.1"  # Puma
    V10_2 = "10.2"  # Jaguar
    V10_3 = "10.3"  # Panther
    V10_4 = "10.4"  # Tiger
    V10_5 = "10.5"  # Leopard
    V10_6 = "10.6"  # Snow Leopard
    V10_7 = "10.7"  # Lion
    V10_8 = "10.8"  # Mountain Lion
    V10_9 = "10.9"  # Mavericks
    V10_10 = "10.10"  # Yosemite
    V10_11 = "10.11"  # El Capitan
    V10_12 = "10.12"  # Sierra
    V10_13 = "10.13"  # High Sierra
    V10_14 = "10.14"  # Mojave
    V10_15 = "10.15"  # Catalina

    V11 = "11"  # Big Sur
    V12 = "12"  # Monterey
    V13 = "13"  # Ventura
    V14 = "14"  # Sonoma
    V15 = "15"  # Sequoia
    V26 = "26"  # Tahoe

type OperatingSystemVersion = WindowsVersions | LinuxVersions | DarwinVersions

class Architectures(Enum):
    X86_64 = "x86_64"
    AARCH64 = "aarch64"

class LibreOfficeVersions(Enum):
    V3_3 = "3.3.4.1"
    V3_4 = "3.4.6.2"
    V3_5 = "3.5.7.2"
    V3_6 = "3.6.7.2"

    V4_0 = "4.0.6.2"
    V4_1 = "4.1.6.2"
    V4_2 = "4.2.8.2"
    V4_3 = "4.3.7.2"
    V4_4 = "4.4.7.2"

    V5_0 = "5.0.6.3"
    V5_1 = "5.1.6.2"
    V5_2 = "5.2.7.2"
    V5_3 = "5.3.7.2"
    V5_4 = "5.4.7.2"

    V6_0 = "6.0.7.3"
    V6_1 = "6.1.6"
    V6_2 = "6.2.8"
    V6_3 = "6.3.6"
    V6_4 = "6.4.7"

    V7_0 = "7.0.6"
    V7_1 = "7.1.8"
    V7_2 = "7.2.7"
    V7_3 = "7.3.7"
    V7_4 = "7.4.7"
    V7_5 = "7.5.9"
    V7_6 = "7.6.7"

    V24_2 = "24.2.6"
    V24_8 = "24.8.7.2"

    V25_2 = "25.2.7.2"
    V25_8 = "25.8.7"

    V26_2 = "26.2.7"
    V26_8 = "26.8.3"

LIBRE_OFFICE_VERSIONS = {
    OperatingSystems.WINDOWS: {
        WindowsVersions.V10: {
            Architectures.X86_64: LibreOfficeVersions.V26_8,
            Architectures.AARCH64: LibreOfficeVersions.V26_8,
        },
        WindowsVersions.V11: {
            Architectures.X86_64: LibreOfficeVersions.V26_8,
            Architectures.AARCH64: LibreOfficeVersions.V26_8,
        },
    },

    OperatingSystems.LINUX: {
        LinuxVersions.KERNEL_4_18: {
            Architectures.X86_64: LibreOfficeVersions.V26_8,
            Architectures.AARCH64: LibreOfficeVersions.V26_8,
        },
    },

    OperatingSystems.DARWIN: {
        DarwinVersions.V11: {
            Architectures.X86_64: LibreOfficeVersions.V26_8,
            Architectures.AARCH64: LibreOfficeVersions.V26_8,
        },
        DarwinVersions.V12: {
            Architectures.X86_64: LibreOfficeVersions.V26_8,
            Architectures.AARCH64: LibreOfficeVersions.V26_8,
        },
        DarwinVersions.V13: {
            Architectures.X86_64: LibreOfficeVersions.V26_8,
            Architectures.AARCH64: LibreOfficeVersions.V26_8,
        },
        DarwinVersions.V14: {
            Architectures.X86_64: LibreOfficeVersions.V26_8,
            Architectures.AARCH64: LibreOfficeVersions.V26_8,
        },
        DarwinVersions.V15: {
            Architectures.X86_64: LibreOfficeVersions.V26_8,
            Architectures.AARCH64: LibreOfficeVersions.V26_8,
        },
        DarwinVersions.V26: {
            Architectures.X86_64: LibreOfficeVersions.V26_8,
            Architectures.AARCH64: LibreOfficeVersions.V26_8,
        },
    },
}
"""
C:\Projects\DocxToPdf\LibreOffice\program\python.exe C:\Projects\DocxToPdf\LibreOfficeManager\LibreOfficeServer.py C:\Projects\DocxToPdf\LibreOffice\program\soffice.exe
{ "command": "startServer" }
{ "command": "startConversion", "input": "C:\\Projects\\DocxToPdf\\testFiles\\testDocxFile.docx", "output": "C:\\Projects\\DocxToPdf\\testFiles\\testDocxFile.pdf" }
{ "command": "stopConversion" }
{ "command": "getConversionStatus" }
{ "command": "shutdownServer" }
{ "command": "exit" }
"""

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

    id: str = field(default_factory=lambda: str(uuid4()))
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
