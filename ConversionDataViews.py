
import Types
from ConversionDataView import ConversionDataView

import tkinter as tk
from tkinter import ttk
from collections.abc import Sequence

class ConversionDataViews(ttk.Frame):

    conversionDataViews: dict[
        Types.ConversionData.Id,
        ConversionDataView
    ]
    conversionDataViewsContainer: ttk.Frame

    def __init__(
        self,
        master: tk.Misc
    ) -> None:
        super().__init__(
            master=master
        )

        self.conversionDataViews = {}

        self.conversionDataViewsContainer = ttk.Frame(
            master=self
        )
        self.conversionDataViewsContainer.pack(
            fill="both",
            expand=False
        )

    def addConversionDataView(
        self,
        conversionData: Types.ConversionData
    ) -> ConversionDataView:

        conversionDataView = ConversionDataView(
            master=self.conversionDataViewsContainer,
            conversionData=conversionData
        )

        conversionDataView.pack(
            fill="x",
            padx=5,
            pady=3
        )

        self.conversionDataViews[conversionData.id] = conversionDataView

        return conversionDataView

    def updateConversionDataView(
        self,
        conversionData: Types.ConversionData
    ) -> None:
        conversionDataView = self.conversionDataViews.get(conversionData.id)
        if conversionDataView is not None:
            conversionDataView.updateConversionData(conversionData)

    def removeConversionDataViewById(
        self,
        conversionId: Types.ConversionData.Id
    ) -> None:
        conversionDataView = self.conversionDataViews.pop(
            conversionId,
            None
        )
        if conversionDataView is not None:
            conversionDataView.destroy()

    def updateConversionDataViews(
        self,
        conversionDatas: Sequence[Types.ConversionData]
    ) -> None:

        # Remove views for conversions that no longer exist.
        for conversionId in list(self.conversionDataViews.keys()):
            if conversionId not in conversionDatas:
                self.removeConversionDataViewById(conversionId)

        # Add or update conversion views.
        for conversionData in conversionDatas:
            conversionDataId = conversionData.id
            conversionDataView = self.conversionDataViews.get(conversionDataId)
            if conversionDataView is None:
                self.addConversionDataView(conversionData)
            else:
                conversionDataView.updateConversionData(conversionData)

    def clearConversionDataViews(self) -> None:
        for conversionDataView in self.conversionDataViews.values():
            conversionDataView.destroy()
        self.conversionDataViews.clear()
