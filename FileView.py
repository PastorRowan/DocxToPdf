
from collections.abc import Callable
import tkinter as tk
from tkinter import ttk
from pathlib import Path

class FileView(ttk.Frame):

    type File = Path
    type FileNameLabel = ttk.Label
    type FilePathLabel = ttk.Label
    type OnClickCallback = Callable[[ tk.Event, FileView ], None] | None
    type Selected = bool

    _file: File
    _fileNameLabel: FileNameLabel
    _filePathLabel: FilePathLabel
    _onClickCallback: OnClickCallback
    _selected: Selected

    def __init__(
        self,
        master,
        file: File,
        onClickCallback: OnClickCallback = None,
        **kwargs
    ) -> None:

        super().__init__(
            master,
            **kwargs
        )

        self._file = file
        self._onClickCallback = onClickCallback

        self._fileNameLabel = ttk.Label(
            master=self,
            text=file.stem
        )
        self._fileNameLabel.pack(
            anchor=tk.W,
            padx=10,
            pady=(10, 2)
        )
        self._fileNameLabel.bind("<Button-1>", self._onClick)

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
        self._filePathLabel.bind("<Button-1>", self._onClick)

        self._onClickCallback = onClickCallback
        self.bind("<Button-1>", self._onClick)

        self._selected = False

        style = ttk.Style(self)

        # Unselected FileView.
        style.configure(
            "FileView.TFrame",
            background="#FFFFFF"
        )

        style.configure(
            "FileView.Name.TLabel",
            background="#FFFFFF",
            foreground="#202020"
        )

        style.configure(
            "FileView.Path.TLabel",
            background="#FFFFFF",
            foreground="#707070"
        )

        # Selected FileView.
        style.configure(
            "Selected.FileView.TFrame",
            background="#D0D0D0"
        )

        style.configure(
            "Selected.FileView.Name.TLabel",
            background="#D0D0D0",
            foreground="#202020"
        )

        style.configure(
            "Selected.FileView.Path.TLabel",
            background="#D0D0D0",
            foreground="#505050"
        )

        # Apply initial styles.
        self.configure(style="FileView.TFrame")

        self._fileNameLabel.configure(
            style="FileView.Name.TLabel"
        )

        self._filePathLabel.configure(
            style="FileView.Path.TLabel"
        )

    def getFile(self) -> File:
        return self._file

    def _onClick(
        self,
        event: tk.Event
    ) -> None:
        print(f"Clicked file: {self._file}")
        if self._onClickCallback is not None:
            self._onClickCallback(event, self)

    def updateFileView(
        self,
        newFile: File
    ) -> None:

        if newFile == self._file:
            return

        self._file = newFile

        # Update input file path.
        self._fileNameLabel.configure(text=str(newFile.stem))

        # Update output file path.
        self._filePathLabel.configure(text=str(newFile))

    def setSelected(
        self,
        selected: Selected
    ) -> None:

        self._selected = selected

        styleName = (
            "Selected.FileView.TFrame"
            if selected
            else "FileView.TFrame"
        )

        self.configure(style=styleName)

        self._fileNameLabel.configure(style=f"{styleName}.Name.TLabel")

        self._filePathLabel.configure(style=f"{styleName}.Path.TLabel")
