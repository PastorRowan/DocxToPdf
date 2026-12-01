
import threading
from pathlib import Path
from collections.abc import Iterable

class InputPaths():

    _lock: threading.RLock
    _paths: dict[ Path, None ]

    def __init__(self) -> None:
        self._lock = threading.RLock()

    def getPaths(self) -> tuple[ Path, ... ]:
        with self._lock:
            return tuple(self._paths.keys())

    def _addPath(
        self,
        path: Path
    ):
        if path not in self._paths:
            self._paths[path] = None

    def addPath(
        self,
        path: Path
    ) -> None:
        with self._lock:
            self._addPath(path)

    def _addPaths(
        self,
        paths: Iterable[Path]
    ) -> None:
        for path in paths:
            self._addPath(path)

    def addPaths(
        self,
        paths: Iterable[Path]
    ) -> None:
        with self._lock:
            self._addPaths(paths)

    def _removePath(
        self,
        path: Path
    ) -> None:
        self._paths.pop(path, None)

    def removePath(
        self,
        path: Path
    ) -> None:
        with self._lock:
            self._removePath(path)

    def _clearPaths(
        self
    ) -> None:
        self._paths.clear()

    def clearPaths(
        self
    ) -> None:
        with self._lock:
            self._clearPaths()
