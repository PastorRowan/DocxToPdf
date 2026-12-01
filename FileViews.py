
from FileView import FileView

import tkinter as tk
from tkinter import ttk
from pathlib import Path
import threading
import copy
from collections.abc import Sequence

class FileViews(ttk.Frame):

    type FileViewsDict = dict[
        Path,
        FileView
    ]

    fileViews: FileViewsDict
    fileViewsContainer: ttk.Frame

    def __init__(
        self,
        master: tk.Misc
    ) -> None:
        super().__init__(
            master=master
        )

        self.fileViews = {}

        self.fileViewsContainer = ttk.Frame(
            master=self
        )
        self.fileViewsContainer.pack(
            fill="both",
            expand=False
        )

    def _getFileViews(self) -> FileViewsDict:
        return self.fileViews

    def getFileViews(self) -> FileViewsDict:
        return copy.deepcopy(self.fileViews)

    def getFilePaths(self) -> tuple[ Path, ... ]:
        return tuple(self._getFileViews().keys())

    def addFileView(
        self,
        file: Path
    ) -> FileView:

        fileView = FileView(
            master=self.fileViewsContainer,
            file=file
        )

        fileView.pack(
            fill="x",
            padx=5,
            pady=3
        )

        self.fileViews[file] = fileView

        return fileView

    def addFileViews(
        self,
        files: Sequence[Path]
    ) -> None:
        for file in files:
            self.addFileView(file)

    def updateFileView(
        self,
        file: Path
    ) -> None:
        fileView = self.fileViews.get(file)
        if fileView is not None:
            fileView.updateFileView(file)

    def removeFileView(
        self,
        file: Path
    ) -> None:
        fileView = self.fileViews.pop(
            file,
            None
        )
        if fileView is not None:
            fileView.destroy()

    def updateFileViews(
        self,
        files: Sequence[Path]
    ) -> None:

        # Remove views for files that no longer exist.
        for file in list(self.fileViews.keys()):
            if file not in files:
                self.removeFileView(file)

        # Add or update conversion views.
        for file in files:
            fileView = self.fileViews.get(file)
            if fileView is None:
                self.addFileView(file)
            else:
                fileView.updateFileView(file)

    def clearFileViews(self) -> None:
        for fileView in self.fileViews.values():
            fileView.destroy()
        self.fileViews.clear()
