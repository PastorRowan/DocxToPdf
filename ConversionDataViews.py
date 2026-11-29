
import Types
from ConversionDataView import ConversionDataView

import tkinter as tk
from tkinter import ttk

class ConversionDataViews(ttk.Frame):

    def __init__(
        self,
        master: tk.Misc
    ) -> None:
        super().__init__(
            master
        )

        self.conversionDataViews: dict[
            Types.ConversionData.Id,
            ConversionDataView
        ] = {}

        self.conversionsContainer = ttk.Frame(
            master=self
        )
        self.conversionsContainer.pack(
            fill="both",
            expand=True
        )

    def addConversion(
        self,
        conversionData: Types.ConversionData
    ) -> ConversionDataView:

        conversionDataView = ConversionDataView(
            master=self.conversionsContainer,
            conversionData=conversionData
        )

        conversionDataView.pack(
            fill="x",
            padx=5,
            pady=3
        )

        self.conversionDataViews[conversionData.id] = conversionDataView

        return conversionDataView

    def updateConversion(
        self,
        conversionData: Types.ConversionData
    ) -> None:
        conversionDataView = self.conversionDataViews.get(conversionData.id)
        if conversionDataView is not None:
            conversionDataView.updateConversionData(conversionData)

    def removeConversion(
        self,
        conversionId: Types.ConversionData.Id
    ) -> None:

        conversionDataView = self.conversionDataViews.pop(
            conversionId,
            None
        )

        if conversionDataView is not None:
            conversionDataView.destroy()

    def updateConversions(
        self,
        conversionDatas: Types.ConversionDatas
    ) -> None:

        # Remove views for conversions that no longer exist.
        for conversionId in list(self.conversionDataViews.keys()):
            if conversionId not in conversionDatas:
                self.removeConversion(conversionId)

        # Add or update conversion views.
        for conversionId, conversionData in conversionDatas.items():
            conversionDataView = self.conversionDataViews.get(conversionId)
            if conversionDataView is None:
                self.addConversion(conversionData)
            else:
                conversionDataView.updateConversionData(conversionData)

    def clearConversions(self) -> None:
        for conversionDataView in self.conversionDataViews.values():
            conversionDataView.destroy()
        self.conversionDataViews.clear()
