
import Paths

from typing import Callable

from dataclasses import dataclass

import subprocess
from pathlib import Path
import queue
import threading
import json

from . import utils

from enum import Enum, auto

from getPlatformInfo import getPlatformInfo
from . import Types

from urllib.parse import urlparse

class LibreOfficeManager():

    libreOfficePythonServerProcess: subprocess.Popen | None
    _responseQueue: queue.Queue[str | None]
    _commandLock: threading.RLock
    _stdoutThread: threading.Thread | None

    def __init__(self) -> None:
        self.libreOfficePythonServerProcess = None
        self._responseQueue = queue.Queue()
        self._commandIdLock = threading.Lock()
        self._commandLock = threading.RLock()
        self._stdoutThread = None

    def isPythonServerProcessRunning(self) -> bool:
        process = self.libreOfficePythonServerProcess
        return process is not None and process.poll() is None

    def _startPythonServerProcess(self) -> bool:

        if self.isPythonServerProcessRunning():
            return True

        try:

            pythonExecutable = Paths.libreOfficePythonExecutable()
            pythonServerScript = Path(__file__).with_name("LibreOfficeServer.py")
            sofficeExecutable = Paths.libreOfficeExecutable()
            self.libreOfficePythonServerProcess = subprocess.Popen(
                args=(
                    str(pythonExecutable),
                    str(pythonServerScript),
                    str(sofficeExecutable)
                ),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1
            )

            self._stdoutThread = threading.Thread(
                target=self._readResponses,
                daemon=True
            )
            self._stdoutThread.start()

            return True

        except Exception as e:
            print(f"Failed to start LibreOffice Python server: {e}")
            self.libreOfficePythonServerProcess = None
            return False

    def _readResponses(self) -> None:

        process = self.libreOfficePythonServerProcess

        if process is None or process.stdout is None:
            return

        try:

            for line in process.stdout:

                line = line.strip()

                if line:
                    self._responseQueue.put(line)

        except Exception as e:
            print(f"LibreOffice server communication error: {e}")
        finally:
            self._responseQueue.put(None)

    def _sendCommand(
        self,
        request: Types.Request,
        timeout: float = 30
    ) -> str:

        with self._commandLock:

            process = self.libreOfficePythonServerProcess

            if not self.isPythonServerProcessRunning():
                raise RuntimeError("LibreOffice Python server process is not running.")

            if process is None or process.stdin is None:
                raise RuntimeError("LibreOffice server stdin is unavailable.")

            # Discard stale responses, if any.
            while not self._responseQueue.empty():
                try:
                    self._responseQueue.get_nowait()
                except queue.Empty:
                    break

            process.stdin.write(request.toJson() + "\n")
            process.stdin.flush()

            responseJsonLine = self._responseQueue.get(timeout=timeout)

            if responseJsonLine is None:
                raise RuntimeError("LibreOffice Python server terminated.")

            return responseJsonLine
            """
C:\Projects\DocxToPdf\LibreOffice\program\python.exe C:\Projects\DocxToPdf\LibreOfficeManager\LibreOfficeServer.py C:\Projects\DocxToPdf\LibreOffice\program\soffice.exe
{ "command": "startServer" }
{ "command": "startConversion", "input": "C:\\Projects\\DocxToPdf\\testFiles\\testDocxFile.docx", "output": "C:\\Projects\\DocxToPdf\\testFiles\\testDocxFile.pdf" }
{ "command": "stopConversion" }
{ "command": "getConversionStatus" }
{ "command": "shutdownServer" }
{ "command": "exit" }
            """
    def startServer(
        self,
        startServerRequest=Types.StartServerRequest
    ) -> Types.StartServerResponse:

        print("Starting UNO server")

        with self._commandLock:

            try:

                print("Starting python server process")
                if not self._startPythonServerProcess():
                    print("Failed to start python server process")
                    return Types.StartServerResponse(
                        id=startServerRequest.id,
                        success=False,
                        error=""
                    )
                print("Successfully started python server process")

                print("Starting UNO server in python server process")
                responseJsonLine =  self._sendCommand(
                    request=Types.StartServerRequest(),
                    timeout=60
                )
                return Types.StartServerResponse.fromJson(responseJsonLine)

            except Exception as e:
                print(f"Failed to start UNO server: {e}")
                return Types.StartServerResponse(
                    id=startServerRequest.id,
                    success=False,
                    error=""
                )

    def startConversion(
        self,
        startConversionRequest: Types.StartConversionRequest
    ) -> Types.StartConversionResponse:

        try:

            responseJsonLine = self._sendCommand(
                request=Types.StartConversionRequest(
                    id=startConversionRequest.id,
                    inputDocxFilePath=startConversionRequest.inputDocxFilePath,
                    outputFilePath=startConversionRequest.outputFilePath
                )
            )
            return Types.StartConversionResponse.fromJson(responseJsonLine)

        except Exception as e:
            print(f"Failed to start conversion via UNO server: {e}")

            try:

                print("Attempting CLI conversion instead.")
                if not self.cliPdfConversion(
                    inputDocxFilePath=startConversionRequest.inputDocxFilePath,
                    outputPdfFilePath=startConversionRequest.outputFilePath,
                ):
                    raise RuntimeError("LibreOffice CLI conversion failed.")

                return Types.StartConversionResponse(
                    id=startConversionRequest.id,
                    inputDocxFilePath=startConversionRequest.inputDocxFilePath,
                    outputFilePath=startConversionRequest.outputFilePath,
                    success=True
                )

            except Exception as e:

                return Types.StartConversionResponse(
                    id=startConversionRequest.id,
                    inputDocxFilePath=startConversionRequest.inputDocxFilePath,
                    outputFilePath=startConversionRequest.outputFilePath,
                    success=False,
                    error=""
                )

    def stopConversion(
        self,
        stopConversionRequest: Types.StopConverionRequest
    ) -> Types.StopConversionResponse:

        try:
            responseJsonLine = self._sendCommand(
                request=Types.StopConverionRequest()
            )
            return Types.StopConversionResponse.fromJson(responseJsonLine)

        except Exception as e:
            print(f"Failed to stop conversion: {e}")
            return Types.StopConversionResponse(
                id=stopConversionRequest.id,
                success=False,
                error=""
            )

    def getConversionStatus(
        self,
        getConversionStatusRequest: Types.GetConversionStatusRequest
    ) -> Types.GetConversionStatusResponse:

        try:
            responseJsonLine = self._sendCommand(
                request=getConversionStatusRequest
            )
            return Types.GetConversionStatusResponse.fromJson(responseJsonLine)
        except Exception as e:
            print(f"Failed to get conversion status: {e}")
            return Types.GetConversionStatusResponse(
                id=getConversionStatusRequest.id,
                success=False,
                error=""
            )

    def shutdownServer(
        self,
        shutdownServerRequest: Types.ShutdownServerRequest = Types.ShutdownServerRequest()
    ) -> Types.ShutdownServerResponse:
        with self._commandLock:
            try:
                responseJsonLine = self._sendCommand(
                    request=shutdownServerRequest,
                    timeout=15
                )
                return Types.ShutdownServerResponse.fromJson(responseJsonLine)
            except Exception as e:
                return Types.ShutdownServerResponse(
                    id=shutdownServerRequest.id,
                    success=False,
                    error=""
                )

    def shutdownPythonServerProcess(self) -> bool:

        with self._commandLock:

            process = self.libreOfficePythonServerProcess

            if process is None:
                return True

            try:

                if process.poll() is None:

                    try:
                        self._sendCommand(
                            request=Types.ExitRequest(),
                            timeout=15
                        )

                    except Exception:
                        pass

                    if process.poll() is None:
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()

                self.libreOfficePythonServerProcess = None
                return True

            except Exception as e:
                print(f"Failed to shut down Python server process: {e}")
                return False

    def testUnoServer(
        self,
        startConversionRequest: Types.StartConversionRequest
    ) -> Types.StartConversionResponse:
        return self.startConversion(
            startConversionRequest=startConversionRequest
        )

    def cliPdfConversion(
        self,
        inputDocxFilePath: Path,
        outputPdfFilePath: Path
    ) -> bool:

        try:

            libreOfficePath: Path = Paths.libreOfficeExecutable()

            # Validate LibreOffice executable.
            if not libreOfficePath.is_file():
                raise FileNotFoundError(f"LibreOffice executable not found: {libreOfficePath}")

            # Validate input DOCX file.
            if not inputDocxFilePath.is_file():
                raise FileNotFoundError(f"Input DOCX file not found: {inputDocxFilePath}")

            # Create output directory.
            outputPdfFilePath.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            # Determine the PDF filename generated by LibreOffice.
            print("Generating output file path.")
            generatedPdfPath = (
                outputPdfFilePath.parent /
                f"{inputDocxFilePath.stem}.pdf"
            )
            print("Successfully generating output file.")

            print("Deleting old pdf file.")
            generatedPdfPath.unlink(missing_ok=True)

            print(
                f"Testing libre office pdf conversion with:\n"
                f"libre office executable path '{libreOfficePath}'\n"
                f"input file '{inputDocxFilePath}'\n"
                f"output file: '{outputPdfFilePath}'"
            )

            # Run LibreOffice in headless mode.
            result = subprocess.run(
                [
                    str(libreOfficePath),
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(outputPdfFilePath.parent),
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

            # Rename generated PDF to requested output filename.
            if generatedPdfPath != outputPdfFilePath:
                generatedPdfPath.replace(outputPdfFilePath)

            print(
                f"LibreOffice successfully output pdf file at '{generatedPdfPath}'.\n",
                f"Deleting output pdf file."
            )

            # Verify final output.
            if not outputPdfFilePath.is_file():
                raise FileNotFoundError(f"Output PDF not found: {outputPdfFilePath}")

            if outputPdfFilePath.stat().st_size == 0:
                raise RuntimeError("Generated PDF is empty.")

            return True

        except Exception as e:
            print(f"LibreOffice CLI PDF conversion failed: {e}")
            return False

    @dataclass
    class UpdateProgressReport:

        class Stage(Enum):

            CHECKING_IF_ALREADY_INSTALLED = auto()
            DOWNLOADING_LIBREOFFICE = auto()
            EXTRACTING_LIBREOFFICE = auto()
            VERIFYING_INSTALLATION = auto()
            TESTING_UNO_SERVER = auto()
            COMPLETED = auto()
            FAILED = auto()

            @staticmethod
            def totalSteps() -> int:
                return 6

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
                    "Testing LibreOffice CLI..."
                    "Testing LibreOffice Uno server...",
                    "Successfully updated LibreOffice.",
                    "Failed to update LibreOffice."
                )
                return _STAGE_STRINGS[self.toIndex()]

        currentStage: Stage
        progressInStage: float = 0.0

    type UpdateLibreOfficeProgressHook = Callable[ [ UpdateProgressReport ], None ]

    @dataclass
    class UpdateResult:
        isPackageUpdateSuccessful: bool
        isServerStarted: bool
        isServerWorking: bool
        isCLIWorking: bool

    def update(
        self,
        updateProgressHook: UpdateLibreOfficeProgressHook,
    ) -> UpdateResult:

        with self._commandLock:

            updateResult: LibreOfficeManager.UpdateResult = LibreOfficeManager.UpdateResult(
                isPackageUpdateSuccessful = False,
                isServerStarted = False,
                isServerWorking = False,
                isCLIWorking = False
            )

            try:

                # Stop the UNO server.
                if self.isPythonServerProcessRunning():
                    shutdownServerResponse = self.shutdownServer(
                        shutdownServerRequest=Types.ShutdownServerRequest(

                        )
                    )
                    if not shutdownServerResponse.success:
                        raise RuntimeError("Failed to shut down UNO server.")

                # Stop the Python worker process.
                if not self.shutdownPythonServerProcess():
                    raise RuntimeError("Failed to shut down Python server process.")

                updateProgressHook(
                    LibreOfficeManager.UpdateProgressReport(
                        currentStage= LibreOfficeManager.UpdateProgressReport.Stage.CHECKING_IF_ALREADY_INSTALLED,
                        progressInStage=0
                    )
                )

                Paths.testOutputFile().unlink(missing_ok=True)

                updateResult.isCLIWorking = self.cliPdfConversion(
                    inputDocxFilePath=Paths.testDocxFile(),
                    outputPdfFilePath=Paths.testOutputFile()
                )

                Paths.testOutputFile().unlink(missing_ok=True)

                if updateResult.isCLIWorking:
                    print("Skipping LibreOffice package update because the CLI conversion test was successful.")
                    updateResult.isPackageUpdateSuccessful = True
                    updateProgressHook(
                        LibreOfficeManager.UpdateProgressReport(
                            currentStage=LibreOfficeManager.UpdateProgressReport.Stage.CHECKING_IF_ALREADY_INSTALLED,
                            progressInStage=100
                        )
                    )

                else:

                    platformInfo = getPlatformInfo()

                    # Get compatible LibreOffice version
                    libreOfficeVersion = utils.getCompatibleVersion()

                    if libreOfficeVersion is None:
                        raise RuntimeError("Failed to determine compatible LibreOffice version.")

                    print(f"Compatible LibreOffice version: '{libreOfficeVersion.value}'")

                    operatingSystem = Types.OperatingSystems(platformInfo.operatingSystem)

                    print(f"Identified operating system: '{operatingSystem.value}'")

                    architecture = Types.Architectures(platformInfo.architecture)

                    print(f"Identified CPU architecture: '{architecture.value}'")

                    # Construct download URL
                    downloadUrl = utils.getDownloadUrl(
                        operatingSystem=operatingSystem,
                        libreOfficeVersion=libreOfficeVersion,
                        architecture=architecture
                    )

                    if downloadUrl is None:
                        raise RuntimeError("Failed to construct LibreOffice download URL.")

                    # Construct download destination
                    filename = Path(urlparse(downloadUrl).path).name

                    # Download MSI into backup directory
                    downloadPath = Paths.libreOfficeInstallerBackupDirectory() / filename

                    def downloadFileProgressHook(progress: float) -> None:
                        updateProgressHook(
                            LibreOfficeManager.UpdateProgressReport(
                                currentStage=LibreOfficeManager.UpdateProgressReport.Stage.DOWNLOADING_LIBREOFFICE,
                                progressInStage=progress
                            )
                        )

                    # Download LibreOffice
                    if not utils.downloadFile(
                        url=downloadUrl,
                        destination=downloadPath,
                        downloadFileProgressHook=downloadFileProgressHook
                        # maximumRetries=_
                    ):
                        raise RuntimeError(
                            "Failed to download LibreOffice using:\n",
                            f"url '{downloadUrl}'\n",
                            f"destination '{downloadPath}'\n"
                        )

                    # Extract LibreOffice MSI into the LibreOffice directory.
                    print(
                        f"Extracting LibreOffice...\n",
                        f"MSI file: '{downloadPath}'\n",
                        f"LibreOffice directory '{Paths.libreOfficeDirectory()}'"
                    )
                    def extractMsiProgressHook(progress: float) -> None:
                        updateProgressHook(
                            LibreOfficeManager.UpdateProgressReport(
                                currentStage=LibreOfficeManager.UpdateProgressReport.Stage.EXTRACTING_LIBREOFFICE,
                                progressInStage=progress
                            )
                        )
                    if not utils.extractMsi(
                        msiPath=downloadPath,
                        destination=Paths.libreOfficeDirectory(),
                        extractMsiProgressHook=extractMsiProgressHook
                    ):
                        raise RuntimeError("Failed to extract LibreOffice.")

                    print("Successfully extracted LibreOffice.")

                    # Verify LibreOffice installation.
                    print("Verifying installation...")
                    updateProgressHook(
                        LibreOfficeManager.UpdateProgressReport(
                            currentStage=LibreOfficeManager.UpdateProgressReport.Stage.VERIFYING_INSTALLATION,
                            progressInStage=0
                        )
                    )
                    Paths.testOutputFile().unlink(missing_ok=True)
                    updateResult.isCLIWorking = self.cliPdfConversion(
                        inputDocxFilePath=Paths.testDocxFile(),
                        outputPdfFilePath=Paths.testOutputFile()
                    )
                    Paths.testOutputFile().unlink(missing_ok=True)
                    updateProgressHook(
                        self.UpdateProgressReport(
                            currentStage=self.UpdateProgressReport.Stage.VERIFYING_INSTALLATION,
                            progressInStage=100
                        )
                    )

                    if not updateResult.isCLIWorking:
                        raise RuntimeError(
                            "LibreOffice CLI conversion test failed after installation."
                        )

                    print("LibreOffice CLI installation verified.")

                    updateResult.isPackageUpdateSuccessful = True

            except Exception as e:
                print(f"Failed to update LibreOffice: {e}")

            finally:

                # Test UNO server.
                updateProgressHook(
                    self.UpdateProgressReport(
                        currentStage=self.UpdateProgressReport.Stage.TESTING_UNO_SERVER,
                        progressInStage=0
                    )
                )

                # Start the UNO server.
                startServerResponse = self.startServer()

                updateResult.isServerStarted = startServerResponse.success

                if not updateResult.isServerStarted:
                    print("Failed to start UNO server after update.")
                else:
                    updateProgressHook(
                        self.UpdateProgressReport(
                            currentStage=self.UpdateProgressReport.Stage.TESTING_UNO_SERVER,
                            progressInStage=50
                        )
                    )

                    Paths.testOutputFile().unlink(missing_ok=True)

                    # Test the UNO server.
                    startConversionResponse = self.testUnoServer(
                        startConversionRequest=Types.StartConversionRequest(
                            inputDocxFilePath=Paths.testDocxFile(),
                            outputFilePath=Paths.testOutputFile()
                        )
                    )

                    updateResult.isServerWorking = startConversionResponse.success

                    Paths.testOutputFile().unlink(missing_ok=True)

                    if not updateResult.isServerWorking:
                        print("UNO server health check failed after update.")

                updateProgressHook(
                    self.UpdateProgressReport(
                        currentStage=self.UpdateProgressReport.Stage.TESTING_UNO_SERVER,
                        progressInStage=100
                    )
                )

            # Report final update status.
            isSuccessful = (
                updateResult.isPackageUpdateSuccessful and
                updateResult.isCLIWorking and
                updateResult.isServerStarted and
                updateResult.isServerWorking
            )

            updateProgressHook(
                self.UpdateProgressReport(
                    currentStage=(
                        self.UpdateProgressReport.Stage.COMPLETED
                        if isSuccessful
                        else self.UpdateProgressReport.Stage.FAILED
                    ),
                    progressInStage=100
                )
            )

            return updateResult

# Singleton instance.
libreOfficeManager = LibreOfficeManager()
