"""
Configuration settings for Lit2Chem-GraphRAG v2.
Uses Pydantic Settings for environment-based configuration.
"""

from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Main configuration settings for Lit2Chem-GraphRAG."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # ============================================================================
    # LLM Configuration
    # ============================================================================
    # Google API for LangExtract (required for biological entity extraction)
    google_api_key: str = Field(..., description="Google API key for Gemini")
    gemini_model: str = Field(
        "gemini-2.0-flash-exp",
        description="Gemini model to use for LangExtract"
    )

    # Anthropic API (optional, for additional LLM tasks)
    anthropic_api_key: Optional[str] = Field(None, description="Anthropic API key (optional)")
    openai_api_key: Optional[str] = Field(None, description="OpenAI API key (optional)")

    llm_temperature: float = Field(0.0, ge=0.0, le=2.0)
    llm_max_tokens: int = Field(4096, ge=1, le=100000)

    # ============================================================================
    # Neo4j Configuration
    # ============================================================================
    neo4j_uri: str = Field("bolt://localhost:7687", description="Neo4j connection URI")
    neo4j_user: str = Field("neo4j", description="Neo4j username")
    neo4j_password: str = Field(..., description="Neo4j password")
    neo4j_database: str = Field("neo4j", description="Neo4j database name")

    neo4j_max_connection_lifetime: int = Field(3600, description="Max connection lifetime in seconds")
    neo4j_max_connection_pool_size: int = Field(50, description="Max connection pool size")
    neo4j_connection_timeout: int = Field(30, description="Connection timeout in seconds")

    # ============================================================================
    # External API Configuration
    # ============================================================================
    # ChEMBL
    chembl_base_url: str = Field(
        "https://www.ebi.ac.uk/chembl/api/data",
        description="ChEMBL API base URL"
    )
    chembl_timeout: int = Field(30, description="ChEMBL API timeout")
    chembl_max_retries: int = Field(3, description="Max retries for ChEMBL API")

    # PubChem
    pubchem_base_url: str = Field(
        "https://pubchem.ncbi.nlm.nih.gov/rest/pug",
        description="PubChem API base URL"
    )
    pubchem_timeout: int = Field(30, description="PubChem API timeout")
    pubchem_max_retries: int = Field(3, description="Max retries for PubChem API")
    pubchem_rate_limit: int = Field(5, description="PubChem rate limit (requests/second)")

    # UniProt
    uniprot_base_url: str = Field(
        "https://rest.uniprot.org",
        description="UniProt API base URL"
    )
    uniprot_timeout: int = Field(30, description="UniProt API timeout")
    uniprot_max_retries: int = Field(3, description="Max retries for UniProt API")

    # ============================================================================
    # Pipeline Configuration
    # ============================================================================
    max_concurrent_agents: int = Field(5, ge=1, le=20, description="Max concurrent agent executions")
    agent_timeout: int = Field(300, ge=10, description="Agent timeout in seconds")

    # Entity extraction flags
    enable_chemical_extraction: bool = Field(True, description="Enable chemical extraction")
    enable_biological_extraction: bool = Field(True, description="Enable biological extraction")
    enable_entity_linking: bool = Field(True, description="Enable entity linking")

    # Confidence thresholds
    min_entity_confidence: float = Field(0.7, ge=0.0, le=1.0, description="Minimum entity confidence")
    min_relationship_confidence: float = Field(0.6, ge=0.0, le=1.0, description="Minimum relationship confidence")

    # ============================================================================
    # Caching Configuration
    # ============================================================================
    enable_caching: bool = Field(True, description="Enable caching")
    cache_dir: Path = Field(Path(".cache"), description="Cache directory")
    cache_ttl: int = Field(86400, description="Cache TTL in seconds (24 hours)")

    cache_chembl_responses: bool = Field(True, description="Cache ChEMBL responses")
    cache_pubchem_responses: bool = Field(True, description="Cache PubChem responses")
    cache_uniprot_responses: bool = Field(True, description="Cache UniProt responses")

    # ============================================================================
    # Document Processing Configuration
    # ============================================================================
    docling_ocr_enabled: bool = Field(True, description="Enable Docling OCR")
    docling_table_extraction: bool = Field(True, description="Enable table extraction")
    docling_image_extraction: bool = Field(True, description="Enable image extraction")

    max_chunk_size: int = Field(5000, ge=100, description="Max chunk size in characters")
    chunk_overlap: int = Field(200, ge=0, description="Chunk overlap in characters")

    supported_formats: str = Field("pdf,html,docx,xml,txt", description="Supported file formats")

    # ============================================================================
    # Logging Configuration
    # ============================================================================
    log_level: str = Field("INFO", description="Log level")
    log_format: str = Field("json", description="Log format (json or text)")
    log_file: Path = Field(Path("logs/lit2chem.log"), description="Log file path")
    enable_file_logging: bool = Field(True, description="Enable file logging")
    enable_console_logging: bool = Field(True, description="Enable console logging")

    # ============================================================================
    # Performance & Resource Management
    # ============================================================================
    max_memory_mb: int = Field(4096, ge=512, description="Max memory in MB")

    batch_size: int = Field(10, ge=1, description="Batch processing size")
    max_batch_concurrency: int = Field(3, ge=1, description="Max batch concurrency")

    enable_rate_limiting: bool = Field(True, description="Enable rate limiting")
    default_rate_limit: int = Field(10, ge=1, description="Default rate limit (requests/second)")

    # ============================================================================
    # Feature Flags
    # ============================================================================
    enable_relationship_extraction: bool = Field(True, description="Enable relationship extraction")
    enable_semantic_search: bool = Field(True, description="Enable semantic search")
    enable_graph_embeddings: bool = Field(False, description="Enable graph embeddings (experimental)")

    enable_entity_visualization: bool = Field(True, description="Enable entity visualization")
    export_visualizations: bool = Field(True, description="Export visualizations")

    # ============================================================================
    # Data Storage Configuration
    # ============================================================================
    data_raw_dir: Path = Field(Path("data/raw"), description="Raw data directory")
    data_processed_dir: Path = Field(Path("data/processed"), description="Processed data directory")
    data_graphs_dir: Path = Field(Path("data/graphs"), description="Graphs directory")
    models_dir: Path = Field(Path("models"), description="Models directory")

    export_json: bool = Field(True, description="Export to JSON")
    export_csv: bool = Field(True, description="Export to CSV")
    export_graphml: bool = Field(False, description="Export to GraphML")

    # ============================================================================
    # Development & Debugging
    # ============================================================================
    debug: bool = Field(False, description="Debug mode")

    enable_profiling: bool = Field(False, description="Enable profiling")
    profile_output_dir: Path = Field(Path("profiling"), description="Profiling output directory")

    test_mode: bool = Field(False, description="Test mode")
    mock_external_apis: bool = Field(False, description="Mock external APIs")

    def model_post_init(self, __context) -> None:
        """Create directories if they don't exist."""
        for dir_path in [
            self.cache_dir,
            self.data_raw_dir,
            self.data_processed_dir,
            self.data_graphs_dir,
            self.models_dir,
            self.log_file.parent,
        ]:
            dir_path.mkdir(parents=True, exist_ok=True)

        if self.enable_profiling:
            self.profile_output_dir.mkdir(parents=True, exist_ok=True)

    @property
    def supported_formats_list(self) -> list[str]:
        """Get list of supported file formats."""
        return [fmt.strip() for fmt in self.supported_formats.split(",")]


# Create a global settings instance
def get_settings() -> Settings:
    """Get the global settings instance."""
    return Settings()
