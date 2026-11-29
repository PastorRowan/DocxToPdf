
from ScrollableFrame import ScrollableFrame
from ConversionDataViews import ConversionDataViews
from ConversionDataQueue import ConversionQueue
import Types
from LibreOfficeManager import (
    libreOfficeManager,
    LibreOfficeManager
)

import tkinter as tk
from tkinter import ttk
import tkinter.font as tkFont
from tkinter import filedialog
from pathlib import Path
import threading

from pprint import pprint

def main():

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

    conversionDataViews: ConversionDataViews = ConversionDataViews(
        master=contentFrame
    )

    def selectFiles():
        print("Select files clicked!")
        filePaths = filedialog.askopenfilenames(
            filetypes=[("Word documents", "*.docx")]
        )

        if not filePaths:
            return

        print("Successfully selected files:")
        pprint(filePaths)

        firstFilePath = filePaths[0]
        initialdir: Path | None = None

        if all(filePath == firstFilePath for filePath in filePaths):
            initialdir = Path(firstFilePath).parent

        print("initialdir: ", initialdir)

        outputDirectory = filedialog.askdirectory(
            initialdir=initialdir,
            title="Select output directory",
            mustexist=True
        )

        if not outputDirectory:
            return

        print("Output directory: ", outputDirectory)



    selectFilesButton: ttk.Button = ttk.Button(
        master=contentFrame,
        text="Select files",
        command=selectFiles
    )
    selectFilesButton.pack()

    conversionDataViews.pack()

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
