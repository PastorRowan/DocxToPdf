
import tkinter as tk
from tkinter import ttk

class ScrollableFrame(ttk.Frame):

    # Private attributes
    _canvas: tk.Canvas
    _scrollBar: ttk.Scrollbar
    _scrollableFrame: ttk.Frame
    _scrollableFrameWindow: int

    # Public attributes
    contentFrame: ttk.Frame

    def __init__(
        self,
        master=None,
        **kwargs
    ):
        super().__init__(
            master=master,
            **kwargs
        )

        self._canvas: tk.Canvas = tk.Canvas(
            master=self,
            highlightthickness=0
        )

        self._scrollBar: ttk.Scrollbar = ttk.Scrollbar(
            master=self,
            orient="vertical",
            command=self._canvas.yview
        )

        self._canvas.configure(
            yscrollcommand=self._scrollBar.set
        )

        self._canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self._scrollBar.pack(
            side="right",
            fill="y"
        )

        self._scrollableFrame: ttk.Frame = ttk.Frame(
            master=self._canvas
        )

        self._scrollableFrameWindow: int = self._canvas.create_window(
            (0, 0),
            window=self._scrollableFrame,
            anchor="nw"
        )

        self.contentFrame: ttk.Frame = ttk.Frame(
            master=self._scrollableFrame
        )

        self.contentFrame.pack(
            anchor="center",
            padx=20
        )

        self._scrollableFrame.bind(
            "<Configure>",
            self._onScrollableFrameConfigure
        )

        self._canvas.bind(
            "<Configure>",
            self._onCanvasConfigure
        )

        self.bind_all(
            "<MouseWheel>",
            self._onMouseWheel
        )

        # Mouse-wheel scrolling (Linux)
        self.bind_all(
            "<Button-4>",
            lambda event: self._onMouseWheelLinux(-1)
        )

        self.bind_all(
            "<Button-5>",
            lambda event: self._onMouseWheelLinux(1)
        )

    def isAllContentVisible(self) -> bool:
        return self._canvas.yview() == (0.0, 1.0)

    def _onMouseWheel(self, event):
        if self.isAllContentVisible():
            return "break"
        self._canvas.yview_scroll(
            int(-1 * (event.delta / 120)),
            "units"
        )
        return "break"

    def _onMouseWheelLinux(self, direction: int):
        if self.isAllContentVisible():
            return
        self._canvas.yview_scroll(
            direction,
            "units"
        )

    def _onScrollableFrameConfigure(self, event):
        self._canvas.configure(
            scrollregion=self._canvas.bbox("all")
        )

    def _onCanvasConfigure(self, event):
        self._canvas.itemconfigure(
            self._scrollableFrameWindow,
            width=event.width
        )
