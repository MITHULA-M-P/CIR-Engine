"""
SourceReader: the interface every source-specific reader implements. The rest
of the pipeline only ever depends on this interface (Dependency Inversion) --
engine code calls reader.read(), never CSVReader-specific or GitHubReader-
specific methods.

Robustness contract: read() must NEVER raise. A missing/corrupt/empty source
returns an empty list of Observations, never crashes the pipeline.
"""
from abc import ABC, abstractmethod
from typing import List
from src.models.observation import Observation


class SourceReader(ABC):
    source_name: str = "unknown"

    @abstractmethod
    def read(self) -> List[Observation]:
        """Return a list of Observations extracted from this source.
        Must catch its own errors and return [] on failure -- never raise."""
        raise NotImplementedError
