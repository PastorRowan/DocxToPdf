
from ScrollableFrame import ScrollableFrame
from ConversionDataViews import ConversionDataViews
from ConversionDataQueue import ConversionDataQueue
import Types
from LibreOfficeManager import (
    libreOfficeManager,
    LibreOfficeManager
)
from FileViews import FileViews
import utils

import tkinter as tk
from tkinter import ttk
import tkinter.font as tkFont
from tkinter import filedialog
from tkinter import messagebox
from tkinter import simpledialog
from pathlib import Path
import threading
from enum import Enum

from pprint import pprint

def main() -> None:

    coversionDataQueue: ConversionDataQueue = ConversionDataQueue()

    root: tk.Tk = tk.Tk()
    root.minsize(
        width=640,
        height=480
    )

    default_font: tkFont.Font = tkFont.nametofont("TkDefaultFont")
    default_font.configure(
        family="Segoe UI",
        size=10
    )

    text_font: tkFont.Font = tkFont.nametofont("TkTextFont")
    text_font.configure(
        family="Segoe UI",
        size=10
    )

    applicationFrame: ScrollableFrame = ScrollableFrame(
        master=root
    )

    contentFrame: ttk.Frame = applicationFrame.contentFrame

    titleLabel: ttk.Label = ttk.Label(
        master=contentFrame,
        text="DocxToPdf"
    )
    titleLabel.pack(
        anchor="center",
        fill="x"
    )

    convertToComboBox: ttk.Combobox = ttk.Combobox(
        master=contentFrame,
        values=Types.ConversionData.OUTPUT_FILE_TYPE_STRS,
        state="readonly"
    )
    convertToComboBox.set(Types.ConversionData.DEFAULT_OUTPUT_FILE_TYPE)
    convertToComboBox.pack()

    inputFilesViews: FileViews = FileViews(
        master=contentFrame,
        text="Input DOCX files"
    )

    def selectDocxFiles() -> None:
        print("Select files clicked!")
        filePaths = filedialog.askopenfilenames(
            title="Select DOCX files",
            filetypes=[("Word documents", "*.docx")]
        )
        if not filePaths:
            return
        validPaths: list[Path] = []
        invalidPathStrs: list[str] = []
        for filePath in filePaths:
            path = Path(filePath)
            if (
                path.exists() and
                path.is_file() and
                path.suffix.lower() == ".docx"
            ):
                validPaths.append(path)
            else:
                invalidPathStrs.append(str(path))

        if len(invalidPathStrs) >= 1:
            invalidPathsStr: str = "\n".join(invalidPathStrs)
            messagebox.showerror(
                title="Invalid files selected",
                message=f"These files are invalid:\n{invalidPathsStr}",
                icon="error"
            )

        print("Successfully selected files:")
        pprint(validPaths)
        inputFilesViews.addFileViews(validPaths)

    addDocxFilesButton: ttk.Button = ttk.Button(
        master=contentFrame,
        text="Add DOCX files",
        command=selectDocxFiles
    )
    addDocxFilesButton.pack()

    def removeAllSelectedInputFiles() -> None:
        if inputFilesViews.getSelectedFilesCount() >= 1:
            inputFilesViews.removeSelectedFileViews()
        else:
            messagebox.showerror(
                title="No input files selected",
                message="Please select input files before attempting to remove them.",
                icon="error"
            )

    removeAllSelectedInputFilesButton: ttk.Button = ttk.Button(
        master=contentFrame,
        text="Remove all selected input files",
        command=removeAllSelectedInputFiles
    )
    removeAllSelectedInputFilesButton.pack()

    inputFilesViews.pack()

    class OutputLocationOptions(Enum):
        SAVE_PDF_FILES_NEXT_TO_DOCX_FILES = "Save PDF files next to their DOCX files"
        SAVE_PDF_FILES_IN_SELECTED_DIRECTORY = "Save PDF files in a selected directory"

    DEFAULT_OUTPUT_LOCATION_OPTION: OutputLocationOptions = OutputLocationOptions.SAVE_PDF_FILES_NEXT_TO_DOCX_FILES

    _selectedOutputLocationOption: tk.StringVar = tk.StringVar(
        master=contentFrame,
        value=DEFAULT_OUTPUT_LOCATION_OPTION.value
    )

    def getSelectedOutputLocationOption() -> OutputLocationOptions:
        return OutputLocationOptions(_selectedOutputLocationOption.get())

    savePdfFilesNextToDocxFilesRadioButton: ttk.Radiobutton = ttk.Radiobutton(
        master=contentFrame,
        text=OutputLocationOptions.SAVE_PDF_FILES_NEXT_TO_DOCX_FILES.value,
        variable=_selectedOutputLocationOption,
        value=OutputLocationOptions.SAVE_PDF_FILES_NEXT_TO_DOCX_FILES.value
    )
    savePdfFilesNextToDocxFilesRadioButton.pack()

    savePdfFilesInSelectedDirectoryRadioButton: ttk.Radiobutton = ttk.Radiobutton(
        master=contentFrame,
        text=OutputLocationOptions.SAVE_PDF_FILES_IN_SELECTED_DIRECTORY.value,
        variable=_selectedOutputLocationOption,
        value=OutputLocationOptions.SAVE_PDF_FILES_IN_SELECTED_DIRECTORY.value
    )
    savePdfFilesInSelectedDirectoryRadioButton.pack()

    def convertFiles(
        files: tuple[ Path, ... ]
    ) -> None:

        if not files:
            messagebox.showerror(
                title="No input files selected",
                message="Please select input files before conversion",
                icon="error"
            )
            return

        selectedOutputLocationOption = getSelectedOutputLocationOption()

        outputDirectoryPath: Path | None = None

        match selectedOutputLocationOption:
            case OutputLocationOptions.SAVE_PDF_FILES_NEXT_TO_DOCX_FILES:
                pass
            case OutputLocationOptions.SAVE_PDF_FILES_IN_SELECTED_DIRECTORY:
                firstInputFilePath = files[0]
                initialDirectory = (
                    firstInputFilePath.parent
                    if all(
                        path.parent == firstInputFilePath.parent
                        for path in files
                    )
                    else None
                )
                outputDirectoryStr = filedialog.askdirectory(
                    initialdir=initialDirectory
                )
                if not outputDirectoryStr:
                    return
                outputDirectoryPath = Path(outputDirectoryStr)
            case _:
                raise ValueError(f"Invalid output location option: '{selectedOutputLocationOption.value}'")

        conversionDatas: list[Types.ConversionData] = []

        reservedOutputPaths: set[Path] = set()

        for inputFilePath in files:

            outputFilePath: Path

            if outputDirectoryPath is None:
                outputFilePath = inputFilePath.with_suffix(".pdf")
            else:
                outputFilePath = outputDirectoryPath / inputFilePath.with_suffix(".pdf").name

            if outputFilePath in reservedOutputPaths:
                outputFileName: str = outputFilePath.name
                duplicateFileDialogResult = simpledialog.SimpleDialog(
                    master=root,
                    title="Duplicate Output Filename",
                    text=(
                        f"Another conversion is already using this filename:\n\n"
                        f"{outputFileName}\n\n"
                        f"Would you like to generate a unique filename?"
                    ),
                    buttons=[
                        "Generate unique filename",
                        "Reject this conversion",
                        "Cancel all conversions"
                    ],
                    default=0,
                    cancel=2
                ).go()

                if duplicateFileDialogResult == 0:
                    outputFilePath = utils.getUniquePath(
                        path=outputFilePath,
                        reservedPaths=reservedOutputPaths
                    )
                elif duplicateFileDialogResult == 1:
                    continue
                elif duplicateFileDialogResult == 2:
                    # User cancelled
                    messagebox.showerror(
                        title="Cancelled conversions",
                        message="Conversion cancelled",
                        icon="error"
                    )
                    return
                else:
                    raise ValueError(f"Invalid duplicate filename dialogue result '{duplicateFileDialogResult}'")

            reservedOutputPaths.add(outputFilePath)

            if outputFilePath.exists():
                fileAlreadyExistsDialogResult = simpledialog.SimpleDialog(
                    master=root,
                    title="File Already Exists",
                    text=f"The following file already exists:\n\n{outputFilePath}",
                    buttons=[
                        "Overwrite",
                        "Reject this conversion",
                        "Cancel all conversions"
                    ],
                    default=2,
                    cancel=2
                ).go()
                if fileAlreadyExistsDialogResult == 0:
                    # Overwrite existing PDF
                    pass
                elif fileAlreadyExistsDialogResult == 1:
                    # Reject/skip conversion
                    continue
                elif fileAlreadyExistsDialogResult == 2:
                    # User cancelled
                    messagebox.showerror(
                        title="Cancelled conversions",
                        message="Conversion cancelled",
                        icon="error"
                    )
                    return
                else:
                    raise ValueError(f"File already exists dialogue result is invalid '{fileAlreadyExistsDialogResult}'")

            conversionDatas.append(
                Types.ConversionData(
                    inputFilePath=inputFilePath,
                    outputFilePath=outputFilePath
                )
            )

        coversionDataQueue.addConversionDatas(conversionDatas)

    def convertAllInputFilePaths() -> None:
        inputFilePaths = inputFilesViews.getFilePaths()
        convertFiles(inputFilePaths)

    convertAllInputPathsButton: ttk.Button = ttk.Button(
        master=contentFrame,
        text="Convert all",
        command=convertAllInputFilePaths
    )
    convertAllInputPathsButton.pack()

    def convertAllSelectedInputPaths() -> None:
        selectedInputFilePaths = inputFilesViews.getSelectedFilePaths()
        convertFiles(selectedInputFilePaths)

    convertAllSelectedInputPathsButton: ttk.Button = ttk.Button(
        master=contentFrame,
        text="Convert all selected",
        command=convertAllSelectedInputPaths
    )
    convertAllSelectedInputPathsButton.pack()

    conversionDataViews: ConversionDataViews = ConversionDataViews(
        master=contentFrame
    )
    conversionDataViews.pack()

    def updateConversionDataViews() -> None:
        conversionDatasTuple = coversionDataQueue.getConversionDatasTuple()
        conversionDataViews.updateConversionDataViews(conversionDatasTuple)
        root.after(
            ms=1500,
            func=updateConversionDataViews
        )

    root.after(
        ms=0,
        func=updateConversionDataViews
    )

    updatingLibreOfficeLabel: ttk.Label = ttk.Label(
        master=root,
        text="Updating LibreOffice..."
    )
    updatingLibreOfficeLabel.pack()

    updatingLibreOfficeCurrentStageLabel: ttk.Label = ttk.Label(
        master=root,
        text=" "
    )
    updatingLibreOfficeCurrentStageLabel.pack()

    updatingLibreOfficeStageProgressBar: ttk.Progressbar = ttk.Progressbar(
        master=root,
        orient="horizontal",
        mode="determinate",
        maximum=LibreOfficeManager.UpdateProgressReport.Stage.totalSteps(),
        value=0
    )
    updatingLibreOfficeStageProgressBar.pack()

    updatingLibreOfficeProgressInStageLabel: ttk.Label = ttk.Label(
        master=root,
        text="Progress in stage:"
    )
    updatingLibreOfficeProgressInStageLabel.pack()

    updatingLibreOfficeProgressInStageProgressBar: ttk.Progressbar = ttk.Progressbar(
        master=root,
        orient="horizontal",
        mode="determinate",
        maximum=100,
        value=0
    )
    updatingLibreOfficeProgressInStageProgressBar.pack()

    def updateUpdatingLibreOfficeUI(
        updateProgressReport: LibreOfficeManager.UpdateProgressReport
    ) -> None:

        stage = updateProgressReport.currentStage

        updatingLibreOfficeCurrentStageLabel.configure(text=stage.toString())

        updatingLibreOfficeStageProgressBar.configure(value=stage.toStepNumber())

        progress = max(0, min(100, updateProgressReport.progressInStage))

        updatingLibreOfficeProgressInStageProgressBar.configure(value=progress)

    def update() -> None:
        try:
            def updateProgressHook(
                updateProgressReport: LibreOfficeManager.UpdateProgressReport
            ) -> None:
                root.after(
                    ms=0,
                    func=lambda report=updateProgressReport: updateUpdatingLibreOfficeUI(report)
                )
            updateResult = libreOfficeManager.update(
                updateProgressHook=updateProgressHook
            )

            success = (
                updateResult.isPackageUpdateSuccessful and
                updateResult.isCLIWorking and
                updateResult.isServerStarted and
                updateResult.isServerWorking
            )

            if not success:
                raise RuntimeError("LibreOffice did not successfully update or pass its health checks.")

        except Exception as e:
            print("Failed to update libre office:", e)
        finally:
            def onFinished() -> None:
                updatingLibreOfficeLabel.pack_forget()
                updatingLibreOfficeCurrentStageLabel.pack_forget()
                updatingLibreOfficeStageProgressBar.pack_forget()
                updatingLibreOfficeProgressInStageLabel.pack_forget()
                updatingLibreOfficeProgressInStageProgressBar.pack_forget()

                applicationFrame.pack(
                    fill="both",
                    expand=True
                )

            root.after(
                ms=0,
                func=onFinished
            )

    t = threading.Thread(
        target=update
    )
    t.start()

    root.mainloop()

if __name__ == "__main__":
    main()
