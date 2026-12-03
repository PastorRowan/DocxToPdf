
from FileView import FileView

import tkinter as tk
from tkinter import ttk
from pathlib import Path
from ScrollableFrame import ScrollableFrame
import copy
from collections.abc import Iterable

class FileViews(ttk.Labelframe):

    type FileViewsDict = dict[
        Path,
        FileView
    ]
    type FileViewsContainer = ScrollableFrame

    _fileViews: FileViewsDict
    _selectedFileViews: FileViewsDict
    _fileViewsContainer: FileViewsContainer

    def __init__(
        self,
        master: tk.Misc,
        text: str = "",
        height: int = 250
    ) -> None:
        super().__init__(
            master=master,
            text=text,
            height=height
        )
        self._fileViews = {}
        self._selectedFileViews = {}
        self._fileViewsContainer = ScrollableFrame(
            master=self,
            height=height
        )
        self._fileViewsContainer.pack(
            fill="x",
            expand=False
        )

    def _getFileView(
        self,
        file: Path
    ) -> FileView | None:
        return self._fileViews.get(file, None)

    def _getFileViews(self) -> FileViewsDict:
        return self._fileViews

    def getFilePaths(self) -> tuple[ Path, ... ]:
        return tuple(self._getFileViews().keys())

    def _getSelectedFileViews(self) -> FileViewsDict:
        return self._selectedFileViews

    def getSelectedFilePaths(self) -> tuple[ Path, ... ]:
        return tuple(self._getSelectedFileViews().keys())

    def getFilesCount(self) -> int:
        return len(self._fileViews)

    def getSelectedFilesCount(self) -> int:
        return len(self._selectedFileViews)

    def doesFileAlreadyExist(
        self,
        file: Path
    ) -> bool:
        return (self._getFileView(file) is not None)

    def toggleFileViewSelection(
        self,
        file: Path
    ) -> None:
        fileView = self._getFileView(file)
        if fileView is None:
            return
        if file in self._selectedFileViews:
            self._selectedFileViews.pop(file, None)
            fileView.setSelected(False)
        else:
            self._selectedFileViews[file] = fileView
            fileView.setSelected(True)

    def removeSelectedFileViews(self) -> None:
        selectedFilePaths = self.getSelectedFilePaths()
        self.removeFileViews(selectedFilePaths)
        self._selectedFileViews.clear()

    def addFileView(
        self,
        file: Path
    ) -> FileView:

        def _onFileViewClickCallback(
            event: tk.Event,
            fileView: FileView
        ):
            self.toggleFileViewSelection(fileView.getFile())

        fileView = FileView(
            master=self._fileViewsContainer.contentFrame,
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

    def addFileViews(
        self,
        files: Iterable[Path]
    ) -> None:
        for file in files:
            self.addFileView(file)

    def updateFileView(
        self,
        file: Path
    ) -> None:
        fileView = self._getFileView(file)
        if fileView is not None:
            fileView.updateFileView(file)

    def removeFileView(
        self,
        file: Path
    ) -> None:
        self._selectedFileViews.pop(file, None)
        fileView = self._fileViews.pop(file, None)
        if fileView is not None:
            fileView.destroy()

    def removeFileViews(
        self,
        files: Iterable[Path]
    ) -> None:
        for file in files:
            self.removeFileView(file)

    def updateFileViews(
        self,
        files: Iterable[Path]
    ) -> None:

        # Remove views for files that no longer exist.
        for file in list(self._fileViews.keys()):
            if file not in files:
                self.removeFileView(file)

        # Add or update conversion views.
        for file in files:
            fileView = self._getFileView(file)
            if fileView is None:
                self.addFileView(file)
            else:
                fileView.updateFileView(file)

    def clearFileViews(self) -> None:
        for fileView in self._fileViews.values():
            fileView.destroy()
        self._fileViews.clear()
        self._selectedFileViews.clear()
