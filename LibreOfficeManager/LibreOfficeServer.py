
import sys
import os
import json
import time
import shutil
import tempfile
import threading
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import uno

CURRENT_DIRECTORY = Path(__file__).resolve().parent

if str(CURRENT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIRECTORY))

import SharedTypes

class LibreOfficeServer:

    sofficePath: Path
    port: int
    process: subprocess.Popen | None
    context: object | None
    desktop: object | None
    profileDirectory: Path | None
    lock: threading.RLock
    conversionControlLock: threading.Lock
    conversionThread: threading.Thread | None
    conversionStatus: SharedTypes.ConversionStatus
    stopRequested: bool

    def __init__(
        self,
        sofficePath: Path,
        port=2002
    ):

        self.sofficePath = sofficePath
        self.port = port

        self.process = None
        self.context = None
        self.desktop = None

        self.profileDirectory = None

        self.lock = threading.RLock()

        # Serializes conversion start/stop operations.
        self.conversionControlLock = threading.Lock()

        self.conversionThread = None
        self.conversionDocument = None
        self.conversionStatus = SharedTypes.ConversionStatus()

        self.stopRequested = False

    def startServer(
        self,
        startServerRequest: SharedTypes.StartServerRequest
    ) -> SharedTypes.StartServerResponse:
        with self.lock:
            if self.process is not None and self.process.poll() is None:
                if self.desktop is not None:
                    return SharedTypes.StartServerResponse(
                        id=startServerRequest.id,
                        success=False,
                        error="LibreOffice server is already running."
                    )
                raise RuntimeError("LibreOffice process is running but the UNO connection has not been established.")

            if not self.sofficePath.is_file():
                raise FileNotFoundError(self.sofficePath)

            self.profileDirectory = Path(tempfile.mkdtemp(prefix="libreoffice_profile_"))

            profileUrl = uno.systemPathToFileUrl(str(self.profileDirectory))

            args = (
                self.sofficePath,
                "--headless",
                "--nologo",
                "--nodefault",
                "--nofirststartwizard",
                f"-env:UserInstallation={profileUrl}",
                f"--accept=socket,host=127.0.0.1,"
                f"port={self.port};urp;StarOffice.ServiceManager"
            )

            self.process = subprocess.Popen(
                args=args,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            process = self.process

        resolver = uno.getComponentContext().ServiceManager.createInstanceWithContext(
            "com.sun.star.bridge.UnoUrlResolver",
            uno.getComponentContext()
        )

        connectionUrl = f"uno:socket,host=127.0.0.1,port={self.port};urp;StarOffice.ComponentContext"

        lastError = None
        deadline = time.monotonic() + 100

        try:

            while time.monotonic() < deadline:

                if process.poll() is not None:
                    raise RuntimeError(f"LibreOffice terminated unexpectedly with exit code '{process.returncode}'.")

                try:

                    context = resolver.resolve(connectionUrl)

                    desktop = context.ServiceManager.createInstanceWithContext(
                        "com.sun.star.frame.Desktop",
                        context
                    )

                    with self.lock:
                        self.context = context
                        self.desktop = desktop

                    return SharedTypes.StartServerResponse(
                        id=startServerRequest.id,
                        success=True
                    )

                except Exception as error:

                    lastError = error
                    time.sleep(0.5)

            raise TimeoutError(
                "LibreOffice UNO server connection timed out.\n"
                f"Last connection error: {lastError}"
            )

        except Exception:

            if process.poll() is None:
                process.terminate()

                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

            with self.lock:
                self.process = None
                self.context = None
                self.desktop = None

            if self.profileDirectory is not None:
                shutil.rmtree(
                    self.profileDirectory,
                    ignore_errors=True
                )
                self.profileDirectory = None

            raise

    def convert(
        self,
        conversionRequest: SharedTypes.ConversionRequest
    ) -> SharedTypes.ConversionResponse:

        with self.conversionControlLock:

            with self.lock:

                if self.desktop is None:
                    raise RuntimeError("LibreOffice server is not running.")

                if not conversionRequest.inputDocxFilePath.is_file():
                    raise FileNotFoundError(conversionRequest.inputDocxFilePath)

                # A previous conversion should already have finished.
                if (
                    self.conversionThread is not None
                    and self.conversionThread.is_alive()
                ):
                    raise RuntimeError("A conversion is already running.")

                self.stopRequested = False

                self.conversionStatus = SharedTypes.ConversionStatus(
                    state=SharedTypes.ConversionStatus.State.RUNNING,
                    inputDocxFilePath=conversionRequest.inputDocxFilePath,
                    outputFilePath=conversionRequest.outputFilePath
                )

                conversionThread = threading.Thread(
                    target=self._conversionWorker,
                    args=(
                        self.desktop,
                        conversionRequest.inputDocxFilePath,
                        conversionRequest.outputFilePath
                    ),
                    daemon=True
                )

                self.conversionThread = conversionThread
                conversionThread.start()

            # Wait for the entire conversion, including its cleanup.
            # Do NOT hold self.lock here.
            conversionThread.join()

            with self.lock:
                status = self.conversionStatus

            success = (status.state == SharedTypes.ConversionStatus.State.COMPLETED)

            return SharedTypes.ConversionResponse(
                id=conversionRequest.id,
                success=success,
                inputDocxFilePath=conversionRequest.inputDocxFilePath,
                outputFilePath=conversionRequest.outputFilePath,
                error=status.error
            )

    def _conversionWorker(
        self,
        desktop,
        inputDocxFilePath: Path,
        outputFilePath: Path
    ) -> None:

        document = None

        try:

            inputUrl = uno.systemPathToFileUrl(os.path.abspath(inputDocxFilePath))

            outputUrl = uno.systemPathToFileUrl(os.path.abspath(outputFilePath))

            properties = (
                self._property("Hidden", True),
                self._property("ReadOnly", True)
            )

            document = desktop.loadComponentFromURL(
                inputUrl,
                "_blank",
                0,
                properties
            )

            if document is None:
                raise RuntimeError("Could not open input document.")

            with self.lock:
                self.conversionDocument = document

                if self.stopRequested:
                    raise RuntimeError("Conversion cancelled.")

            document.storeToURL(
                outputUrl,
                (
                    self._property("FilterName", "writer_pdf_Export"),
                    self._property("Overwrite", True)
                )
            )

            with self.lock:

                if self.stopRequested:
                    self.conversionStatus.state = SharedTypes.ConversionStatus.State.CANCELLED
                else:
                    self.conversionStatus.state = SharedTypes.ConversionStatus.State.COMPLETED

        except Exception as error:
            with self.lock:
                if self.stopRequested:
                    self.conversionStatus.state = SharedTypes.ConversionStatus.State.CANCELLED
                else:
                    self.conversionStatus.state = SharedTypes.ConversionStatus.State.FAILED
                    self.conversionStatus.error = str(error)
        finally:
            if document is not None:
                try:
                    document.close(True)
                except Exception as error:
                    print(
                        f"Failed to close document: {error}",
                        file=sys.stderr,
                        flush=True
                    )
            with self.lock:
                self.conversionDocument = None

    def _property(self, name, value):
        prop = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
        prop.Name = name
        prop.Value = value
        return prop

    def _requestStopConversion(self) -> threading.Thread | None:
        with self.lock:
            conversionThread = self.conversionThread
            if conversionThread is None or not conversionThread.is_alive():
                return None
            self.stopRequested = True
            document = self.conversionDocument
        if document is not None:
            try:
                document.close(True)
            except Exception:
                pass
        return conversionThread

    def stopConversion(
        self,
        stopConversionRequest: SharedTypes.StopConverionRequest
    ) -> SharedTypes.StopConversionResponse:
        conversionThread = self._requestStopConversion()
        if conversionThread is None:
            return SharedTypes.StopConversionResponse(
                id=stopConversionRequest.id,
                success=False,
                error="No active conversion to stop."
            )
        # Wait until the worker has finished, including its cleanup.
        conversionThread.join()
        with self.lock:
            success = (self.conversionStatus.state == SharedTypes.ConversionStatus.State.CANCELLED)
        return SharedTypes.StopConversionResponse(
            id=stopConversionRequest.id,
            success=success,
            error=None if success else "The conversion did not finish in a cancelled state."
        )

    def getConversionStatus(
        self,
        getConversionStatusRequest: SharedTypes.GetConversionStatusRequest
    ) -> SharedTypes.GetConversionStatusResponse:
        with self.lock:
            return SharedTypes.GetConversionStatusResponse(
                id=getConversionStatusRequest.id,
                success=True,
                conversionStatus=self.conversionStatus
            )

    def shutdownServer(
        self,
        shutdownServerRequest: SharedTypes.ShutdownServerRequest = SharedTypes.ShutdownServerRequest()
    ) -> SharedTypes.ShutdownServerResponse:

        # Request cancellation first.
        self._requestStopConversion()

        with self.lock:
            conversionThread = self.conversionThread

        # Never join while holding self.lock.
        if conversionThread is not None:
            conversionThread.join(timeout=5)
            if conversionThread.is_alive():
                raise RuntimeError("Could not shut down LibreOffice because the conversion thread is still running.")

        with self.lock:
            process = self.process
            profileDirectory = self.profileDirectory
            self.desktop = None
            self.context = None
            self.process = None
            self.profileDirectory = None
            self.conversionDocument = None
            self.conversionThread = None
            self.stopRequested = False
            self.conversionStatus = SharedTypes.ConversionStatus()

        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

        if profileDirectory is not None:
            shutil.rmtree(
                profileDirectory,
                ignore_errors=True
            )
        return SharedTypes.ShutdownServerResponse(
            id=shutdownServerRequest.id,
            success=True
        )

responseLock = threading.RLock()

def sendResponse(
    response: SharedTypes.Response
) -> None:
    with responseLock:
        sys.stdout.write(response.toJson() + "\n")
        sys.stdout.flush()

def makeErrorResponse(
    request: SharedTypes.Request,
    error: Exception
) -> SharedTypes.Response:

    errorMessage = str(error)

    match request.command:
        case SharedTypes.Command.START_SERVER:
            return SharedTypes.StartServerResponse(
                id=request.id,
                success=False,
                error=errorMessage
            )
        case SharedTypes.Command.START_CONVERSION:
            return SharedTypes.ConversionResponse(
                id=request.id,
                success=False,
                inputDocxFilePath=request.inputDocxFilePath,
                outputFilePath=request.outputFilePath,
                error=errorMessage
            )
        case SharedTypes.Command.STOP_CONVERSION:
            return SharedTypes.StopConversionResponse(
                id=request.id,
                success=False,
                error=errorMessage
            )
        case SharedTypes.Command.GET_CONVERSION_STATUS:
            return SharedTypes.GetConversionStatusResponse(
                id=request.id,
                success=False,
                conversionStatus=SharedTypes.ConversionStatus(
                    state=SharedTypes.ConversionStatus.State.FAILED,
                    error=errorMessage
                ),
                error=errorMessage
            )
        case SharedTypes.Command.SHUTDOWN_SERVER:
            return SharedTypes.ShutdownServerResponse(
                id=request.id,
                success=False,
                error=errorMessage
            )
        case SharedTypes.Command.EXIT:
            return SharedTypes.ExitResponse(
                id=request.id,
                success=False,
                error=errorMessage
            )
        case _:
            raise ValueError(f"Unsupported command: {request.command}")

def processRequest(
    server: LibreOfficeServer,
    request: SharedTypes.Request
) -> None:

    try:

        match request.command:
            case SharedTypes.Command.START_SERVER:
                response = server.startServer(
                    startServerRequest=request
                )
            case SharedTypes.Command.START_CONVERSION:
                response = server.convert(
                    conversionRequest=request
                )
            case SharedTypes.Command.STOP_CONVERSION:
                response = server.stopConversion(
                    stopConversionRequest=request
                )
            case SharedTypes.Command.GET_CONVERSION_STATUS:
                response = server.getConversionStatus(
                    getConversionStatusRequest=request
                )
            case SharedTypes.Command.SHUTDOWN_SERVER:
                response = server.shutdownServer(
                    shutdownServerRequest=request
                )
            case SharedTypes.Command.EXIT:
                shutdownResponse = server.shutdownServer(
                    shutdownServerRequest=SharedTypes.ShutdownServerRequest(
                        id=request.id
                    )
                )
                response = SharedTypes.ExitResponse(
                    id=request.id,
                    success=shutdownResponse.success,
                    error=shutdownResponse.error
                )
            case _:
                raise ValueError(f"Unsupported command: {request.command}")

        sendResponse(response)

    except Exception as error:

        print(
            f"Request '{request.id}' failed: {error}",
            file=sys.stderr,
            flush=True
        )

        try:
            sendResponse(makeErrorResponse(request, error))
        except Exception as responseError:
            print(
                f"Could not send error response: {responseError}",
                file=sys.stderr,
                flush=True
            )

def readRequest(line: str) -> SharedTypes.Request:

    requestData = json.loads(line)

    command = SharedTypes.Command(requestData["command"])

    match command:
        case SharedTypes.Command.START_SERVER:
            return SharedTypes.StartServerRequest.fromJson(line)
        case SharedTypes.Command.START_CONVERSION:
            return SharedTypes.ConversionRequest.fromJson(line)
        case SharedTypes.Command.STOP_CONVERSION:
            return SharedTypes.StopConverionRequest.fromJson(line)
        case SharedTypes.Command.GET_CONVERSION_STATUS:
            return SharedTypes.GetConversionStatusRequest.fromJson(line)
        case SharedTypes.Command.SHUTDOWN_SERVER:
            return SharedTypes.ShutdownServerRequest.fromJson(line)
        case SharedTypes.Command.EXIT:
            return SharedTypes.ExitRequest.fromJson(line)
        case _:
            raise ValueError(f"Unsupported command: {command}")

def main():

    if len(sys.argv) < 2:
        raise RuntimeError("Usage: python.exe LibreOfficeServer.py <soffice-path>")

    server = LibreOfficeServer(Path(sys.argv[1]))

    conversionExecutor = ThreadPoolExecutor(max_workers=1)
    executor = ThreadPoolExecutor(max_workers=4)

    try:

        for line in sys.stdin:

            line = line.strip()

            if not line:
                continue

            try:

                request = readRequest(line)

                command = request.command

                if command == SharedTypes.Command.START_CONVERSION:

                    conversionExecutor.submit(
                        processRequest,
                        server,
                        request
                    )
                # Lifecycle operations act as synchronization barriers.
                elif command in (
                    SharedTypes.Command.START_SERVER,
                    SharedTypes.Command.SHUTDOWN_SERVER,
                    SharedTypes.Command.EXIT
                ):

                    if command in (
                        SharedTypes.Command.SHUTDOWN_SERVER,
                        SharedTypes.Command.EXIT
                    ):
                        server._requestStopConversion()

                    # Finish previously submitted requests first.
                    executor.shutdown(wait=True)
                    conversionExecutor.shutdown(wait=True)

                    # Process the lifecycle operation synchronously.
                    processRequest(
                        server=server,
                        request=request
                    )

                    if command == SharedTypes.Command.EXIT:
                        break

                    # Recreate both executors.
                    executor = ThreadPoolExecutor(max_workers=4)
                    conversionExecutor = ThreadPoolExecutor(max_workers=1)

                else:

                    # Process ordinary requests concurrently.
                    executor.submit(
                        processRequest,
                        server,
                        request
                    )

            except Exception as error:

                print(
                    f"Failed to dispatch request: {error}",
                    file=sys.stderr,
                    flush=True
                )

    finally:

        executor.shutdown(wait=True)
        conversionExecutor.shutdown(wait=True)

        try:
            server.shutdownServer(
                shutdownServerRequest=SharedTypes.ShutdownServerRequest()
            )
        except Exception as error:
            print(
                f"Failed to shut down LibreOffice server: {error}",
                file=sys.stderr,
                flush=True
            )


if __name__ == "__main__":
    main()
