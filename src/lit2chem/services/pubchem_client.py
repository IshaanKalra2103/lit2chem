"""
PubChem API client for entity linking.
Links chemical entities to PubChem database.
"""

import asyncio
import logging
from typing import Dict, List, Optional

import pubchempy as pcp
from tenacity import retry, stop_after_attempt, wait_exponential

from lit2chem.config import Settings

logger = logging.getLogger(__name__)


class PubChemClient:
    """Client for PubChem API."""

    def __init__(self, settings: Settings):
        """Initialize PubChem client.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.rate_limit_delay = 1.0 / settings.pubchem_rate_limit
        logger.info("PubChem client initialized")

    async def _rate_limit(self):
        """Apply rate limiting."""
        await asyncio.sleep(self.rate_limit_delay)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def search_by_name(self, name: str) -> Optional[Dict]:
        """Search PubChem by chemical name.

        Args:
            name: Chemical name

        Returns:
            PubChem compound data or None
        """
        try:
            logger.debug(f"Searching PubChem for: {name}")

            await self._rate_limit()

            # PubChemPy is synchronous, run in executor
            compounds = await asyncio.to_thread(
                pcp.get_compounds,
                name,
                'name'
            )

            if compounds:
                compound = compounds[0]
                return {
                    "pubchem_cid": str(compound.cid),
                    "iupac_name": compound.iupac_name,
                    "molecular_formula": compound.molecular_formula,
                    "molecular_weight": compound.molecular_weight,
                    "canonical_smiles": compound.canonical_smiles,
                    "isomeric_smiles": compound.isomeric_smiles,
                    "inchi": compound.inchi,
                    "inchi_key": compound.inchikey,
                    "synonyms": await self._get_synonyms(compound.cid),
                }

            return None

        except Exception as e:
            logger.warning(f"Error searching PubChem for '{name}': {e}")
            return None

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def search_by_smiles(self, smiles: str) -> Optional[Dict]:
        """Search PubChem by SMILES.

        Args:
            smiles: SMILES string

        Returns:
            PubChem compound data or None
        """
        try:
            logger.debug(f"Searching PubChem by SMILES: {smiles}")

            await self._rate_limit()

            compounds = await asyncio.to_thread(
                pcp.get_compounds,
                smiles,
                'smiles'
            )

            if compounds:
                compound = compounds[0]
                return {
                    "pubchem_cid": str(compound.cid),
                    "iupac_name": compound.iupac_name,
                    "molecular_formula": compound.molecular_formula,
                    "molecular_weight": compound.molecular_weight,
                    "canonical_smiles": compound.canonical_smiles,
                    "similarity": 1.0,  # Exact match
                }

            return None

        except Exception as e:
            logger.warning(f"Error searching PubChem by SMILES: {e}")
            return None

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def search_by_inchi(self, inchi: str) -> Optional[Dict]:
        """Search PubChem by InChI.

        Args:
            inchi: InChI string

        Returns:
            PubChem compound data or None
        """
        try:
            logger.debug(f"Searching PubChem by InChI")

            await self._rate_limit()

            compounds = await asyncio.to_thread(
                pcp.get_compounds,
                inchi,
                'inchi'
            )

            if compounds:
                compound = compounds[0]
                return {
                    "pubchem_cid": str(compound.cid),
                    "iupac_name": compound.iupac_name,
                    "molecular_formula": compound.molecular_formula,
                    "molecular_weight": compound.molecular_weight,
                    "canonical_smiles": compound.canonical_smiles,
                }

            return None

        except Exception as e:
            logger.warning(f"Error searching PubChem by InChI: {e}")
            return None

    async def get_compound_details(self, cid: str) -> Optional[Dict]:
        """Get detailed information about a compound.

        Args:
            cid: PubChem Compound ID

        Returns:
            Detailed compound data
        """
        try:
            logger.debug(f"Fetching PubChem details for CID: {cid}")

            await self._rate_limit()

            compound = await asyncio.to_thread(
                pcp.Compound.from_cid,
                int(cid)
            )

            if compound:
                return {
                    "pubchem_cid": str(compound.cid),
                    "iupac_name": compound.iupac_name,
                    "molecular_formula": compound.molecular_formula,
                    "molecular_weight": compound.molecular_weight,
                    "canonical_smiles": compound.canonical_smiles,
                    "isomeric_smiles": compound.isomeric_smiles,
                    "inchi": compound.inchi,
                    "inchi_key": compound.inchikey,
                    "xlogp": compound.xlogp,
                    "exact_mass": compound.exact_mass,
                    "charge": compound.charge,
                    "synonyms": await self._get_synonyms(compound.cid),
                }

            return None

        except Exception as e:
            logger.warning(f"Error fetching PubChem details for CID '{cid}': {e}")
            return None

    async def _get_synonyms(self, cid: int, max_synonyms: int = 10) -> List[str]:
        """Get synonyms for a compound.

        Args:
            cid: PubChem Compound ID
            max_synonyms: Maximum number of synonyms to return

        Returns:
            List of synonyms
        """
        try:
            await self._rate_limit()

            synonyms = await asyncio.to_thread(
                pcp.get_synonyms,
                cid
            )

            if synonyms and len(synonyms) > 0:
                return synonyms[0].get('Synonym', [])[:max_synonyms]

            return []

        except Exception as e:
            logger.debug(f"Could not fetch synonyms for CID {cid}: {e}")
            return []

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
            await self._rate_limit()

        return results
