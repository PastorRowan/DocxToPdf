

from dataclasses import dataclass
import platform

@dataclass
class PlatformInfo:
    operatingSystem: str | None
    operatingSystemVersion: str | None
    architecture: str | None

def getPlatformInfo() -> PlatformInfo:

    system = platform.system().lower()
    architecture = platform.machine().lower()

    version = ""

    # Detect operating system version
    if system == "windows":
        version = platform.win32_ver()[0]
    elif system == "darwin":
        version = platform.mac_ver()[0]
    elif system == "linux":
        version = platform.release()

    # Normalize architecture
    if architecture in ("amd64", "x86_64"):
        architecture = "x86_64"
    elif architecture in ("arm64", "aarch64"):
        architecture = "aarch64"
    elif architecture in ("i386", "i686", "x86"):
        architecture = "x86"

    return PlatformInfo(
        operatingSystem=system,
        operatingSystemVersion=version,
        architecture=architecture
    )
