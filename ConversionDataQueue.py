
import Types
import LibreOfficeManager
from LibreOfficeManager import libreOfficeManager
from collections.abc import Iterable

import threading
import time
import os
import copy

class ConversionDataQueue:

    _conversionDatas: Types.ConversionDatas
    _conversionDatasRLock: threading.RLock
    _condition: threading.Condition
    _worker: threading.Thread

    def __init__(self) -> None:
        self._conversionDatas: Types.ConversionDatas = {}
        self._conversionDatasRLock: threading.RLock = threading.RLock()
        self._condition = threading.Condition(self._conversionDatasRLock)
        self._worker: threading.Thread = threading.Thread(
            target=self._conversionWorker,
            daemon=True
        )
        self._worker.start()

    def _getConversionDatas(self) -> Types.ConversionDatas:
        return self._conversionDatas

    def getConversionDatas(self) -> Types.ConversionDatas:
        with self._conversionDatasRLock:
            return copy.deepcopy(self._getConversionDatas())

    def _getConversionDatasTuple(self) -> tuple[ Types.ConversionData, ... ]:
        return tuple(self._conversionDatas.values())

    def getConversionDatasTuple(self) -> tuple[ Types.ConversionData, ... ]:
        with self._conversionDatasRLock:
            return self._getConversionDatasTuple()

    def _getConversionDataById(
        self,
        conversionId: Types.ConversionData.Id
    ) -> Types.ConversionData | None:
        return self._conversionDatas.get(conversionId)

    def getConversionDataById(
        self,
        conversionId: Types.ConversionData.Id
    ) -> Types.ConversionData | None:
        try:
            with self._conversionDatasRLock:
                return copy.deepcopy(self._getConversionDataById(conversionId))
        except Exception as e:
            print(f"Failed to get conversion data with id '{conversionId}': ", e)
            return None

    def _getNextConversionData(self) -> Types.ConversionData | None:
        return next(iter(self._conversionDatas.values()), None)

    def getNextConversionData(self) -> Types.ConversionData | None:
        try:
            with self._conversionDatasRLock:
                return copy.deepcopy(self._getNextConversionData())
        except Exception as e:
            print(f"Failed to get next conversion data", e)
            return None

    def _addConversionData(
        self,
        conversionData: Types.ConversionData,
        notifyConversionDataWorker: bool = True
    ) -> bool:
        if conversionData.id in self._conversionDatas:
            return False
        self._conversionDatas[conversionData.id] = conversionData
        if notifyConversionDataWorker:
            self._condition.notify()
        return True

    def addConversionData(
        self,
        conversionData: Types.ConversionData
    ) -> bool:
        try:
            with self._conversionDatasRLock:
                return self._addConversionData(conversionData)
        except Exception as e:
            print(f"Failed to add conversion data to queue: ", e)
            return False

    def _addConversionDatas(
        self,
        conversionDatas: Iterable[Types.ConversionData],
        notifyConversionDataWorker: bool = True
    ) -> None:
        for conversionData in conversionDatas:
            self._addConversionData(
                conversionData=conversionData,
                notifyConversionDataWorker=False
            )
        if notifyConversionDataWorker:
            self._condition.notify()

    def addConversionDatas(
        self,
        conversionDatas: Iterable[Types.ConversionData]
    ) -> None:
        with self._conversionDatasRLock:
            self._addConversionDatas(conversionDatas)

    def _removeConversionDataById(
        self,
        conversionDataId: Types.ConversionData.Id
    ) -> bool:
        conversionData: Types.ConversionData | None = self._getConversionDataById(conversionDataId)
        if conversionData is not None:
            return self._conversionDatas.pop(
                conversionDataId,
                None
            ) is not None
        return False

    def removeConversionDataById(
        self,
        conversionDataId: Types.ConversionData.Id
    ) -> bool:
        try:
            with self._conversionDatasRLock:
                return self._removeConversionDataById(conversionDataId)
        except Exception as e:
            print(f"Failed to remove conversion with id '{conversionDataId}' from queue: ", e)
            return False

    def _conversionWorker(self) -> None:

        while True:

            with self._condition:
                while not self._conversionDatas:
                    self._condition.wait()

            conversionData: Types.ConversionData | None = None

            try:

                conversionData = self.getNextConversionData()

                if conversionData is None:
                    raise Exception("conversion data is None because queue is empty")

                if not conversionData.isValid():
                    raise Exception("conversion data is invalid")

                conversionRequest=LibreOfficeManager.Types.ConversionRequest(
                    id=str(conversionData.id),
                    inputDocxFilePath=conversionData.inputFilePath,
                    outputFilePath=conversionData.outputFilePath
                )

                conversionResponse = libreOfficeManager.convert(
                    conversionRequest=conversionRequest
                )

                if not conversionResponse.success:
                    raise RuntimeError(
                        "Failed to convert file:\n"
                        f"id: '{conversionResponse.id}'\n"
                        f"input DOCX file path: '{conversionResponse.inputDocxFilePath}'\n"
                        f"output file path: '{conversionResponse.outputFilePath}'"
                    )

            except Exception as e:
                print("Failed to convert file: ", e)
            finally:
                if conversionData is not None:
                    self.removeConversionDataById(conversionData.id)

conversionDataQueue = ConversionDataQueue()
