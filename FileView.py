
from collections.abc import Callable

import tkinter as tk
from tkinter import ttk
from pathlib import Path

class FileView(ttk.Frame):

    type OnClickCallback = Callable[[ tk.Event, FileView ], None] | None

    _file: Path
    _fileNameLabel: ttk.Label
    _filePathLabel: ttk.Label
    _onClickCallback: OnClickCallback

    def __init__(
        self,
        master,
        file: Path,
        onClickCallback: OnClickCallback = None,
        **kwargs
    ) -> None:

        super().__init__(
            master,
            **kwargs
        )

        self._file = file

        self._fileNameLabel = ttk.Label(
            master=self,
            text=file.stem
        )
        self._fileNameLabel.pack(
            anchor=tk.W,
            padx=10,
            pady=(10, 2)
        )

        self._filePathLabel = ttk.Label(
            master=self,
            text=str(file),
            wraplength=500
        )
        self._filePathLabel.pack(
            anchor=tk.W,
            padx=10,
            pady=(0, 10)
        )

        self._onClickCallback = onClickCallback
        self.bind("<Button-1>", self._onClick)

    def _onClick(
        self,
        event: tk.Event
    ) -> None:
        print(f"Clicked file: {self._file}")
        if self._onClickCallback is not None:
            self._onClickCallback(event, self)

    def updateFileView(
        self,
        newFile: Path
    ) -> None:

        if newFile == self._file:
            return

        self._file = newFile

        # Update input file path.
        self._fileNameLabel.configure(text=str(newFile.stem))

        # Update output file path.
        self._filePathLabel.configure(text=str(newFile))
