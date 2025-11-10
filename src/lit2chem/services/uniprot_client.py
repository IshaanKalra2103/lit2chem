"""
UniProt API client for entity linking.
Links protein entities to UniProt database.
"""

import asyncio
import logging
from typing import Dict, List, Optional

import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential

from lit2chem.config import Settings

logger = logging.getLogger(__name__)


class UniProtClient:
    """Client for UniProt REST API."""

    def __init__(self, settings: Settings):
        """Initialize UniProt client.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.base_url = settings.uniprot_base_url
        self.timeout = aiohttp.ClientTimeout(total=settings.uniprot_timeout)
        logger.info("UniProt client initialized")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def search_by_name(self, protein_name: str, organism: Optional[str] = None) -> Optional[Dict]:
        """Search UniProt by protein name.

        Args:
            protein_name: Protein name
            organism: Organism name (optional, helps with disambiguation)

        Returns:
            UniProt protein data or None
        """
        try:
            logger.debug(f"Searching UniProt for: {protein_name}")

            # Build query
            query = f"protein_name:{protein_name}"
            if organism:
                query += f" AND organism:{organism}"

            url = f"{self.base_url}/uniprotkb/search"
            params = {
                "query": query,
                "format": "json",
                "size": 1,  # Get top result
            }

            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()

                        if data.get("results"):
                            result = data["results"][0]
                            return self._parse_uniprot_entry(result)

            return None

        except Exception as e:
            logger.warning(f"Error searching UniProt for '{protein_name}': {e}")
            return None

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def search_by_gene(self, gene_symbol: str, organism: Optional[str] = None) -> Optional[Dict]:
        """Search UniProt by gene symbol.

        Args:
            gene_symbol: Gene symbol
            organism: Organism name (optional)

        Returns:
            UniProt protein data or None
        """
        try:
            logger.debug(f"Searching UniProt for gene: {gene_symbol}")

            # Build query
            query = f"gene:{gene_symbol}"
            if organism:
                query += f" AND organism:{organism}"

            url = f"{self.base_url}/uniprotkb/search"
            params = {
                "query": query,
                "format": "json",
                "size": 1,
            }

            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()

                        if data.get("results"):
                            result = data["results"][0]
                            return self._parse_uniprot_entry(result)

            return None

        except Exception as e:
            logger.warning(f"Error searching UniProt for gene '{gene_symbol}': {e}")
            return None

    async def get_protein_details(self, uniprot_id: str) -> Optional[Dict]:
        """Get detailed information about a protein.

        Args:
            uniprot_id: UniProt accession ID

        Returns:
            Detailed protein data
        """
        try:
            logger.debug(f"Fetching UniProt details for: {uniprot_id}")

            url = f"{self.base_url}/uniprotkb/{uniprot_id}.json"

            async with aiohttp.ClientSession(timeout=self.timeout) as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_uniprot_entry(data)

            return None

        except Exception as e:
            logger.warning(f"Error fetching UniProt details for '{uniprot_id}': {e}")
            return None

    def _parse_uniprot_entry(self, entry: Dict) -> Dict:
        """Parse a UniProt entry into a standardized format.

        Args:
            entry: Raw UniProt entry

        Returns:
            Parsed protein data
        """
        # Extract primary accession
        uniprot_id = entry.get("primaryAccession")

        # Extract protein name
        protein_name = None
        if "proteinDescription" in entry:
            recommended_name = entry["proteinDescription"].get("recommendedName")
            if recommended_name:
                protein_name = recommended_name.get("fullName", {}).get("value")

        # Extract gene information
        gene_symbol = None
        gene_synonyms = []
        if "genes" in entry and len(entry["genes"]) > 0:
            gene = entry["genes"][0]
            if "geneName" in gene:
                gene_symbol = gene["geneName"].get("value")
            if "synonyms" in gene:
                gene_synonyms = [syn.get("value") for syn in gene["synonyms"]]

        # Extract organism
        organism = None
        organism_id = None
        if "organism" in entry:
            organism = entry["organism"].get("scientificName")
            organism_id = str(entry["organism"].get("taxonId"))

        # Extract function
        function = None
        if "comments" in entry:
            for comment in entry["comments"]:
                if comment.get("commentType") == "FUNCTION":
                    texts = comment.get("texts", [])
                    if texts:
                        function = texts[0].get("value")
                    break

        # Extract sequence
        sequence = None
        if "sequence" in entry:
            sequence = entry["sequence"].get("value")

        # Extract EC number
        ec_number = None
        if "proteinDescription" in entry:
            recommended_name = entry["proteinDescription"].get("recommendedName")
            if recommended_name and "ecNumbers" in recommended_name:
                ec_numbers = recommended_name["ecNumbers"]
                if ec_numbers:
                    ec_number = ec_numbers[0].get("value")

        return {
            "uniprot_id": uniprot_id,
            "protein_name": protein_name,
            "gene_symbol": gene_symbol,
            "gene_synonyms": gene_synonyms,
            "organism": organism,
            "organism_id": organism_id,
            "function": function,
            "sequence": sequence,
            "ec_number": ec_number,
            "sequence_length": entry.get("sequence", {}).get("length"),
        }

    async def batch_search_by_names(self, names: List[str]) -> Dict[str, Optional[Dict]]:
        """Search multiple protein names.

        Args:
            names: List of protein names

        Returns:
            Dictionary mapping names to results
        """
        results = {}
        for name in names:
            result = await self.search_by_name(name)
            results[name] = result
            await asyncio.sleep(0.1)  # Rate limiting

        return results

    async def batch_search_by_genes(self, gene_symbols: List[str]) -> Dict[str, Optional[Dict]]:
        """Search multiple gene symbols.

        Args:
            gene_symbols: List of gene symbols

        Returns:
            Dictionary mapping gene symbols to results
        """
        results = {}
        for gene in gene_symbols:
            result = await self.search_by_gene(gene)
            results[gene] = result
            await asyncio.sleep(0.1)  # Rate limiting

        return results
