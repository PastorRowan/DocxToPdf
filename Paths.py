
from pathlib import Path


def projectRootDir() -> Path:
    return Path(__file__).resolve().parent

def libreOfficeDirectory() -> Path:
    return projectRootDir()

def libreOfficeExecutable() -> Path:
    return libreOfficeDirectory()
