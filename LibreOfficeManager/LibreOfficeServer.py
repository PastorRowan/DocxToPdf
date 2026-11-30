
import sys
import os
import json
import time
import shutil
import tempfile
import threading
import subprocess

from pathlib import Path

import uno

CURRENT_DIRECTORY = Path(__file__).resolve().parent

if str(CURRENT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIRECTORY))

import Types

class LibreOfficeServer:

    sofficePath: Path
    port: int
    process: subprocess.Popen | None
    context: uno.XComponentContext | None
    desktop: object | None
    profileDirectory: Path | None
    lock: threading.RLock
    conversionThread: threading.Thread | None
    conversionStatus: Types.ConversionStatus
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

        self.conversionThread = None
        self.conversionDocument = None

        self.conversionStatus = Types.ConversionStatus()

        self.stopRequested = False

    def startServer(
        self,
        startServerRequest: Types.StartServerRequest
    ) -> Types.StartServerResponse:

        with self.lock:

            if self.process and self.process.poll() is None:
                if self.desktop is not None:
                    return Types.StartServerResponse(
                        id=startServerRequest.id,
                        success=False,
                        error=""
                    )

            if not os.path.isfile(self.sofficePath):
                raise FileNotFoundError(self.sofficePath)

            self.profileDirectory = Path(tempfile.mkdtemp(
                prefix="libreoffice_profile_"
            ))

            profileUrl = uno.systemPathToFileUrl(self.profileDirectory)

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

        resolver = uno.getComponentContext().ServiceManager.createInstanceWithContext(
            "com.sun.star.bridge.UnoUrlResolver",
            uno.getComponentContext()
        )

        connectionUrl = (
            f"uno:socket,host=127.0.0.1,port={self.port};"
            "urp;StarOffice.ComponentContext"
        )

        # Wait for LibreOffice to become available.

        lastError = None

        deadline = time.monotonic() + 80

        while time.monotonic() < deadline:

            if self.process.poll() is not None:
                raise RuntimeError(f"LibreOffice terminated unexpectedly with exit code "f"{self.process.returncode}.")

            try:

                context = resolver.resolve(connectionUrl)

                desktop = context.ServiceManager.createInstanceWithContext(
                    "com.sun.star.frame.Desktop",
                    context
                )

                with self.lock:
                    self.context = context
                    self.desktop = desktop

                return Types.StartServerResponse(
                    id=startServerRequest.id,
                    success=True
                )

            except Exception as e:
                lastError = e
                print(
                    f"UNO connection attempt failed: {e}",
                    file=sys.stderr,
                    flush=True
                )
                time.sleep(0.5)

        raise TimeoutError(
            f"LibreOffice UNO server connection timed out.\n"
            f"Last connection error: {lastError}"
        )

    def startConversion(
        self,
        startConversionRequest: Types.StartConversionRequest
    ) -> Types.StartConversionResponse:

        with self.lock:

            if self.desktop is None:
                raise RuntimeError("LibreOffice server is not running.")

            if not startConversionRequest.inputDocxFilePath.is_file():
                raise FileNotFoundError(startConversionRequest.inputDocxFilePath)

            if self.conversionThread is not None:
                if self.conversionThread.is_alive():
                    stopResponse = self.stopConversion()
                    if not stopResponse.success:
                        raise RuntimeError("Failed to start another conversion because the current conversion could not be stopped.")

            if self.conversionThread is not None:
                self.conversionThread.join(timeout=5)

            if self.conversionThread is not None and self.conversionThread.is_alive():
                raise RuntimeError("The previous conversion has not stopped yet.")

            self.stopRequested = False

            self.conversionStatus = Types.ConversionStatus(
                state=Types.ConversionStatus.State.RUNNING,
                inputDocxFilePath=startConversionRequest.inputDocxFilePath,
                outputFilePath=startConversionRequest.outputFilePath
            )

            self.conversionThread = threading.Thread(
                target=self._conversionWorker,
                args=(
                    startConversionRequest.inputDocxFilePath,
                    startConversionRequest.outputFilePath
                ),
                daemon=True
            )

            self.conversionThread.start()

            return Types.StartConversionResponse(
                id=startConversionRequest.id,
                success=True,
                inputDocxFilePath=startConversionRequest.inputDocxFilePath,
                outputFilePath=startConversionRequest.outputFilePath
            )

    def _conversionWorker(
        self,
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

            document = self.desktop.loadComponentFromURL(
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
                self.conversionDocument = document
                if self.stopRequested:
                    self.conversionStatus.state = Types.ConversionStatus.State.CANCELLED
                    return

            document.storeToURL(
                outputUrl,
                (
                    self._property("FilterName", "writer_pdf_Export"),
                    self._property("Overwrite", True)
                )
            )

            with self.lock:
                if self.stopRequested:
                    self.conversionStatus.state = Types.ConversionStatus.State.CANCELLED
                else:
                    self.conversionStatus.state = Types.ConversionStatus.State.COMPLETED

        except Exception as error:

            with self.lock:
                if self.stopRequested:
                    self.conversionStatus.state = Types.ConversionStatus.State.CANCELLED
                else:
                    self.conversionStatus.state = Types.ConversionStatus.State.FAILED
                    self.conversionStatus.error = str(error)

        finally:
            if document is not None:
                try:
                    document.close(True)
                except Exception as e:
                    print("Failed to close document after document conversion: ", e)
            with self.lock:
                self.conversionDocument = None

    def _property(self, name, value):
        prop = uno.createUnoStruct(
            "com.sun.star.beans.PropertyValue"
        )
        prop.Name = name
        prop.Value = value
        return prop

    def stopConversion(
        self,
        stopConversionRequest: Types.StopConverionRequest = Types.StopConverionRequest()
    ) -> Types.StopConversionResponse:

        with self.lock:

            if not self.conversionThread or not self.conversionThread.is_alive():
                return Types.StopConversionResponse(
                    id=stopConversionRequest.id,
                    success=False,
                    error="No conversion is currently running."
                )

            self.stopRequested = True
            document = self.conversionDocument

        if document is not None:

            try:
                document.close(True)
            except Exception:
                pass

        return Types.StopConversionResponse(
            id=stopConversionRequest.id,
            success=True
        )

    def getConversionStatus(
        self,
        getConversionStatusRequest: Types.GetConversionStatusRequest
    ) -> Types.GetConversionStatusResponse:
        with self.lock:
            return Types.GetConversionStatusResponse(
                id=getConversionStatusRequest.id,
                success=True,
                conversionStatus=self.conversionStatus
            )

    def shutdownServer(
        self,
        shutdownServerRequest: Types.ShutdownServerRequest = Types.ShutdownServerRequest()
    ) -> Types.ShutdownServerResponse:

        stopResponse = self.stopConversion()

        if stopResponse.success:
            with self.lock:
                conversionThread = self.conversionThread
                if conversionThread is not None:
                    conversionThread.join(timeout=5)
                    if conversionThread.is_alive():
                        raise RuntimeError(
                            "Could not shut down LibreOffice because "
                            "the conversion thread is still running."
                        )

        with self.lock:
                process = self.process
                self.desktop = None
                self.context = None
                self.process = None
                self.conversionDocument = None
                self.conversionThread = None
                self.stopRequested = False
                self.conversionStatus = Types.ConversionStatus()

        if process is not None and process.poll() is None:

            process.terminate()

            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

        if self.profileDirectory is not None:
            shutil.rmtree(
                self.profileDirectory,
                ignore_errors=True
            )
            self.profileDirectory = None
        return Types.ShutdownServerResponse(
            id=shutdownServerRequest.id,
            success=True
        )

def sendResponse(
    response: Types.Response
) -> None:
    sys.stdout.write(response.toJson() + "\n")
    sys.stdout.flush()

def main():

    # Allow the application to specify the soffice executable.

    if len(sys.argv) < 2:
        raise RuntimeError("Usage: python.exe C:\\Path\\to\\LibreOfficeServer.py <soffice-path>")

    server = LibreOfficeServer(Path(sys.argv[1]))

    try:

        for line in sys.stdin:

            try:

                request = Types.Request.fromJson(line)

                match request.command:
                    case Types.Command.START_SERVER:
                        response = server.startServer(
                            startServerRequest=Types.StartServerRequest.fromJson(line)
                        )
                    case Types.Command.START_CONVERSION:
                        response = server.startConversion(
                            startConversionRequest=Types.StartConversionRequest.fromJson(line)
                        )
                    case Types.Command.STOP_CONVERSION:
                        response = server.stopConversion(
                            stopConversionRequest=Types.StopConverionRequest.fromJson(line)
                        )
                    case Types.Command.GET_CONVERSION_STATUS:
                        response = server.getConversionStatus(
                            getConversionStatusRequest=Types.GetConversionStatusRequest.fromJson(line)
                        )
                    case Types.Command.SHUTDOWN_SERVER:
                        response = server.shutdownServer(
                            shutdownServerRequest=Types.ShutdownServerRequest.fromJson(line)
                        )
                    case Types.Command.EXIT:
                        response = server.shutdownServer()
                    case _:
                        raise ValueError(f"Unknown command: {request.command}")

                sendResponse(response=response)

            except Exception as error:
                print(f"Request failed: {error}", file=sys.stderr, flush=True)

    finally:
        server.shutdownServer(shutdownServerRequest=Types.ShutdownServerRequest())

if __name__ == "__main__":
    main()
