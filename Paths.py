
from pathlib import Path


def projectRootDir() -> Path:
    return Path(__file__).resolve().parent

def testFilesDirectory() -> Path:
    return projectRootDir() / "testFiles"

def testDocxFile() -> Path:
    return testFilesDirectory() / "testDocxFile.docx"

def testOuputFile() -> Path:
    return testFilesDirectory() / "testPdfFile.pdf"

def libreOfficeInstallerBackupDirectory() -> Path:
    return projectRootDir() / "LibreOfficeInstallerBackupDirectory"

def libreOfficeDirectory() -> Path:
    return projectRootDir() / "LibreOffice"

def libreOfficeExecutable() -> Path:
    return libreOfficeDirectory() / "program" / "soffice.exe"
