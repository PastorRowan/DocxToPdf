
from pathlib import Path

def getUniquePath(
    path: Path,
    reservedPaths: set[Path] | None = None
) -> Path:

    if reservedPaths is None:
        reservedPaths = set()

    counter: int = 2

    while True:

        uniquePath = path.with_name(f"{path.stem} ({counter}){path.suffix}")

        if (
            uniquePath not in reservedPaths
            and not uniquePath.exists()
        ):
            return uniquePath

        counter += 1
