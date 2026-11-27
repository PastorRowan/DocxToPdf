
from enum import Enum
from getPlatformInfo import getPlatformInfo
import Paths
from pathlib import Path

from urllib.request import urlretrieve
from urllib.parse import urlparse
from typing import Callable

from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import time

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

def _getCompatibleVersion() -> LibreOfficeVersions | None:

    platformInfo = getPlatformInfo()

    try:
        operatingSystem = OperatingSystems(
            platformInfo.operatingSystem
        )

        architecture = Architectures(
            platformInfo.architecture
        )

        match operatingSystem:
            case OperatingSystems.WINDOWS:
                operatingSystemVersion = WindowsVersions(
                    platformInfo.operatingSystemVersion
                )
            # TO DO LATER do not implement
            case OperatingSystems.LINUX | OperatingSystems.DARWIN | _:
                print(f"Unsupported operating system: {operatingSystem}")
                return None
            # case OperatingSystems.DARWIN:
            # case _:

        return LIBRE_OFFICE_VERSIONS[
            operatingSystem
        ][operatingSystemVersion][architecture]

    except (ValueError, KeyError) as e:
        print(f"Unsupported platform configuration: {e}")
        return None

def _getDownloadUrl(
    operatingSystem: OperatingSystems,
    version: OperatingSystemVersion,
    architecture: Architectures
):

    version = version.value

    platformDirectory: str = ""
    filename: str = ""

    match operatingSystem:
        case OperatingSystems.WINDOWS:

            match architecture:
                case Architectures.X86_64:
                    platformDirectory = "win/x86_64"
                    filename = (
                        f"LibreOffice_{version}_Win_x86-64.msi"
                    )
                case _:
                    print(f"Unsupported architecture for Windows: {architecture.value}")
                    return None

        # TO DO LATER do not implement
        case OperatingSystems.LINUX | OperatingSystems.DARWIN | _:
            print(f"Unsupported operating system: {operatingSystem}")
            return None
        # case OperatingSystems.DARWIN:
        #case _:
            #return None

    return (
        "https://download.documentfoundation.org/"
        f"libreoffice/stable/{version}/"
        f"{platformDirectory}/{filename}"
    )

def _isFileAlreadyDownloaded(
    url: str,
    destination: Path
) -> bool:

    if not destination.exists():
        return False

    try:

        request = Request(
            url,
            method="HEAD"
        )

        with urlopen(request, timeout=30) as response:

            contentLength = response.headers.get(
                "Content-Length"
            )

            if contentLength is None:
                return False

            expectedSize = int(contentLength)
            actualSize = destination.stat().st_size

            return actualSize == expectedSize

    except Exception as e:

        print(f"Could not verify existing download: {e}")
        return False

def _downloadFile(
    url: str,
    destination: Path,
    progressCallback: Callable[[int, int], None] | None = None,
    maximumRetries: int = 15
) -> bool:
        
        temporaryPath = destination.with_name(
            destination.name + ".part"
        )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # Check whether the file has already been downloaded.
        if _isFileAlreadyDownloaded(url, destination):
            print(f"File already downloaded: {destination}")
            return True

        for attempt in range(1, maximumRetries + 1):

            try:

                # Determine how many bytes have already been downloaded.
                downloadedSize = (
                    temporaryPath.stat().st_size
                    if temporaryPath.exists()
                    else 0
                )

                headers = {}

                request = Request(
                    url,
                    headers=headers
                )

                print(
                    f"\nDownload attempt {attempt}/{maximumRetries}"
                )

                with urlopen(request, timeout=30) as response:
                    statusCode = response.status

                    # Determine whether this is a resumed download.
                    if statusCode == 206:

                        contentRange = response.headers.get(
                            "Content-Range"
                        )

                        if not contentRange:
                            raise RuntimeError(
                                "Missing Content-Range header"
                            )

                        rangeStart = int(
                            contentRange.split(" ")[1]
                            .split("-")[0]
                        )

                        totalSize = int(
                            contentRange.split("/")[-1]
                        )

                        if rangeStart != downloadedSize:
                            raise RuntimeError(
                                "Server returned an unexpected byte range"
                            )

                        fileMode = "ab"

                    elif statusCode == 200:

                        # Server ignored Range; restart the download.
                        downloadedSize = 0

                        contentLength = response.headers.get(
                            "Content-Length"
                        )

                        totalSize = (
                            int(contentLength)
                            if contentLength is not None
                            else -1
                        )

                        fileMode = "wb"

                    else:
                        raise RuntimeError(
                            f"Unexpected HTTP status: {statusCode}"
                        )

                    with open(temporaryPath, fileMode) as file:

                        while True:

                            chunk = response.read(1024 * 1024)

                            if not chunk:
                                break

                            file.write(chunk)

                            downloadedSize += len(chunk)

                            if progressCallback is not None:
                                progressCallback(
                                    downloadedSize,
                                    totalSize
                                )

                # Verify the completed download when the size is known.
                actualSize = temporaryPath.stat().st_size

                if totalSize > 0 and actualSize != totalSize:
                    raise RuntimeError(
                        f"Incomplete download: "
                        f"received {actualSize} of {totalSize} bytes"
                    )

                # Move the completed download into its final location.
                temporaryPath.replace(destination)

                print(f"\nDownloaded successfully: {destination}")

                return True

            except Exception as e:

                print(
                    f"\nDownload attempt {attempt} failed: {e}"
                )

                if attempt < maximumRetries:

                    print(
                        "Retrying in 3 seconds..."
                    )

                    time.sleep(3)

        print(
            f"Download failed after {maximumRetries} attempts."
        )

def updateLibreOffice() -> bool:

    try:

        platformInfo = getPlatformInfo()

        # Get compatible LibreOffice version
        libreOfficeVersion = _getCompatibleVersion()

        if libreOfficeVersion is None:
            return False

        print(
            f"Compatible LibreOffice version: "
            f"{libreOfficeVersion.value}"
        )

        operatingSystem = OperatingSystems(
            platformInfo.operatingSystem
        )

        architecture = Architectures(
            platformInfo.architecture
        )

        # Construct download URL
        downloadUrl = _getDownloadUrl(
            operatingSystem,
            libreOfficeVersion,
            architecture
        )

        if downloadUrl is None:
            return False

        # Construct download destination
        filename = Path(
            urlparse(downloadUrl).path
        ).name

        downloadPath = (
            Paths.libreOfficeDirectory() / filename
        )

        def downloadProgress(downloadedSize: int, totalSize: int):
            downloadedMB = downloadedSize / (1024 * 1024)
            if totalSize > 0:

                totalMB = totalSize / (1024 * 1024)
                percentage = downloadedSize / totalSize * 100
                print(
                    f"\rDownloading: {percentage:.1f}% "
                    f"({downloadedMB:.2f}/{totalMB:.2f} MB)",
                    end="",
                    flush=True
                )
            else:
                print(
                    f"\rDownloaded: {downloadedMB:.2f} MB",
                    end="",
                    flush=True
                )


        # Download LibreOffice
        if not _downloadFile(
            downloadUrl,
            downloadPath,
            downloadProgress
        ):
            return False

        return True

    except Exception as e:

        print(f"Failed to update LibreOffice: {e}")
        return False
