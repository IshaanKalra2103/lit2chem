"""
Graph models for Neo4j knowledge graph representation.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class NodeType(str, Enum):
    """Types of nodes in the knowledge graph."""

    CHEMICAL = "Chemical"
    PROTEIN = "Protein"
    GENE = "Gene"
    DISEASE = "Disease"
    PUBLICATION = "Publication"
    ORGANISM = "Organism"
    ASSAY = "Assay"


class RelationshipType(str, Enum):
    """Types of relationships in the knowledge graph."""

    INTERACTS_WITH = "INTERACTS_WITH"
    INHIBITS = "INHIBITS"
    ACTIVATES = "ACTIVATES"
    TARGETS = "TARGETS"
    REGULATES = "REGULATES"
    BINDS_TO = "BINDS_TO"
    ASSOCIATED_WITH = "ASSOCIATED_WITH"
    TREATS = "TREATS"
    CAUSES = "CAUSES"
    CITED_IN = "CITED_IN"
    EXPRESSED_IN = "EXPRESSED_IN"
    ENCODES = "ENCODES"


class GraphNode(BaseModel):
    """Base model for a graph node."""

    id: str = Field(..., description="Unique node identifier")
    node_type: NodeType = Field(..., description="Type of node")
    label: str = Field(..., description="Primary label for the node")
    properties: Dict[str, Any] = Field(default_factory=dict, description="Node properties")

    # Embeddings for semantic search
    embedding: Optional[List[float]] = Field(None, description="Vector embedding")

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    source_documents: List[str] = Field(
        default_factory=list,
        description="List of document IDs that reference this entity"
    )


class ChemicalNode(GraphNode):
    """Chemical node for Neo4j."""

    node_type: NodeType = NodeType.CHEMICAL

    # Required properties
    name: str = Field(..., description="Chemical name")

    # Optional identifiers
    chembl_id: Optional[str] = None
    pubchem_cid: Optional[str] = None
    smiles: Optional[str] = None
    inchi: Optional[str] = None
    inchi_key: Optional[str] = None

    # Additional properties stored in properties dict:
    # - synonyms: List[str]
    # - molecular_weight: float
    # - molecular_formula: str
    # - etc.


class ProteinNode(GraphNode):
    """Protein node for Neo4j."""

    node_type: NodeType = NodeType.PROTEIN

    # Required properties
    name: str = Field(..., description="Protein name")

    # Optional identifiers
    uniprot_id: Optional[str] = None
    gene_symbol: Optional[str] = None

    # Additional properties stored in properties dict:
    # - synonyms: List[str]
    # - organism: str
    # - function: str
    # - etc.


class GeneNode(GraphNode):
    """Gene node for Neo4j."""

    node_type: NodeType = NodeType.GENE

    # Required properties
    symbol: str = Field(..., description="Gene symbol")
    name: str = Field(..., description="Gene name")

    # Optional identifiers
    gene_id: Optional[str] = None
    ensembl_id: Optional[str] = None


class DiseaseNode(GraphNode):
    """Disease node for Neo4j."""

    node_type: NodeType = NodeType.DISEASE

    # Required properties
    name: str = Field(..., description="Disease name")

    # Optional identifiers
    mesh_id: Optional[str] = None
    omim_id: Optional[str] = None


class PublicationNode(GraphNode):
    """Publication node for Neo4j."""

    node_type: NodeType = NodeType.PUBLICATION

    # Publication metadata
    title: str = Field(..., description="Publication title")
    doi: Optional[str] = Field(None, description="DOI")
    pmid: Optional[str] = Field(None, description="PubMed ID")
    pmcid: Optional[str] = Field(None, description="PubMed Central ID")

    authors: List[str] = Field(default_factory=list)
    journal: Optional[str] = None
    publication_year: Optional[int] = None
    abstract: Optional[str] = None

    # File information
    file_path: Optional[str] = Field(None, description="Path to the original document")
    file_type: Optional[str] = Field(None, description="Document type (PDF, HTML, etc.)")


class GraphRelationship(BaseModel):
    """Relationship between two graph nodes."""

    id: str = Field(..., description="Unique relationship identifier")
    relationship_type: RelationshipType = Field(..., description="Type of relationship")

    # Source and target
    source_node_id: str = Field(..., description="Source node ID")
    target_node_id: str = Field(..., description="Target node ID")

    # Relationship properties
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    evidence: str = Field(..., description="Evidence supporting this relationship")

    # Provenance
    source_document: str = Field(..., description="Document ID where relationship was found")
    source_text: Optional[str] = Field(None, description="Original text excerpt")

    # Additional properties
    properties: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional relationship properties"
    )

    created_at: datetime = Field(default_factory=datetime.utcnow)


class KnowledgeGraph(BaseModel):
    """Complete knowledge graph representation."""

    nodes: List[GraphNode] = Field(default_factory=list, description="Graph nodes")
    relationships: List[GraphRelationship] = Field(default_factory=list, description="Graph relationships")

    # Graph metadata
    graph_id: str = Field(..., description="Unique graph identifier")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    source_documents: List[str] = Field(default_factory=list)

    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional graph metadata"
    )

    @property
    def node_count(self) -> int:
        """Total number of nodes."""
        return len(self.nodes)

    @property
    def relationship_count(self) -> int:
        """Total number of relationships."""
        return len(self.relationships)

    @property
    def node_types(self) -> Dict[NodeType, int]:
        """Count of nodes by type."""
        counts: Dict[NodeType, int] = {}
        for node in self.nodes:
            counts[node.node_type] = counts.get(node.node_type, 0) + 1
        return counts

    @property
    def relationship_types(self) -> Dict[RelationshipType, int]:
        """Count of relationships by type."""
        counts: Dict[RelationshipType, int] = {}
        for rel in self.relationships:
            counts[rel.relationship_type] = counts.get(rel.relationship_type, 0) + 1
        return counts


class GraphStatistics(BaseModel):
    """Statistics about the knowledge graph."""

    total_nodes: int = Field(..., description="Total number of nodes")
    total_relationships: int = Field(..., description="Total number of relationships")

    nodes_by_type: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of nodes by type"
    )
    relationships_by_type: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of relationships by type"
    )

    avg_confidence: float = Field(..., description="Average relationship confidence")
    source_documents: int = Field(..., description="Number of source documents")

    created_at: datetime = Field(default_factory=datetime.utcnow)


class CypherQuery(BaseModel):
    """Cypher query for Neo4j."""

    query: str = Field(..., description="Cypher query string")
    parameters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Query parameters"
    )


class QueryResult(BaseModel):
    """Result from a graph query."""

    records: List[Dict[str, Any]] = Field(default_factory=list, description="Query result records")
    summary: Dict[str, Any] = Field(default_factory=dict, description="Query summary statistics")
    execution_time_ms: float = Field(..., description="Query execution time in milliseconds")
