
import Types
from .LibreOfficeManager import libreOfficeManager

import threading
import time
import os
import copy

class ConversionDataQueue:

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

    def _addConversionData(
        self,
        conversionData: Types.ConversionData
    ) -> bool:
        if conversionData.id in self._conversionDatas:
            return False
        self._conversionDatas[conversionData.id] = conversionData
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

            try:

                conversionData: Types.ConversionData | None = None

                with self._conversionDatasRLock:
                    conversionData = copy.deepcopy(next(iter(self._conversionDatas.values()), None))

                if conversionData is None:
                    raise Exception("conversion data is None because queue is empty")

                if not conversionData.isValid():
                    raise Exception("conversion data is invalid")

                if not libreOfficeManager.startConversion(
                        inputFilePath=conversionData.inputFilePath,
                        outputFilePath=conversionData.outputFilePath,
                    ):
                    raise RuntimeError("Failed to convert")

            except Exception as e:
                print("Failed to convert file: ", e)
            finally:
                if conversionData is not None:
                    self.removeConversionDataById(conversionData.id)

conversionDataQueue = ConversionDataQueue()
