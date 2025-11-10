"""
Entity Linking Agent.
Links extracted entities to external databases (ChEMBL, PubChem, UniProt).
"""

import logging
from typing import Dict, List

from lit2chem.config import Settings
from lit2chem.models.entities import ChemicalEntity, GeneEntity, ProteinEntity
from lit2chem.models.state import LinkedEntity
from lit2chem.services.chembl_client import ChEMBLClient
from lit2chem.services.pubchem_client import PubChemClient
from lit2chem.services.uniprot_client import UniProtClient

logger = logging.getLogger(__name__)


class EntityLinkingAgent:
    """Agent responsible for linking entities to external databases."""

    def __init__(self, settings: Settings):
        """Initialize the Entity Linking Agent.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.chembl_client = ChEMBLClient(settings)
        self.pubchem_client = PubChemClient(settings)
        self.uniprot_client = UniProtClient(settings)

        logger.info("EntityLinkingAgent initialized")

    async def link_chemical(self, chemical: ChemicalEntity) -> LinkedEntity:
        """Link a chemical entity to external databases.

        Args:
            chemical: Chemical entity to link

        Returns:
            LinkedEntity with external database IDs
        """
        logger.debug(f"Linking chemical: {chemical.name}")

        external_ids = {}
        retrieved_data = {}
        confidence = 0.0
        linking_source = "none"

        # Try ChEMBL first
        if not chemical.chembl_id:
            chembl_result = None

            # Try by name
            if chemical.name:
                chembl_result = await self.chembl_client.search_by_name(chemical.name)

            # Try by SMILES if name didn't work
            if not chembl_result and chemical.smiles:
                chembl_result = await self.chembl_client.search_by_smiles(chemical.smiles)

            if chembl_result:
                chembl_id = chembl_result.get("chembl_id")
                if chembl_id:
                    external_ids["chembl"] = chembl_id
                    retrieved_data["chembl"] = chembl_result
                    confidence = 0.9
                    linking_source = "ChEMBL"
                    logger.debug(f"Linked {chemical.name} to ChEMBL: {chembl_id}")

        # Try PubChem
        if not chemical.pubchem_cid:
            pubchem_result = None

            # Try by name
            if chemical.name:
                pubchem_result = await self.pubchem_client.search_by_name(chemical.name)

            # Try by SMILES if name didn't work
            if not pubchem_result and chemical.smiles:
                pubchem_result = await self.pubchem_client.search_by_smiles(chemical.smiles)

            # Try by InChI if SMILES didn't work
            if not pubchem_result and chemical.inchi:
                pubchem_result = await self.pubchem_client.search_by_inchi(chemical.inchi)

            if pubchem_result:
                pubchem_cid = pubchem_result.get("pubchem_cid")
                if pubchem_cid:
                    external_ids["pubchem"] = pubchem_cid
                    retrieved_data["pubchem"] = pubchem_result
                    if confidence < 0.9:
                        confidence = 0.85
                        linking_source = "PubChem"
                    logger.debug(f"Linked {chemical.name} to PubChem: {pubchem_cid}")

        # If we didn't find anything, use lower confidence
        if not external_ids:
            confidence = 0.3
            linking_source = "unlinked"

        return LinkedEntity(
            entity_id=chemical.id,
            entity_type="chemical",
            entity_name=chemical.name,
            external_ids=external_ids,
            linking_confidence=confidence,
            linking_source=linking_source,
            retrieved_data=retrieved_data
        )

    async def link_protein(self, protein: ProteinEntity) -> LinkedEntity:
        """Link a protein entity to UniProt.

        Args:
            protein: Protein entity to link

        Returns:
            LinkedEntity with external database IDs
        """
        logger.debug(f"Linking protein: {protein.name}")

        external_ids = {}
        retrieved_data = {}
        confidence = 0.0
        linking_source = "none"

        # Try UniProt linking
        if not protein.uniprot_id:
            uniprot_result = None

            # Try by gene symbol first (most reliable)
            if protein.gene_symbol:
                uniprot_result = await self.uniprot_client.search_by_gene(
                    protein.gene_symbol,
                    organism=protein.organism
                )

            # Try by protein name if gene didn't work
            if not uniprot_result and protein.name:
                uniprot_result = await self.uniprot_client.search_by_name(
                    protein.name,
                    organism=protein.organism
                )

            if uniprot_result:
                uniprot_id = uniprot_result.get("uniprot_id")
                if uniprot_id:
                    external_ids["uniprot"] = uniprot_id
                    retrieved_data["uniprot"] = uniprot_result
                    confidence = 0.9
                    linking_source = "UniProt"
                    logger.debug(f"Linked {protein.name} to UniProt: {uniprot_id}")

        # If we didn't find anything
        if not external_ids:
            confidence = 0.3
            linking_source = "unlinked"

        return LinkedEntity(
            entity_id=protein.id,
            entity_type="protein",
            entity_name=protein.name,
            external_ids=external_ids,
            linking_confidence=confidence,
            linking_source=linking_source,
            retrieved_data=retrieved_data
        )

    async def link_gene(self, gene: GeneEntity) -> LinkedEntity:
        """Link a gene entity to UniProt.

        Args:
            gene: Gene entity to link

        Returns:
            LinkedEntity with external database IDs
        """
        logger.debug(f"Linking gene: {gene.symbol}")

        external_ids = {}
        retrieved_data = {}
        confidence = 0.0
        linking_source = "none"

        # Try UniProt linking by gene symbol
        uniprot_result = await self.uniprot_client.search_by_gene(
            gene.symbol,
            organism=gene.organism
        )

        if uniprot_result:
            uniprot_id = uniprot_result.get("uniprot_id")
            if uniprot_id:
                external_ids["uniprot"] = uniprot_id
                retrieved_data["uniprot"] = uniprot_result
                confidence = 0.9
                linking_source = "UniProt"
                logger.debug(f"Linked gene {gene.symbol} to UniProt: {uniprot_id}")

        # If we didn't find anything
        if not external_ids:
            confidence = 0.3
            linking_source = "unlinked"

        return LinkedEntity(
            entity_id=gene.id,
            entity_type="gene",
            entity_name=gene.symbol,
            external_ids=external_ids,
            linking_confidence=confidence,
            linking_source=linking_source,
            retrieved_data=retrieved_data
        )

    async def link_entities_batch(
        self,
        chemicals: List[ChemicalEntity],
        proteins: List[ProteinEntity],
        genes: List[GeneEntity]
    ) -> List[LinkedEntity]:
        """Link multiple entities in batch.

        Args:
            chemicals: List of chemical entities
            proteins: List of protein entities
            genes: List of gene entities

        Returns:
            List of linked entities
        """
        logger.info(
            f"Batch linking {len(chemicals)} chemicals, "
            f"{len(proteins)} proteins, {len(genes)} genes"
        )

        linked_entities = []

        # Link chemicals
        for chemical in chemicals:
            linked = await self.link_chemical(chemical)
            linked_entities.append(linked)

        # Link proteins
        for protein in proteins:
            linked = await self.link_protein(protein)
            linked_entities.append(linked)

        # Link genes
        for gene in genes:
            linked = await self.link_gene(gene)
            linked_entities.append(linked)

        # Count successful links
        successful = sum(1 for le in linked_entities if le.external_ids)
        logger.info(
            f"Successfully linked {successful}/{len(linked_entities)} entities "
            f"({successful/len(linked_entities)*100:.1f}%)"
        )

        return linked_entities


async def run_entity_linking_agent(
    chemicals: List[ChemicalEntity],
    proteins: List[ProteinEntity],
    genes: List[GeneEntity],
    settings: Settings
) -> List[LinkedEntity]:
    """Run the entity linking agent.

    Args:
        chemicals: List of chemical entities
        proteins: List of protein entities
        genes: List of gene entities
        settings: Application settings

    Returns:
        List of linked entities
    """
    agent = EntityLinkingAgent(settings)
    return await agent.link_entities_batch(chemicals, proteins, genes)
