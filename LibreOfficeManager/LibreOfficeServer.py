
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

class LibreOfficeServer:

    def __init__(
        self,
        sofficePath,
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

        self.conversionStatus = {
            "state": "idle",
            "input": None,
            "output": None,
            "error": None
        }

        self.stopRequested = False

    def startServer(self):

        with self.lock:

            if self.process and self.process.poll() is None:
                if self.desktop is not None:
                    return True

            if not os.path.isfile(self.sofficePath):
                raise FileNotFoundError(self.sofficePath)

            self.profileDirectory = tempfile.mkdtemp(
                prefix="libreoffice_profile_"
            )

            profileUrl = uno.systemPathToFileUrl(
                self.profileDirectory
            )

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

                return True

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
        inputPath: str,
        outputPath: str
    ):

        with self.lock:

            if self.desktop is None:
                raise RuntimeError("LibreOffice server is not running.")

            if self.conversionThread and self.conversionThread.is_alive():
                successfullyStoppedConversion = self.stopConversion()
                if not successfullyStoppedConversion:
                    raise RuntimeError("Failed to start another conversion because failed to stop current conversion.")

            if not os.path.isfile(inputPath):
                raise FileNotFoundError(inputPath)

            self.stopRequested = False

            self.conversionStatus = {
                "state": "running",
                "input": inputPath,
                "output": outputPath,
                "error": None
            }

            self.conversionThread = threading.Thread(
                target=self._conversionWorker,
                args=(inputPath, outputPath),
                daemon=True
            )

            self.conversionThread.start()

            return True

    def _conversionWorker(
        self,
        inputPath: str,
        outputPath: str
    ):

        document = None

        try:

            inputUrl = uno.systemPathToFileUrl(os.path.abspath(inputPath))

            outputUrl = uno.systemPathToFileUrl(os.path.abspath(outputPath))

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
                if self.stopRequested:
                    self.conversionStatus["state"] = "cancelled"
                else:
                    self.conversionStatus["state"] = "completed"

        except Exception as error:

            with self.lock:
                if self.stopRequested:
                    self.conversionStatus["state"] = "cancelled"
                else:
                    self.conversionStatus["state"] = "failed"
                    self.conversionStatus["error"] = str(error)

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

    def stopConversion(self):

        with self.lock:

            if not self.conversionThread or not self.conversionThread.is_alive():
                return False

            self.stopRequested = True
            document = self.conversionDocument

        if document is not None:

            try:
                document.close(True)
            except Exception:
                pass

        return True

    def getConversionStatus(self):
        with self.lock:
            return dict(self.conversionStatus)

    def shutdownServer(self):

        self.stopConversion()

        with self.lock:

            process = self.process

            self.desktop = None
            self.context = None
            self.process = None

        if process is not None and process.poll() is None:

            process.terminate()

            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

        with self.lock:

            self.conversionStatus = {
                "state": "idle",
                "input": None,
                "output": None,
                "error": None
            }

        if self.profileDirectory:

            shutil.rmtree(
                self.profileDirectory,
                ignore_errors=True
            )

            self.profileDirectory = None

        return True

def sendResponse(response):
    sys.stdout.write(
        json.dumps(response) + "\n"
    )
    sys.stdout.flush()

def main():

    # Allow the application to specify the soffice executable.

    if len(sys.argv) < 2:
        raise RuntimeError("Usage: python.exe libreOfficePythonExecutableScript.py <soffice-path>")

    server = LibreOfficeServer(sys.argv[1])

    try:

        for line in sys.stdin:

            try:

                request = json.loads(line)

                command = request.get("command")

                match command:
                    case "startServer":
                        result = server.startServer()
                    case "startConversion" | "testServer":
                        result = server.startConversion(
                            inputPath=request["input"],
                            outputPath=request["output"]
                        )
                    case "stopConversion":
                        result = server.stopConversion()
                    case "getConversionStatus":
                        result = server.getConversionStatus()
                    case "shutdownServer":
                        result = server.shutdownServer()
                    case "exit":
                        server.shutdownServer()
                        sendResponse({
                            "success": True,
                            "result": None
                        })
                    case _:
                        raise ValueError(
                            f"Unknown command: {command}"
                        )

                sendResponse({
                    "success": True,
                    "result": result
                })

            except Exception as error:

                sendResponse({
                    "success": False,
                    "error": str(error)
                })

    finally:
        server.shutdownServer()


if __name__ == "__main__":
    main()
