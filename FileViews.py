
from FileView import FileView

import tkinter as tk
from tkinter import ttk
from pathlib import Path
import threading
import copy
from collections.abc import Iterable

class FileViews(ttk.Frame):

    type FileViewsDict = dict[
        Path,
        FileView
    ]

    _lock: threading.RLock
    _fileViews: FileViewsDict
    # _selectedFileViewsLock:  threading.RLock
    _selectedFileViews: FileViewsDict
    _fileViewsContainer: ttk.Frame

    def __init__(
        self,
        master: tk.Misc
    ) -> None:
        super().__init__(
            master=master
        )
        self._lock = threading.RLock()
        self._fileViews = {}
        # self._selectedFileViewsLock = threading.RLock()
        self._selectedFileViews = {}
        self._fileViewsContainer = ttk.Frame(
            master=self
        )
        self._fileViewsContainer.pack(
            fill="both",
            expand=False
        )

    def _getFileView(
        self,
        file: Path
    ) -> FileView | None:
        return self._fileViews.get(file, None)

    def getFileView(
        self,
        file: Path
    ) -> FileView | None:
        with self._lock:
            return self._getFileView(file)

    def _getFileViews(self) -> FileViewsDict:
        return self._fileViews

    def getFileViews(self) -> FileViewsDict:
        with self._lock:
            return copy.deepcopy(self._getFileViews())

    def _getFilePaths(self) -> tuple[ Path, ... ]:
        return tuple(self._getFileViews().keys())

    def getFilePaths(self) -> tuple[ Path, ... ]:
        with self._lock:
            return self._getFilePaths()

    def _getSelectedFileViews(self) -> FileViewsDict:
        return self._selectedFileViews

    def getSelectedFileViews(self) -> FileViewsDict:
        with self._lock:
            return copy.deepcopy(self._getSelectedFileViews())

    def _getSelectedFilePaths(self) -> tuple[ Path, ... ]:
            return tuple(self._getSelectedFileViews().keys())

    def getSelectedFilePaths(self) -> tuple[ Path, ... ]:
        with self._lock:
            return self._getSelectedFilePaths()

    def _toggleFileViewSelection(
        self,
        file: Path
    ) -> None:
        toggledFileView = self._fileViews.get(file, None)
        if toggledFileView is None:
            return
        if toggledFileView._file in self._selectedFileViews:
            self._selectedFileViews.pop(file, None)
        else:
            self._selectedFileViews[file] = toggledFileView

    def toggleFileViewSelection(
        self,
        file: Path
    ) -> None:
        with self._lock:
            self._toggleFileViewSelection(file)

    def _removeSelectedFileViews(self) -> None:
        selectedFilePaths = self._getSelectedFilePaths()
        self._removeFileViews(selectedFilePaths)
        self._selectedFileViews.clear()

    def removeSelectedFileViews(self) -> None:
        with self._lock:
            self._removeSelectedFileViews()

    def _addFileView(
        self,
        file: Path
    ) -> FileView:

        def _onFileViewClickCallback(
            event: tk.Event,
            fileView: FileView
        ):
            print("_onFileViewClickCallback")

        fileView = FileView(
            master=self._fileViewsContainer,
            file=file,
            onClickCallback=_onFileViewClickCallback
        )
        fileView.pack(
            fill="x",
            padx=5,
            pady=3
        )
        self._fileViews[file] = fileView
        return fileView

    def addFileView(
        self,
        file: Path
    ) -> FileView:
        with self._lock:
            return self._addFileView(file)

    def _addFileViews(
        self,
        files: Iterable[Path]
    ) -> None:
        for file in files:
            self.addFileView(file)

    def addFileViews(
        self,
        files: Iterable[Path]
    ) -> None:
        with self._lock:
            self._addFileViews(files)

    def _updateFileView(
        self,
        file: Path
    ) -> None:
        fileView = self._fileViews.get(file)
        if fileView is not None:
            fileView.updateFileView(file)

    def updateFileView(
        self,
        file: Path
    ) -> None:
        with self._lock:
            self._updateFileView(file)

    def _removeFileView(
        self,
        file: Path
    ) -> None:
        fileView = self._fileViews.pop(
            file,
            None
        )
        if fileView is not None:
            fileView.destroy()

    def removeFileView(
        self,
        file: Path
    ) -> None:
        with self._lock:
            self._removeFileView(file)

    def _removeFileViews(
        self,
        files: Iterable[Path]
    ) -> None:
        for file in files:
            self._removeFileView(file)

    def removeFileViews(
        self,
        files: Iterable[Path]
    ) -> None:
        with self._lock:
            self._removeFileViews(files)

    def _updateFileViews(
        self,
        files: Iterable[Path]
    ) -> None:
        # Remove views for files that no longer exist.
        for file in list(self._fileViews.keys()):
            if file not in files:
                self._removeFileView(file)

        # Add or update conversion views.
        for file in files:
            fileView = self._fileViews.get(file)
            if fileView is None:
                self._addFileView(file)
            else:
                fileView.updateFileView(file)

    def updateFileViews(
        self,
        files: Iterable[Path]
    ) -> None:
        with self._lock:
            self._updateFileViews(files)

    def _clearFileViews(self) -> None:
        for fileView in self._fileViews.values():
            fileView.destroy()
        self._fileViews.clear()

    def clearFileViews(self) -> None:
        with self._lock:
            self._clearFileViews()
