"""
Entity models for Lit2Chem-GraphRAG v2.
Defines Pydantic models for chemical and biological entities.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class EntityType(str, Enum):
    """Types of entities that can be extracted."""

    CHEMICAL = "chemical"
    PROTEIN = "protein"
    GENE = "gene"
    DISEASE = "disease"
    ORGANISM = "organism"
    ASSAY = "assay"


class ConfidenceScore(BaseModel):
    """Confidence score for extracted entities and relationships."""

    value: float = Field(..., ge=0.0, le=1.0, description="Confidence score between 0 and 1")
    source: str = Field(..., description="Source of the confidence score (e.g., 'extraction', 'linking')")


class ChemicalEntity(BaseModel):
    """Chemical entity extracted from literature."""

    id: str = Field(..., description="Unique identifier for this chemical entity")
    name: str = Field(..., description="Primary name of the chemical")
    synonyms: List[str] = Field(default_factory=list, description="Alternative names")

    # Chemical identifiers
    smiles: Optional[str] = Field(None, description="SMILES notation")
    inchi: Optional[str] = Field(None, description="InChI identifier")
    inchi_key: Optional[str] = Field(None, description="InChI key")
    iupac_name: Optional[str] = Field(None, description="IUPAC systematic name")

    # External database identifiers
    chembl_id: Optional[str] = Field(None, description="ChEMBL identifier")
    pubchem_cid: Optional[str] = Field(None, description="PubChem compound ID")
    cas_number: Optional[str] = Field(None, description="CAS registry number")

    # Properties
    molecular_weight: Optional[float] = Field(None, description="Molecular weight in g/mol")
    molecular_formula: Optional[str] = Field(None, description="Molecular formula")

    # Metadata
    confidence: ConfidenceScore = Field(..., description="Extraction confidence")
    source_text: str = Field(..., description="Original text where entity was found")
    source_document: str = Field(..., description="Document ID where entity was found")
    extracted_at: datetime = Field(default_factory=datetime.utcnow)

    # Additional properties from extraction
    properties: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional chemical properties (melting point, solubility, etc.)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "id": "chem_001",
                "name": "Aspirin",
                "synonyms": ["Acetylsalicylic acid", "ASA"],
                "smiles": "CC(=O)Oc1ccccc1C(=O)O",
                "chembl_id": "CHEMBL25",
                "pubchem_cid": "2244",
                "molecular_weight": 180.16,
                "molecular_formula": "C9H8O4",
                "confidence": {"value": 0.95, "source": "ChemDataExtractor"},
                "source_text": "aspirin treatment",
                "source_document": "PMC12345"
            }
        }


class ProteinEntity(BaseModel):
    """Protein entity extracted from literature."""

    id: str = Field(..., description="Unique identifier for this protein entity")
    name: str = Field(..., description="Primary name of the protein")
    synonyms: List[str] = Field(default_factory=list, description="Alternative names")

    # Protein identifiers
    uniprot_id: Optional[str] = Field(None, description="UniProt accession")
    gene_symbol: Optional[str] = Field(None, description="Associated gene symbol")
    gene_id: Optional[str] = Field(None, description="Associated gene ID")

    # Protein information
    organism: Optional[str] = Field(None, description="Organism name")
    organism_id: Optional[str] = Field(None, description="NCBI taxonomy ID")
    sequence: Optional[str] = Field(None, description="Amino acid sequence")

    # Functional information
    function: Optional[str] = Field(None, description="Protein function description")
    ec_number: Optional[str] = Field(None, description="Enzyme Commission number")
    protein_family: Optional[str] = Field(None, description="Protein family classification")

    # Metadata
    confidence: ConfidenceScore = Field(..., description="Extraction confidence")
    source_text: str = Field(..., description="Original text where entity was found")
    source_document: str = Field(..., description="Document ID where entity was found")
    extracted_at: datetime = Field(default_factory=datetime.utcnow)

    # Additional properties
    properties: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional protein properties"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "id": "prot_001",
                "name": "Cyclooxygenase-2",
                "synonyms": ["COX-2", "PTGS2", "Prostaglandin G/H synthase 2"],
                "uniprot_id": "P35354",
                "gene_symbol": "PTGS2",
                "organism": "Homo sapiens",
                "organism_id": "9606",
                "ec_number": "1.14.99.1",
                "confidence": {"value": 0.92, "source": "LangExtract"},
                "source_text": "COX-2 inhibition",
                "source_document": "PMC12345"
            }
        }


class GeneEntity(BaseModel):
    """Gene entity extracted from literature."""

    id: str = Field(..., description="Unique identifier for this gene entity")
    symbol: str = Field(..., description="Gene symbol")
    name: str = Field(..., description="Full gene name")
    synonyms: List[str] = Field(default_factory=list, description="Alternative symbols/names")

    # Gene identifiers
    gene_id: Optional[str] = Field(None, description="NCBI Gene ID")
    ensembl_id: Optional[str] = Field(None, description="Ensembl gene ID")

    # Gene information
    organism: Optional[str] = Field(None, description="Organism name")
    organism_id: Optional[str] = Field(None, description="NCBI taxonomy ID")
    chromosome: Optional[str] = Field(None, description="Chromosome location")

    # Metadata
    confidence: ConfidenceScore = Field(..., description="Extraction confidence")
    source_text: str = Field(..., description="Original text where entity was found")
    source_document: str = Field(..., description="Document ID where entity was found")
    extracted_at: datetime = Field(default_factory=datetime.utcnow)

    properties: Dict[str, Any] = Field(default_factory=dict)


class DiseaseEntity(BaseModel):
    """Disease entity extracted from literature."""

    id: str = Field(..., description="Unique identifier for this disease entity")
    name: str = Field(..., description="Disease name")
    synonyms: List[str] = Field(default_factory=list, description="Alternative names")

    # Disease identifiers
    mesh_id: Optional[str] = Field(None, description="MeSH identifier")
    omim_id: Optional[str] = Field(None, description="OMIM identifier")
    disease_ontology_id: Optional[str] = Field(None, description="Disease Ontology ID")

    # Disease information
    category: Optional[str] = Field(None, description="Disease category")
    description: Optional[str] = Field(None, description="Disease description")

    # Metadata
    confidence: ConfidenceScore = Field(..., description="Extraction confidence")
    source_text: str = Field(..., description="Original text where entity was found")
    source_document: str = Field(..., description="Document ID where entity was found")
    extracted_at: datetime = Field(default_factory=datetime.utcnow)

    properties: Dict[str, Any] = Field(default_factory=dict)


class Relationship(BaseModel):
    """Relationship between two entities."""

    id: str = Field(..., description="Unique identifier for this relationship")
    source_entity_id: str = Field(..., description="ID of the source entity")
    source_entity_type: EntityType = Field(..., description="Type of source entity")

    target_entity_id: str = Field(..., description="ID of the target entity")
    target_entity_type: EntityType = Field(..., description="Type of target entity")

    relationship_type: str = Field(..., description="Type of relationship (e.g., 'INTERACTS_WITH', 'TARGETS')")

    # Relationship details
    confidence: ConfidenceScore = Field(..., description="Relationship confidence")
    evidence: str = Field(..., description="Evidence text supporting this relationship")
    source_document: str = Field(..., description="Document ID where relationship was found")

    # Additional context
    context: Optional[str] = Field(None, description="Surrounding context of the relationship")
    interaction_type: Optional[str] = Field(None, description="Specific type of interaction")
    effect: Optional[str] = Field(None, description="Effect of the interaction (e.g., 'inhibits', 'activates')")

    extracted_at: datetime = Field(default_factory=datetime.utcnow)
    properties: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "id": "rel_001",
                "source_entity_id": "chem_001",
                "source_entity_type": "chemical",
                "target_entity_id": "prot_001",
                "target_entity_type": "protein",
                "relationship_type": "INHIBITS",
                "confidence": {"value": 0.89, "source": "extraction"},
                "evidence": "Aspirin inhibits COX-2 activity",
                "source_document": "PMC12345",
                "interaction_type": "enzyme_inhibition",
                "effect": "inhibits"
            }
        }


class ExtractionResult(BaseModel):
    """Complete extraction result from a document."""

    document_id: str = Field(..., description="Document identifier")
    chemicals: List[ChemicalEntity] = Field(default_factory=list)
    proteins: List[ProteinEntity] = Field(default_factory=list)
    genes: List[GeneEntity] = Field(default_factory=list)
    diseases: List[DiseaseEntity] = Field(default_factory=list)
    relationships: List[Relationship] = Field(default_factory=list)

    extraction_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Metadata about the extraction process"
    )
    extracted_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def total_entities(self) -> int:
        """Total number of extracted entities."""
        return len(self.chemicals) + len(self.proteins) + len(self.genes) + len(self.diseases)
