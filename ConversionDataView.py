
import Types

import tkinter as tk
from tkinter import ttk

class ConversionDataView(ttk.LabelFrame):

    conversionData: Types.ConversionData
    inputFilePathTitleLabel: ttk.Label
    inputFilePathLabel: ttk.Label
    outputFilePathTitleLabel: ttk.Label
    outputFilePathLabel: ttk.Label

    def __init__(
        self,
        master,
        conversionData: Types.ConversionData,
        **kwargs
    ) -> None:

        super().__init__(
            master,
            **kwargs
        )

        self.conversionData = conversionData

        # Set label frame title to the input filename.
        self.configure(text=conversionData.inputFilePath.name)

        self.inputFilePathTitleLabel = ttk.Label(
            master=self,
            text="Input file path:"
        )
        self.inputFilePathTitleLabel.pack(
            anchor=tk.W,
            padx=10,
            pady=(10, 2)
        )

        self.inputFilePathLabel = ttk.Label(
            master=self,
            text=str(conversionData.inputFilePath),
            wraplength=500
        )
        self.inputFilePathLabel.pack(
            anchor=tk.W,
            padx=10,
            pady=(0, 10)
        )

        # Output file path.
        self.outputFilePathTitleLabel = ttk.Label(
            master=self,
            text="Output file path:"
        )
        self.outputFilePathTitleLabel.pack(
            anchor=tk.W,
            padx=10,
            pady=(0, 2)
        )

        self.outputFilePathLabel = ttk.Label(
            master=self,
            text=str(conversionData.outputFilePath),
            wraplength=500
        )
        self.outputFilePathLabel.pack(
            anchor=tk.W,
            padx=10,
            pady=(0, 10)
        )

    def updateConversionData(
        self,
        newConversionData: Types.ConversionData
    ) -> None:

        if newConversionData == self.conversionData:
            return

        self.conversionData = newConversionData

        # Update label frame title.
        self.configure(text=newConversionData.inputFilePath.name)

        # Update input file path.
        self.inputFilePathLabel.configure(text=str(newConversionData.inputFilePath))

        # Update output file path.
        self.outputFilePathLabel.configure(text=str(newConversionData.outputFilePath))
