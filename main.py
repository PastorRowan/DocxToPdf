
from ScrollableFrame import ScrollableFrame
import Types
import LibreOfficeManager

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

    updatingLibreOfficeLabel: ttk.Label = ttk.Label(
        master=root,
        text="Updating LibreOffice..."
    )
    updatingLibreOfficeProgressBar: ttk.Progressbar = ttk.Progressbar(
        master=root,
        orient="horizontal",
        mode="determinate",
        maximum=100,
        value=0
    )
    updatingLibreOfficeLabel.pack()

    def updateLibreOffice() -> None:
        try:
            def updateLibreOfficeProgressHook(
                
            ):

            success: bool = LibreOfficeManager.updateLibreOffice()
            if not success:
                raise Exception("Libre office did not successfully update")
        except Exception as e:
            print("Failed to update libre office:", e)
        finally:
            def onFinished() -> None:
                updatingLibreOfficeLabel.pack_forget()
                applicationFrame.pack(
                    fill="both",
                    expand=True
                )
            root.after(0, onFinished)

    t = threading.Thread(
        target=updateLibreOffice
    )
    t.start()

    root.mainloop()

if __name__ == "__main__":
    main()
