
from getPlatformInfo import getPlatformInfo
from pathlib import Path

from urllib.request import Request, urlopen
from typing import Callable
import time
import subprocess
import shutil
import tempfile

from . import Types

def getCompatibleVersion() -> Types.LibreOfficeVersions | None:

    platformInfo = getPlatformInfo()

    try:
        operatingSystem = Types.OperatingSystems(
            platformInfo.operatingSystem
        )

        architecture = Types.Architectures(
            platformInfo.architecture
        )

        match operatingSystem:
            case Types.OperatingSystems.WINDOWS:
                operatingSystemVersion = Types.WindowsVersions(
                    platformInfo.operatingSystemVersion
                )
            # TO DO LATER do not implement
            case Types.OperatingSystems.LINUX | Types.OperatingSystems.DARWIN | _:
                print(f"Unsupported operating system: {operatingSystem}")
                return None
            # case OperatingSystems.DARWIN:
            # case _:

        return Types.LIBRE_OFFICE_VERSIONS[
            operatingSystem
        ][operatingSystemVersion][architecture]

    except (ValueError, KeyError) as e:
        print(f"Unsupported platform configuration: {e}")
        return None

def getDownloadUrl(
    operatingSystem: Types.OperatingSystems,
    libreOfficeVersion: Types.LibreOfficeVersions,
    architecture: Types.Architectures
) -> str | None:

    version = libreOfficeVersion.value

    platformDirectory: str = ""
    filename: str = ""

    match operatingSystem:
        case Types.OperatingSystems.WINDOWS:

            match architecture:
                case Types.Architectures.X86_64:
                    platformDirectory = "win/x86_64"
                    filename = (
                        f"LibreOffice_{version}_Win_x86-64.msi"
                    )
                case _:
                    print(f"Unsupported architecture for Windows: {architecture.value}")
                    return None

        # TO DO LATER do not implement
        case Types.OperatingSystems.LINUX | Types.OperatingSystems.DARWIN | _:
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

def isFileAlreadyDownloaded(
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

type DownloadFileProgressHook = Callable[[ float ], None]

def downloadFile(
    url: str,
    destination: Path,
    downloadFileProgressHook: DownloadFileProgressHook = lambda *args: None,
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
        if isFileAlreadyDownloaded(url, destination):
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

                            downloadedMB = downloadedSize / (1024 * 1024)
                            totalMB = totalSize / (1024 * 1024)
                            percentage = downloadedSize / totalSize * 100
                            print(
                                f"\rDownloading: {percentage:.1f} {downloadedMB:.2f}/{totalMB:.2f} MB)",
                                end="",
                                flush=True
                            )

                            downloadFileProgressHook(percentage)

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

type ExtractMsiProgressHook = Callable[[ float ], None]

def extractMsi(
    msiPath: Path,
    destination: Path,
    extractMsiProgressHook: ExtractMsiProgressHook = lambda *args: None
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
