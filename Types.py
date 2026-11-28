
from dataclasses import dataclass, field
from enum import Enum
from typing import ClassVar
import itertools
from pathlib import Path
import os

@dataclass
class ConversionData:

    type InputFilePath = Path
    type OutputFilePath = Path
    type Id = int

    inputFilePath: InputFilePath
    outputFilePath: OutputFilePath

    _id_counter: ClassVar[itertools.count] = itertools.count(start=1)

    id: Id = field(default_factory=lambda: next(ConversionData._id_counter))

    class OutputFileType(Enum):
        PDF = "pdf"
        ODT = "odt"

    DEFAULT_OUTPUT_FILE_TYPE = OutputFileType.PDF.value
    OUTPUT_FILE_TYPES: tuple[ OutputFileType, ... ] = tuple(OutputFileType)
    OUTPUT_FILE_TYPE_STRS: tuple[ str, ...] = tuple(outputFileType.value for outputFileType in OutputFileType)

    def getOutputFileType(self) -> ConversionData.OutputFileType:
        extension = self.outputFilePath.suffix.lstrip(".").lower()
        return ConversionData.OutputFileType(extension)

    def isValid(self) -> bool:

        try:

            inputFilePath = self.inputFilePath
            outputFilePath = self.outputFilePath

            # Validate input file
            if (
                not inputFilePath.is_file() or
                inputFilePath.suffix.lower() != ".docx" or
                not os.access(inputFilePath, os.R_OK) or
                not outputFilePath.parent.is_dir() or
                not os.access(outputFilePath.parent, os.W_OK) or
                outputFilePath.suffix.lstrip(".").lower() not in ConversionData.OUTPUT_FILE_TYPE_STRS
            ):
                return False

            return True

        except Exception as e:
            return False

type ConversionDatas = dict[
    ConversionData.Id,
    ConversionData
]
