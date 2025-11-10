"""
State models for LangGraph multi-agent orchestration.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from lit2chem.models.entities import (
    ChemicalEntity,
    DiseaseEntity,
    GeneEntity,
    ProteinEntity,
    Relationship,
)
from lit2chem.models.graph import GraphNode, GraphRelationship


class AgentStatus(str, Enum):
    """Status of an agent in the pipeline."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class AgentType(str, Enum):
    """Types of agents in the pipeline."""

    SUPERVISOR = "supervisor"
    DOCUMENT_INGESTION = "document_ingestion"
    CHEMICAL_EXTRACTION = "chemical_extraction"
    BIOLOGICAL_EXTRACTION = "biological_extraction"
    ENTITY_LINKING = "entity_linking"
    GRAPH_CONSTRUCTION = "graph_construction"


class AgentResult(BaseModel):
    """Result from an agent execution."""

    agent_type: AgentType = Field(..., description="Type of agent")
    status: AgentStatus = Field(..., description="Execution status")

    # Timing
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None

    # Results
    output: Dict[str, Any] = Field(default_factory=dict, description="Agent output")
    error: Optional[str] = Field(None, description="Error message if failed")
    warnings: List[str] = Field(default_factory=list, description="Warning messages")

    # Metrics
    metrics: Dict[str, Any] = Field(
        default_factory=dict,
        description="Performance metrics"
    )


class ParsedDocument(BaseModel):
    """Parsed document from Docling."""

    document_id: str = Field(..., description="Unique document identifier")
    file_path: str = Field(..., description="Original file path")
    file_type: str = Field(..., description="File type (PDF, HTML, etc.)")

    # Document content
    title: Optional[str] = Field(None, description="Document title")
    authors: List[str] = Field(default_factory=list, description="Authors")
    abstract: Optional[str] = Field(None, description="Abstract")
    full_text: str = Field(..., description="Full extracted text")

    # Document metadata
    doi: Optional[str] = None
    pmid: Optional[str] = None
    pmcid: Optional[str] = None
    journal: Optional[str] = None
    publication_year: Optional[int] = None

    # Processing metadata
    parsed_at: datetime = Field(default_factory=datetime.utcnow)
    parser: str = Field("docling", description="Parser used")
    num_pages: Optional[int] = None
    num_sections: Optional[int] = None

    # Chunked text for processing
    chunks: List[str] = Field(default_factory=list, description="Text chunks for processing")

    metadata: Dict[str, Any] = Field(default_factory=dict)


class LinkedEntity(BaseModel):
    """Entity with external database links."""

    entity_id: str = Field(..., description="Internal entity ID")
    entity_type: str = Field(..., description="Type of entity")
    entity_name: str = Field(..., description="Entity name")

    # External links
    external_ids: Dict[str, str] = Field(
        default_factory=dict,
        description="External database IDs (e.g., {'chembl': 'CHEMBL25', 'pubchem': '2244'})"
    )

    # Linking metadata
    linking_confidence: float = Field(..., ge=0.0, le=1.0)
    linking_source: str = Field(..., description="Database used for linking")
    linked_at: datetime = Field(default_factory=datetime.utcnow)

    # Retrieved data from external DBs
    retrieved_data: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional data retrieved from external databases"
    )


class PipelineState(BaseModel):
    """
    Central state for the LangGraph pipeline.
    This state is shared across all agents and contains the complete pipeline data.
    """

    # Pipeline metadata
    pipeline_id: str = Field(..., description="Unique pipeline execution ID")
    started_at: datetime = Field(default_factory=datetime.utcnow)
    current_agent: Optional[AgentType] = Field(None, description="Currently executing agent")

    # Input
    input_file: str = Field(..., description="Input file path")
    config: Dict[str, Any] = Field(default_factory=dict, description="Pipeline configuration")

    # Document processing state
    parsed_document: Optional[ParsedDocument] = Field(None, description="Parsed document")

    # Entity extraction state
    extracted_chemicals: List[ChemicalEntity] = Field(default_factory=list)
    extracted_proteins: List[ProteinEntity] = Field(default_factory=list)
    extracted_genes: List[GeneEntity] = Field(default_factory=list)
    extracted_diseases: List[DiseaseEntity] = Field(default_factory=list)
    extracted_relationships: List[Relationship] = Field(default_factory=list)

    # Entity linking state
    linked_entities: List[LinkedEntity] = Field(default_factory=list)

    # Graph construction state
    graph_nodes: List[GraphNode] = Field(default_factory=list)
    graph_relationships: List[GraphRelationship] = Field(default_factory=list)
    graph_created: bool = Field(False, description="Whether graph has been created in Neo4j")

    # Agent results
    agent_results: Dict[str, AgentResult] = Field(
        default_factory=dict,
        description="Results from each agent execution"
    )

    # Errors and warnings
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

    # Overall status
    pipeline_status: AgentStatus = Field(AgentStatus.PENDING, description="Overall pipeline status")
    completed_at: Optional[datetime] = None

    def add_agent_result(self, result: AgentResult) -> None:
        """Add an agent result to the state."""
        self.agent_results[result.agent_type.value] = result

    def get_agent_result(self, agent_type: AgentType) -> Optional[AgentResult]:
        """Get result for a specific agent."""
        return self.agent_results.get(agent_type.value)

    def mark_agent_started(self, agent_type: AgentType) -> None:
        """Mark an agent as started."""
        self.current_agent = agent_type
        result = AgentResult(
            agent_type=agent_type,
            status=AgentStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        self.add_agent_result(result)

    def mark_agent_completed(
        self,
        agent_type: AgentType,
        output: Dict[str, Any],
        metrics: Optional[Dict[str, Any]] = None
    ) -> None:
        """Mark an agent as completed."""
        result = self.get_agent_result(agent_type)
        if result:
            result.status = AgentStatus.COMPLETED
            result.completed_at = datetime.utcnow()
            result.output = output
            result.metrics = metrics or {}
            if result.started_at:
                result.duration_seconds = (
                    result.completed_at - result.started_at
                ).total_seconds()

    def mark_agent_failed(self, agent_type: AgentType, error: str) -> None:
        """Mark an agent as failed."""
        result = self.get_agent_result(agent_type)
        if result:
            result.status = AgentStatus.FAILED
            result.completed_at = datetime.utcnow()
            result.error = error

        self.errors.append(f"{agent_type.value}: {error}")
        self.pipeline_status = AgentStatus.FAILED

    @property
    def total_entities(self) -> int:
        """Total number of extracted entities."""
        return (
            len(self.extracted_chemicals)
            + len(self.extracted_proteins)
            + len(self.extracted_genes)
            + len(self.extracted_diseases)
        )

    @property
    def total_graph_elements(self) -> int:
        """Total number of graph nodes and relationships."""
        return len(self.graph_nodes) + len(self.graph_relationships)

    class Config:
        arbitrary_types_allowed = True


class SupervisorDecision(BaseModel):
    """Decision made by the supervisor agent."""

    next_agent: Optional[AgentType] = Field(None, description="Next agent to execute")
    should_continue: bool = Field(True, description="Whether to continue pipeline")
    reason: str = Field(..., description="Reason for the decision")
    modifications: Dict[str, Any] = Field(
        default_factory=dict,
        description="Any state modifications to make"
    )
