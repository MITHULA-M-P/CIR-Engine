"""
Extractor: thin orchestration over readers. Its only job is "call every
reader, collect every Observation, never let one reader's failure stop the
others." The actual extraction logic lives in each reader.
"""
import logging
from typing import List
from src.readers.source_reader import SourceReader
from src.models.observation import Observation

logger = logging.getLogger(__name__)


def extract_all(readers: List[SourceReader]) -> List[Observation]:
    all_obs: List[Observation] = []
    for reader in readers:
        try:
            obs = reader.read()
            logger.info(f"Extractor: {reader.source_name} produced {len(obs)} observations")
            all_obs.extend(obs)
        except Exception as e:
            # Readers are contracted not to raise, but this is a last-resort
            # guard so one misbehaving reader can never take down the run.
            logger.warning(f"Extractor: reader '{getattr(reader, 'source_name', '?')}' raised unexpectedly ({e}), skipping")
    return all_obs
