
from ScrollableFrame import ScrollableFrame
from FileViews import FileViews
import Types
import LibreOfficeManager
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

        validFilePaths: list[Path] = []
        invalidFilePathStrs: list[str] = []
        alreadyAddedFilePathStrs: list[str] = []

        for filePath in filePaths:
            path = Path(filePath)

            if (
                not path.exists() or
                not path.is_file() or
                path.suffix.lower() != ".docx"
            ):
                invalidFilePathStrs.append(str(path))
                continue

            if inputFilesViews.doesFileAlreadyExist(path):
                alreadyAddedFilePathStrs.append(str(path))
                continue

            validFilePaths.append(path)

        if invalidFilePathStrs:
            messagebox.showerror(
                title="Invalid files selected",
                message="These files are invalid:\n" + "\n".join(invalidFilePathStrs),
                icon="error"
            )

        if alreadyAddedFilePathStrs:
            messagebox.showwarning(
                title="Files already selected",
                message="These files have already been added:\n" + "\n".join(alreadyAddedFilePathStrs),
                icon="warning"
            )

        if validFilePaths:
            print("Successfully selected files:")
            pprint(validFilePaths)
            inputFilesViews.addFileViews(validFilePaths)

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

        conversionRequests: list[LibreOfficeManager.Types.ConversionRequest] = []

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

            conversionRequests.append(
                LibreOfficeManager.Types.ConversionRequest(
                    inputDocxFilePath=inputFilePath,
                    outputFilePath=outputFilePath
                )
            )

        if not conversionRequests:
            messagebox.showwarning(
                title="No conversions to perform",
                message="There are no valid conversions in the batch.",
                icon="warning"
            )
            return

        successfulConversions = 0
        failedConversions = 0
        cancelled = False

        for index, conversionRequest in enumerate(conversionRequests, start=1):

            print(f"Converting ({index}/{len(conversionRequests)}): '{conversionRequest.inputDocxFilePath}'")

            try:
                conversionResponse = LibreOfficeManager.libreOfficeManager.convert(
                    conversionRequest=conversionRequest
                )

                if conversionResponse.success:
                    successfulConversions += 1
                    print(
                        f"Successfully converted: "
                        f"{conversionRequest.outputFilePath}"
                    )
                    continue

                failedConversions += 1

                errorMessage = (
                    f"Failed to convert:\n\n"
                    f"Input: {conversionRequest.inputDocxFilePath}\n"
                    f"Output: {conversionRequest.outputFilePath}\n\n"
                    f"Response: {conversionResponse}"
                )

            except Exception as e:
                failedConversions += 1
                errorMessage = (
                    f"An exception occurred while converting:\n\n"
                    f"Input: {conversionRequest.inputDocxFilePath}\n"
                    f"Output: {conversionRequest.outputFilePath}\n\n"
                    f"Error: {e}"
                )

            continueConversions = messagebox.askyesno(
                title="Conversion failed",
                message=(
                    f"{errorMessage}\n\n"
                    f"Would you like to continue with the remaining conversions?"
                ),
                icon="error"
            )

            if not continueConversions:
                cancelled = True
                break

        summary = (
            f"Successful conversions: {successfulConversions}\n"
            f"Failed conversions: {failedConversions}\n"
            f"Remaining conversions: "
            f"{len(conversionRequests) - successfulConversions - failedConversions}"
        )

        if cancelled:
            messagebox.showinfo(
                title="Conversion batch stopped",
                message=summary
            )
        else:
            messagebox.showinfo(
                title="Conversion batch completed",
                message=summary
            )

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
        maximum=LibreOfficeManager.LibreOfficeManager.UpdateProgressReport.Stage.totalSteps(),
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
        updateProgressReport: LibreOfficeManager.LibreOfficeManager.UpdateProgressReport
    ) -> None:

        stage = updateProgressReport.currentStage

        updatingLibreOfficeCurrentStageLabel.configure(text=stage.toString())

        updatingLibreOfficeStageProgressBar.configure(value=stage.toStepNumber())

        progress = max(0, min(100, updateProgressReport.progressInStage))

        updatingLibreOfficeProgressInStageProgressBar.configure(value=progress)

    def update() -> None:
        try:
            def updateProgressHook(
                updateProgressReport: LibreOfficeManager.LibreOfficeManager.UpdateProgressReport
            ) -> None:
                root.after(
                    ms=0,
                    func=lambda report=updateProgressReport: updateUpdatingLibreOfficeUI(report)
                )
            updateResult = LibreOfficeManager.libreOfficeManager.update(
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