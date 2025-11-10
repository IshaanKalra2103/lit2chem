"""
Chemical Entity Extraction Agent using ChemDataExtractor v2.
Extracts chemical entities, properties, and relationships from scientific text.
"""

import hashlib
import logging
from datetime import datetime
from typing import List

from chemdataextractor import Document as ChemDocument
from chemdataextractor.nlp.tokenize import ChemWordTokenizer

from lit2chem.config import Settings
from lit2chem.models.entities import ChemicalEntity, ConfidenceScore
from lit2chem.models.state import ParsedDocument

logger = logging.getLogger(__name__)


class ChemicalExtractionAgent:
    """Agent responsible for extracting chemical entities using ChemDataExtractor."""

    def __init__(self, settings: Settings):
        """Initialize the Chemical Extraction Agent.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.tokenizer = ChemWordTokenizer()
        logger.info("ChemicalExtractionAgent initialized")

    def extract_chemicals(self, parsed_doc: ParsedDocument) -> List[ChemicalEntity]:
        """Extract chemical entities from a parsed document.

        Args:
            parsed_doc: Parsed document from document ingestion agent

        Returns:
            List of extracted chemical entities
        """
        logger.info(f"Extracting chemicals from document: {parsed_doc.document_id}")

        try:
            # Create ChemDataExtractor document
            chem_doc = ChemDocument(parsed_doc.full_text)

            # Extract chemical entities
            chemicals = []
            seen_entities = set()  # Deduplication

            # Extract chemical mentions (compounds)
            for chem_mention in chem_doc.cems:
                # Extract text representation
                chem_text = chem_mention.text

                # Skip if already processed (simple deduplication)
                if chem_text.lower() in seen_entities:
                    continue

                seen_entities.add(chem_text.lower())

                # Try to extract chemical identifiers
                try:
                    # Get chemical records with properties
                    records = chem_mention.records

                    for record in records:
                        chemical = self._create_chemical_entity(
                            chem_text,
                            record,
                            parsed_doc.document_id,
                            source_text=chem_text
                        )

                        if chemical:
                            chemicals.append(chemical)

                except Exception as e:
                    logger.warning(f"Error extracting properties for '{chem_text}': {e}")

                    # Create basic entity even if property extraction fails
                    chemical = self._create_basic_chemical_entity(
                        chem_text,
                        parsed_doc.document_id,
                        source_text=chem_text
                    )
                    chemicals.append(chemical)

            logger.info(
                f"Extracted {len(chemicals)} chemical entities from {parsed_doc.document_id}"
            )

            return chemicals

        except Exception as e:
            logger.error(f"Error in chemical extraction: {e}")
            return []

    def _create_chemical_entity(
        self,
        name: str,
        record,
        document_id: str,
        source_text: str
    ) -> ChemicalEntity:
        """Create a ChemicalEntity from ChemDataExtractor record.

        Args:
            name: Chemical name
            record: ChemDataExtractor record
            document_id: Source document ID
            source_text: Original text

        Returns:
            ChemicalEntity
        """
        # Generate unique ID
        entity_id = self._generate_entity_id(name, document_id)

        # Extract SMILES if available
        smiles = None
        if hasattr(record, "smiles") and record.smiles:
            smiles = record.smiles

        # Extract other identifiers
        inchi = None
        inchi_key = None
        if hasattr(record, "inchi") and record.inchi:
            inchi = record.inchi
        if hasattr(record, "inchikey") and record.inchikey:
            inchi_key = record.inchikey

        # Extract molecular formula
        formula = None
        if hasattr(record, "molecular_formula") and record.molecular_formula:
            formula = record.molecular_formula

        # Extract molecular weight
        mol_weight = None
        if hasattr(record, "molecular_weight") and record.molecular_weight:
            try:
                mol_weight = float(record.molecular_weight)
            except (ValueError, TypeError):
                pass

        # Extract synonyms/names
        synonyms = []
        if hasattr(record, "names") and record.names:
            synonyms = list(record.names)

        # Calculate confidence score based on available data
        confidence_value = self._calculate_confidence(
            has_smiles=smiles is not None,
            has_formula=formula is not None,
            has_identifiers=inchi is not None or inchi_key is not None
        )

        # Extract additional properties
        properties = {}
        if hasattr(record, "melting_points") and record.melting_points:
            properties["melting_points"] = [str(mp) for mp in record.melting_points]
        if hasattr(record, "boiling_points") and record.boiling_points:
            properties["boiling_points"] = [str(bp) for bp in record.boiling_points]

        return ChemicalEntity(
            id=entity_id,
            name=name,
            synonyms=synonyms,
            smiles=smiles,
            inchi=inchi,
            inchi_key=inchi_key,
            molecular_formula=formula,
            molecular_weight=mol_weight,
            confidence=ConfidenceScore(
                value=confidence_value,
                source="ChemDataExtractor"
            ),
            source_text=source_text,
            source_document=document_id,
            properties=properties
        )

    def _create_basic_chemical_entity(
        self,
        name: str,
        document_id: str,
        source_text: str
    ) -> ChemicalEntity:
        """Create a basic ChemicalEntity when detailed extraction fails.

        Args:
            name: Chemical name
            document_id: Source document ID
            source_text: Original text

        Returns:
            ChemicalEntity
        """
        entity_id = self._generate_entity_id(name, document_id)

        return ChemicalEntity(
            id=entity_id,
            name=name,
            synonyms=[],
            confidence=ConfidenceScore(
                value=0.5,  # Lower confidence for basic extraction
                source="ChemDataExtractor-basic"
            ),
            source_text=source_text,
            source_document=document_id,
            properties={}
        )

    def _generate_entity_id(self, name: str, document_id: str) -> str:
        """Generate a unique entity ID.

        Args:
            name: Entity name
            document_id: Document ID

        Returns:
            Unique entity ID
        """
        hash_input = f"{name}_{document_id}"
        hash_digest = hashlib.sha256(hash_input.encode()).hexdigest()[:10]
        return f"chem_{hash_digest}"

    def _calculate_confidence(
        self,
        has_smiles: bool,
        has_formula: bool,
        has_identifiers: bool
    ) -> float:
        """Calculate confidence score based on extracted data.

        Args:
            has_smiles: Whether SMILES is available
            has_formula: Whether molecular formula is available
            has_identifiers: Whether InChI/InChI key is available

        Returns:
            Confidence score between 0 and 1
        """
        confidence = 0.6  # Base confidence

        if has_smiles:
            confidence += 0.2
        if has_formula:
            confidence += 0.1
        if has_identifiers:
            confidence += 0.1

        return min(confidence, 1.0)


async def run_chemical_extraction_agent(
    parsed_doc: ParsedDocument,
    settings: Settings
) -> List[ChemicalEntity]:
    """Run the chemical extraction agent.

    Args:
        parsed_doc: Parsed document
        settings: Application settings

    Returns:
        List of extracted chemical entities
    """
    agent = ChemicalExtractionAgent(settings)
    return agent.extract_chemicals(parsed_doc)
