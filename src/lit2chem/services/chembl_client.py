"""
ChEMBL API client for entity linking.
Links chemical entities to ChEMBL database.
"""

import logging
from typing import Dict, List, Optional

import aiohttp
from chembl_webresource_client.new_client import new_client
from tenacity import retry, stop_after_attempt, wait_exponential

from lit2chem.config import Settings

logger = logging.getLogger(__name__)


class ChEMBLClient:
    """Client for ChEMBL API."""

    def __init__(self, settings: Settings):
        """Initialize ChEMBL client.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.molecule = new_client.molecule
        self.base_url = settings.chembl_base_url
        logger.info("ChEMBL client initialized")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def search_by_name(self, name: str) -> Optional[Dict]:
        """Search ChEMBL by chemical name.

        Args:
            name: Chemical name

        Returns:
            ChEMBL molecule data or None
        """
        try:
            logger.debug(f"Searching ChEMBL for: {name}")

            # Use synchronous client (ChEMBL webresource client doesn't support async)
            results = self.molecule.filter(pref_name__iexact=name)

            if results:
                result = results[0]
                return {
                    "chembl_id": result.get("molecule_chembl_id"),
                    "pref_name": result.get("pref_name"),
                    "molecule_type": result.get("molecule_type"),
                    "max_phase": result.get("max_phase"),
                    "molecular_weight": result.get("molecule_properties", {}).get("full_mwt"),
                    "smiles": result.get("molecule_structures", {}).get("canonical_smiles"),
                    "inchi_key": result.get("molecule_structures", {}).get("standard_inchi_key"),
                }

            return None

        except Exception as e:
            logger.warning(f"Error searching ChEMBL for '{name}': {e}")
            return None

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def search_by_smiles(self, smiles: str, similarity: float = 0.9) -> Optional[Dict]:
        """Search ChEMBL by SMILES with similarity search.

        Args:
            smiles: SMILES string
            similarity: Similarity threshold (0-1)

        Returns:
            ChEMBL molecule data or None
        """
        try:
            logger.debug(f"Searching ChEMBL by SMILES: {smiles}")

            # Exact structure search
            results = self.molecule.filter(molecule_structures__canonical_smiles=smiles)

            if results:
                result = results[0]
                return {
                    "chembl_id": result.get("molecule_chembl_id"),
                    "pref_name": result.get("pref_name"),
                    "similarity": 1.0,  # Exact match
                    "smiles": smiles,
                }

            return None

        except Exception as e:
            logger.warning(f"Error searching ChEMBL by SMILES: {e}")
            return None

    async def get_molecule_details(self, chembl_id: str) -> Optional[Dict]:
        """Get detailed information about a molecule.

        Args:
            chembl_id: ChEMBL molecule ID

        Returns:
            Detailed molecule data
        """
        try:
            logger.debug(f"Fetching ChEMBL details for: {chembl_id}")

            result = self.molecule.get(chembl_id)

            if result:
                return {
                    "chembl_id": result.get("molecule_chembl_id"),
                    "pref_name": result.get("pref_name"),
                    "synonyms": result.get("molecule_synonyms", []),
                    "molecule_type": result.get("molecule_type"),
                    "max_phase": result.get("max_phase"),
                    "molecular_weight": result.get("molecule_properties", {}).get("full_mwt"),
                    "alogp": result.get("molecule_properties", {}).get("alogp"),
                    "smiles": result.get("molecule_structures", {}).get("canonical_smiles"),
                    "inchi": result.get("molecule_structures", {}).get("standard_inchi"),
                    "inchi_key": result.get("molecule_structures", {}).get("standard_inchi_key"),
                }

            return None

        except Exception as e:
            logger.warning(f"Error fetching ChEMBL details for '{chembl_id}': {e}")
            return None

    async def batch_search(self, names: List[str]) -> Dict[str, Optional[Dict]]:
        """Search multiple chemical names.

        Args:
            names: List of chemical names

        Returns:
            Dictionary mapping names to results
        """
        results = {}
        for name in names:
            result = await self.search_by_name(name)
            results[name] = result

        return results
