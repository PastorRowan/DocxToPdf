
import Types

import tkinter as tk
from tkinter import ttk
from pathlib import Path

class FileView(ttk.Frame):

    file: Path
    fileNameLabel: ttk.Label
    filePathLabel: ttk.Label

    def __init__(
        self,
        master,
        file: Path,
        **kwargs
    ) -> None:

        super().__init__(
            master,
            **kwargs
        )

        self.file = file

        self.fileNameLabel = ttk.Label(
            master=self,
            text=file.stem
        )
        self.fileNameLabel.pack(
            anchor=tk.W,
            padx=10,
            pady=(10, 2)
        )

        self.filePathLabel = ttk.Label(
            master=self,
            text=str(file),
            wraplength=500
        )
        self.filePathLabel.pack(
            anchor=tk.W,
            padx=10,
            pady=(0, 10)
        )

    def updateFileView(
        self,
        newFile: Path
    ) -> None:

        if newFile == self.file:
            return

        self.file = newFile

        # Update input file path.
        self.fileNameLabel.configure(text=str(newFile.stem))

        # Update output file path.
        self.filePathLabel.configure(text=str(newFile))
