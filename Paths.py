
from pathlib import Path

def projectRootDir() -> Path:
    return Path(__file__).resolve().parent

def libreOfficeManagerDirectory() -> Path:
    return projectRootDir() / "LibreOfficeManager"

def _testFilesDirectory() -> Path:
    return projectRootDir() / "testFiles"

def testOutputDir() -> Path:
    return _testFilesDirectory()

def testDocxFile() -> Path:
    return _testFilesDirectory() / "testDocxFile.docx"

def testOutputFile() -> Path:
    return _testFilesDirectory() / "testDocxFile.pdf"

def libreOfficeInstallerBackupDirectory() -> Path:
    return projectRootDir() / "LibreOfficeInstallerBackupDirectory"

def libreOfficeDirectory() -> Path:
    return projectRootDir() / "LibreOffice"

def libreOfficeExecutable() -> Path:
    return libreOfficeDirectory() / "program" / "soffice.exe"

def libreOfficePythonExecutable() -> Path:
    return libreOfficeDirectory() / "program" / "python.exe"

def libreOfficePythonServerScript() -> Path:
    return libreOfficeManagerDirectory() / "LibreOfficeServer.py"
