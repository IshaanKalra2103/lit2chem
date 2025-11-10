"""
Biological Entity Extraction Agent using LangExtract.
Extracts proteins, genes, and biological entities from scientific text using LLMs.
"""

import hashlib
import logging
from typing import List

import langextract as le
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from lit2chem.config import Settings
from lit2chem.models.entities import (
    ConfidenceScore,
    GeneEntity,
    ProteinEntity,
    Relationship,
)
from lit2chem.models.state import ParsedDocument

logger = logging.getLogger(__name__)


# Schema for LangExtract extraction
class ProteinMention(BaseModel):
    """Schema for protein mentions."""

    name: str = Field(..., description="Protein name")
    synonyms: List[str] = Field(
        default_factory=list,
        description="Alternative names or synonyms"
    )
    gene_symbol: str | None = Field(None, description="Associated gene symbol")
    organism: str | None = Field(None, description="Organism name")
    function: str | None = Field(None, description="Brief function description")


class GeneMention(BaseModel):
    """Schema for gene mentions."""

    symbol: str = Field(..., description="Gene symbol (e.g., BRCA1)")
    name: str = Field(..., description="Full gene name")
    synonyms: List[str] = Field(default_factory=list, description="Alternative symbols")
    organism: str | None = Field(None, description="Organism name")


class ProteinInteraction(BaseModel):
    """Schema for protein-protein or chemical-protein interactions."""

    source_entity: str = Field(..., description="Source entity (chemical or protein name)")
    target_protein: str = Field(..., description="Target protein name")
    interaction_type: str = Field(
        ...,
        description="Type of interaction (e.g., 'inhibits', 'activates', 'binds')"
    )
    evidence: str = Field(..., description="Text evidence for the interaction")


class BiologicalExtractionAgent:
    """Agent responsible for extracting biological entities using LangExtract + LLM."""

    def __init__(self, settings: Settings):
        """Initialize the Biological Extraction Agent.

        Args:
            settings: Application settings
        """
        self.settings = settings

        # Initialize Google Gemini LLM for LangExtract
        self.llm = ChatGoogleGenerativeAI(
            google_api_key=settings.google_api_key,
            model=settings.gemini_model,
            temperature=settings.llm_temperature,
        )

        logger.info("BiologicalExtractionAgent initialized with Google Gemini")

    async def extract_proteins(
        self,
        parsed_doc: ParsedDocument
    ) -> List[ProteinEntity]:
        """Extract protein entities from a parsed document.

        Args:
            parsed_doc: Parsed document from document ingestion agent

        Returns:
            List of extracted protein entities
        """
        logger.info(f"Extracting proteins from document: {parsed_doc.document_id}")

        proteins = []

        try:
            # Process chunks to avoid context length limits
            for i, chunk in enumerate(parsed_doc.chunks[:5]):  # Limit to first 5 chunks for demo
                logger.debug(f"Processing chunk {i+1}/{min(5, len(parsed_doc.chunks))}")

                # Use LangExtract to extract proteins
                protein_mentions = le.extract(
                    source=chunk,
                    schema=ProteinMention,
                    llm=self.llm,
                )

                # Convert to ProteinEntity
                for mention in protein_mentions:
                    protein = self._create_protein_entity(
                        mention,
                        parsed_doc.document_id,
                        chunk[:200]  # First 200 chars as source text
                    )
                    proteins.append(protein)

            # Deduplicate proteins by name
            proteins = self._deduplicate_proteins(proteins)

            logger.info(
                f"Extracted {len(proteins)} protein entities from {parsed_doc.document_id}"
            )

            return proteins

        except Exception as e:
            logger.error(f"Error in protein extraction: {e}")
            return []

    async def extract_genes(
        self,
        parsed_doc: ParsedDocument
    ) -> List[GeneEntity]:
        """Extract gene entities from a parsed document.

        Args:
            parsed_doc: Parsed document from document ingestion agent

        Returns:
            List of extracted gene entities
        """
        logger.info(f"Extracting genes from document: {parsed_doc.document_id}")

        genes = []

        try:
            # Process chunks
            for i, chunk in enumerate(parsed_doc.chunks[:5]):  # Limit to first 5 chunks
                logger.debug(f"Processing chunk {i+1}/{min(5, len(parsed_doc.chunks))}")

                # Use LangExtract to extract genes
                gene_mentions = le.extract(
                    source=chunk,
                    schema=GeneMention,
                    llm=self.llm,
                )

                # Convert to GeneEntity
                for mention in gene_mentions:
                    gene = self._create_gene_entity(
                        mention,
                        parsed_doc.document_id,
                        chunk[:200]
                    )
                    genes.append(gene)

            # Deduplicate genes by symbol
            genes = self._deduplicate_genes(genes)

            logger.info(
                f"Extracted {len(genes)} gene entities from {parsed_doc.document_id}"
            )

            return genes

        except Exception as e:
            logger.error(f"Error in gene extraction: {e}")
            return []

    async def extract_relationships(
        self,
        parsed_doc: ParsedDocument
    ) -> List[Relationship]:
        """Extract biological relationships from a parsed document.

        Args:
            parsed_doc: Parsed document

        Returns:
            List of extracted relationships
        """
        logger.info(f"Extracting relationships from document: {parsed_doc.document_id}")

        relationships = []

        try:
            # Process chunks for relationship extraction
            for i, chunk in enumerate(parsed_doc.chunks[:5]):
                logger.debug(f"Processing chunk {i+1} for relationships")

                # Extract interactions using LangExtract
                interactions = le.extract(
                    source=chunk,
                    schema=ProteinInteraction,
                    llm=self.llm,
                )

                # Convert to Relationship entities
                for interaction in interactions:
                    relationship = self._create_relationship(
                        interaction,
                        parsed_doc.document_id
                    )
                    relationships.append(relationship)

            logger.info(
                f"Extracted {len(relationships)} relationships from {parsed_doc.document_id}"
            )

            return relationships

        except Exception as e:
            logger.error(f"Error in relationship extraction: {e}")
            return []

    def _create_protein_entity(
        self,
        mention: ProteinMention,
        document_id: str,
        source_text: str
    ) -> ProteinEntity:
        """Create a ProteinEntity from LangExtract mention.

        Args:
            mention: Protein mention from LangExtract
            document_id: Source document ID
            source_text: Original text

        Returns:
            ProteinEntity
        """
        entity_id = self._generate_entity_id(mention.name, document_id, "prot")

        return ProteinEntity(
            id=entity_id,
            name=mention.name,
            synonyms=mention.synonyms,
            gene_symbol=mention.gene_symbol,
            organism=mention.organism,
            function=mention.function,
            confidence=ConfidenceScore(
                value=0.85,  # High confidence from LLM extraction
                source="LangExtract"
            ),
            source_text=source_text,
            source_document=document_id,
            properties={}
        )

    def _create_gene_entity(
        self,
        mention: GeneMention,
        document_id: str,
        source_text: str
    ) -> GeneEntity:
        """Create a GeneEntity from LangExtract mention.

        Args:
            mention: Gene mention from LangExtract
            document_id: Source document ID
            source_text: Original text

        Returns:
            GeneEntity
        """
        entity_id = self._generate_entity_id(mention.symbol, document_id, "gene")

        return GeneEntity(
            id=entity_id,
            symbol=mention.symbol,
            name=mention.name,
            synonyms=mention.synonyms,
            organism=mention.organism,
            confidence=ConfidenceScore(
                value=0.85,
                source="LangExtract"
            ),
            source_text=source_text,
            source_document=document_id,
            properties={}
        )

    def _create_relationship(
        self,
        interaction: ProteinInteraction,
        document_id: str
    ) -> Relationship:
        """Create a Relationship from protein interaction.

        Args:
            interaction: Protein interaction from LangExtract
            document_id: Source document ID

        Returns:
            Relationship
        """
        rel_id = self._generate_entity_id(
            f"{interaction.source_entity}_{interaction.target_protein}",
            document_id,
            "rel"
        )

        # Map interaction type to relationship type
        relationship_type = self._map_interaction_type(interaction.interaction_type)

        return Relationship(
            id=rel_id,
            source_entity_id=interaction.source_entity,  # Will be resolved later
            source_entity_type="chemical",  # Assume chemical for now
            target_entity_id=interaction.target_protein,  # Will be resolved later
            target_entity_type="protein",
            relationship_type=relationship_type,
            confidence=ConfidenceScore(
                value=0.80,
                source="LangExtract"
            ),
            evidence=interaction.evidence,
            source_document=document_id,
            interaction_type=interaction.interaction_type,
            effect=interaction.interaction_type,
            properties={}
        )

    def _map_interaction_type(self, interaction_type: str) -> str:
        """Map interaction type to standard relationship type.

        Args:
            interaction_type: Raw interaction type

        Returns:
            Standardized relationship type
        """
        interaction_lower = interaction_type.lower()

        if "inhibit" in interaction_lower:
            return "INHIBITS"
        elif "activate" in interaction_lower or "stimulate" in interaction_lower:
            return "ACTIVATES"
        elif "bind" in interaction_lower:
            return "BINDS_TO"
        elif "target" in interaction_lower:
            return "TARGETS"
        else:
            return "INTERACTS_WITH"

    def _generate_entity_id(self, name: str, document_id: str, prefix: str) -> str:
        """Generate a unique entity ID.

        Args:
            name: Entity name
            document_id: Document ID
            prefix: ID prefix

        Returns:
            Unique entity ID
        """
        hash_input = f"{name}_{document_id}"
        hash_digest = hashlib.sha256(hash_input.encode()).hexdigest()[:10]
        return f"{prefix}_{hash_digest}"

    def _deduplicate_proteins(
        self,
        proteins: List[ProteinEntity]
    ) -> List[ProteinEntity]:
        """Deduplicate proteins by name.

        Args:
            proteins: List of protein entities

        Returns:
            Deduplicated list
        """
        seen = {}
        for protein in proteins:
            key = protein.name.lower()
            if key not in seen:
                seen[key] = protein
            else:
                # Merge synonyms
                existing = seen[key]
                existing.synonyms.extend(protein.synonyms)
                existing.synonyms = list(set(existing.synonyms))

        return list(seen.values())

    def _deduplicate_genes(
        self,
        genes: List[GeneEntity]
    ) -> List[GeneEntity]:
        """Deduplicate genes by symbol.

        Args:
            genes: List of gene entities

        Returns:
            Deduplicated list
        """
        seen = {}
        for gene in genes:
            key = gene.symbol.upper()
            if key not in seen:
                seen[key] = gene
            else:
                # Merge synonyms
                existing = seen[key]
                existing.synonyms.extend(gene.synonyms)
                existing.synonyms = list(set(existing.synonyms))

        return list(seen.values())


async def run_biological_extraction_agent(
    parsed_doc: ParsedDocument,
    settings: Settings
) -> tuple[List[ProteinEntity], List[GeneEntity], List[Relationship]]:
    """Run the biological extraction agent.

    Args:
        parsed_doc: Parsed document
        settings: Application settings

    Returns:
        Tuple of (proteins, genes, relationships)
    """
    agent = BiologicalExtractionAgent(settings)

    proteins = await agent.extract_proteins(parsed_doc)
    genes = await agent.extract_genes(parsed_doc)
    relationships = await agent.extract_relationships(parsed_doc)

    return proteins, genes, relationships
