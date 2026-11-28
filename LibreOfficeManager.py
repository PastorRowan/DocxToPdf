
from enum import Enum, auto
from getPlatformInfo import getPlatformInfo
import Paths
from pathlib import Path

from urllib.request import urlretrieve
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from typing import Callable
import time
import subprocess
import shutil
import tempfile
from dataclasses import dataclass, field
import threading
import copy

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
    libreOfficeVersion: LibreOfficeVersions,
    architecture: Architectures
) -> str | None:

    version = libreOfficeVersion.value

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
    downloadFileProgressHook: Callable[[int, int], None] = lambda *args: None,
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
            print(f"File already downloaded at '{destination}'")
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

                print(f"\nDownload attempt {attempt}/{maximumRetries}")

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
                            raise RuntimeError("Server returned an unexpected byte range")

                        fileMode = "ab"

                    elif statusCode == 200:

                        # Server ignored Range; restart the download.
                        downloadedSize = 0

                        contentLength = response.headers.get("Content-Length")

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

                            downloadFileProgressHook(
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

                print(f"\nDownload attempt {attempt} failed: {e}")

                if attempt < maximumRetries:

                    print("Retrying in 3 seconds...")

                    time.sleep(3)

        print(f"Download failed after {maximumRetries} attempts.")

        return False

def _extractMsi(
    msiPath: Path,
    destination: Path,
    extractMsiProgressHook: Callable[[ float ], None] = lambda *args: None
) -> bool:

    try:

        print(f"Extracting msi from '{msiPath}' to '{destination}'")

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with tempfile.TemporaryDirectory(
            prefix="libreoffice_",
            dir=destination.parent
        ) as temporaryDirectory:

            temporaryPath = Path(temporaryDirectory)

            # Extract MSI using Windows Installer.
            process = subprocess.Popen(
                [
                    "msiexec",
                    "/a",
                    str(msiPath),
                    "/qn",
                    "/norestart",
                    f"TARGETDIR={temporaryPath}"
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            lastReportedFileCount: int = -1
            libreOfficeMsiExtractedTotalFiles: int = 19463
            libreOfficeMsiExtractedTotalDirectories: int = 1623

            while process.poll() is None:

                # Count currently extracted files.
                extractedFileCount = sum(
                    1 for item in temporaryPath.rglob("*")
                    if item.is_file()
                )

                # Only report when the file count changes.
                if extractedFileCount != lastReportedFileCount:
                    extractMsiProgressHook(extractedFileCount)
                    percentage = min(
                        extractedFileCount / libreOfficeMsiExtractedTotalFiles * 100,
                        99.0
                    )
                    extractMsiProgressHook(percentage)
                    lastReportedFileCount = extractedFileCount

                time.sleep(1)

            # Wait for and check the process exit code.
            returnCode = process.wait()

            if returnCode != 0:
                raise subprocess.CalledProcessError(
                    returnCode,
                    process.args
                )

            # Extraction completed successfully.
            extractMsiProgressHook(100.0)

            # Locate the LibreOffice executable.
            executablePath = next(
                temporaryPath.rglob("soffice.exe"),
                None
            )

            if executablePath is None:
                raise FileNotFoundError("Could not find soffice.exe in extracted MSI")

            # LibreOffice root is two directories above soffice.exe.
            extractedDirectory = executablePath.parent.parent

            # Back up the existing installation.
            backupDirectory = destination.with_name(destination.name + ".old")

            if backupDirectory.exists():
                shutil.rmtree(backupDirectory)

            if destination.exists():
                destination.replace(backupDirectory)

            try:

                # Create the destination directory.
                destination.mkdir(
                    parents=True,
                    exist_ok=True
                )

                # Move the contents of the extracted LibreOffice directory.
                for item in extractedDirectory.iterdir():

                    shutil.move(
                        str(item),
                        str(destination / item.name)
                    )

            except Exception:

                # Remove incomplete installation.
                if destination.exists():
                    shutil.rmtree(destination)

                # Restore previous installation.
                if backupDirectory.exists():
                    backupDirectory.replace(destination)

                raise

            # Remove the previous installation after successful extraction.
            if backupDirectory.exists():
                shutil.rmtree(backupDirectory)

        print(f"LibreOffice extracted successfully: {destination}")

        print(f"Cleaning up backup directory at '{backupDirectory}'")

        # Remove previous installation after successful extraction.
        if backupDirectory.exists():
            shutil.rmtree(backupDirectory)

        return True

    except Exception as e:

        print(f"Failed to extract LibreOffice MSI: {e}")
        return False

def testLibreOfficeCLIPdfConversion(
    libreOfficePath: Path,
    inputDocxFilePath: Path,
    outputDir: Path
) -> bool:

    try:

        # Validate LibreOffice executable.
        if not libreOfficePath.is_file():
            raise FileNotFoundError(f"LibreOffice executable not found: {libreOfficePath}")

        # Validate input DOCX file.
        if not inputDocxFilePath.is_file():
            raise FileNotFoundError(f"Input DOCX file not found: {inputDocxFilePath}")

        # Create output directory.
        outputDir.mkdir(
            parents=True,
            exist_ok=True
        )

        # Determine the PDF filename generated by LibreOffice.
        print("Generating output file path.")
        generatedPdfPath = (
            outputDir /
            f"{inputDocxFilePath.stem}.pdf"
        )

        print("Deleting previous output pdf file if it exists.")
        generatedPdfPath.unlink(missing_ok=True)

        print(
            f"Testing libre office pdf conversion with:\n"
            f"libre office executable path '{libreOfficePath}'\n"
            f"input file '{inputDocxFilePath}'\n"
            f"output directory '{outputDir}'"
        )

        # Run LibreOffice in headless mode.
        result = subprocess.run(
            [
                str(libreOfficePath),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(outputDir),
                str(inputDocxFilePath)
            ],
            capture_output=True,
            text=True,
            timeout=120
        )

        # Check the process exit code.
        if result.returncode != 0:
            raise RuntimeError(f"LibreOffice conversion failed:\n{result.stderr}")

        # Verify the generated PDF.
        if not generatedPdfPath.is_file():
            raise FileNotFoundError(
                f"PDF was not generated: {generatedPdfPath}\n"
                f"{result.stdout}"
            )

        if generatedPdfPath.stat().st_size == 0:
            raise RuntimeError("Generated PDF is empty")

        if generatedPdfPath.stat().st_size == 0:
            raise RuntimeError("Generated PDF is empty")

        print(
            f"LibreOffice successfully output pdf file at '{generatedPdfPath}'.\n",
            f"Deleting output pdf file."
        )

        generatedPdfPath.unlink(missing_ok=True)

        return True

    except Exception as e:
        print(f"LibreOffice CLI PDF conversion test failed: {e}")
        return False

@dataclass
class ProgressReport:

    class Stage(Enum):

        CHECKING_IF_ALREADY_WORKING = auto()
        DOWNLOADING_LIBREOFFICE = auto()
        EXTRACTING_LIBREOFFICE = auto()
        VERIFYING_INSTALLATION = auto()
        COMPLETED = auto()
        FAILED = auto()

        def totalSteps(self) -> int:
            return 5

        def toStepNumber(self) -> int:
            return self.value

        def toIndex(self) -> int:
            return self.value - 1

        def toString(self) -> str:
            _STAGE_STRINGS: tuple[ str, ... ] = (
                "Checking if LibreOffice is already installed...",
                "Downloading LibreOffice...",
                "Extracting LibreOffice...",
                "Verifying LibreOffice installation...",
                "Successfully updated LibreOffice.",
                "Failed to update LibreOffice."
            )
            return _STAGE_STRINGS[self.toIndex()]

    currentStage: Stage
    progressInStage: float = 0.0

def updateLibreOffice(
    progressHook: Callable[[ ProgressReport ], None] = lambda *args: None,
) -> bool:

    try:

        progressHook(
            ProgressReport(
                currentStage=ProgressReport.Stage.CHECKING_IF_ALREADY_WORKING,
                progressInStage=0
            )
        )

        isAlreadyLibreOfficeAlreadyWorking = testLibreOfficeCLIPdfConversion(
            libreOfficePath=Paths.libreOfficeExecutable(),
            inputDocxFilePath=Paths.testDocxFile(),
            outputDir=Paths.testOutputDir()
        )

        if isAlreadyLibreOfficeAlreadyWorking:
            progressHook(
                ProgressReport(
                    currentStage=ProgressReport.Stage.CHECKING_IF_ALREADY_WORKING,
                    progressInStage=100
                )
            )
            print("Skipping update because Libre Office pdf conversion test was successful.")
            return True

        platformInfo = getPlatformInfo()

        # Get compatible LibreOffice version
        libreOfficeVersion = _getCompatibleVersion()

        if libreOfficeVersion is None:
            return False

        print(f"Compatible LibreOffice version: {libreOfficeVersion.value}")

        operatingSystem = OperatingSystems(platformInfo.operatingSystem)

        architecture = Architectures(platformInfo.architecture)

        # Construct download URL
        downloadUrl = _getDownloadUrl(
            operatingSystem=operatingSystem,
            libreOfficeVersion=libreOfficeVersion,
            architecture=architecture
        )

        if downloadUrl is None:
            return False

        # Construct download destination
        filename = Path(
            urlparse(downloadUrl).path
        ).name

        # Download MSI into backup directory
        downloadPath = Paths.libreOfficeInstallerBackupDirectory() / filename

        def downloadFileProgressHook(
            downloadedSize: int,
            totalSize: int
        ):
            downloadedMB = downloadedSize / (1024 * 1024)
            totalMB = totalSize / (1024 * 1024)
            percentage = downloadedSize / totalSize * 100
            print(
                f"\rDownloading: {percentage:.1f} {downloadedMB:.2f}/{totalMB:.2f} MB)",
                end="",
                flush=True
            )
            progressHook(
                ProgressReport(
                    currentStage=ProgressReport.Stage.DOWNLOADING_LIBREOFFICE,
                    progressInStage=percentage
                )
            )

        # Download LibreOffice
        if not _downloadFile(
            url=downloadUrl,
            destination=downloadPath,
            downloadFileProgressHook=downloadFileProgressHook
            # maximumRetries=_
        ):
            print(
                "Failed to download LibreOffice using:\n",
                f"url '{downloadUrl}'\n",
                f"destination '{downloadPath}'\n"
            )
            return False

        # Extract LibreOffice MSI into the LibreOffice directory.
        print(
            f"Extracting LibreOffice...\n",
            f"MSI file: '{downloadPath}'\n",
            f"LibreOffice directory '{Paths.libreOfficeDirectory()}'"
        )
        def extractMsiProgressHook(progress: float) -> None:
            progressHook(
                ProgressReport(
                    currentStage=ProgressReport.Stage.EXTRACTING_LIBREOFFICE,
                    progressInStage=progress
                )
            )
        if not _extractMsi(
            msiPath=downloadPath,
            destination=Paths.libreOfficeDirectory(),
            extractMsiProgressHook=extractMsiProgressHook
        ):
            print("Failed to extract LibreOffice.")
            return False
        print("Successfully extracted LibreOffice.")

        print("Verifying installation...")
        isInstallationSuccessful = testLibreOfficeCLIPdfConversion(
            libreOfficePath=Paths.libreOfficeExecutable(),
            inputDocxFilePath=Paths.testDocxFile(),
            outputDir=Paths.testOutputDir()
        )
        if not isInstallationSuccessful:
            print("Installation was unsuccessful.")
            return False
        print("Installation was successful.")

        return True

    except Exception as e:
        print(f"Failed to update LibreOffice: {e}")
        return False
