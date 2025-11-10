# Lit2Chem-GraphRAG v2

Multi-agent literature to knowledge graph pipeline integrating **Docling**, **ChemDataExtractor**, and **LangExtract** for entity linking across **ChEMBL**, **PubChem**, and **UniProt**. Constructs a **Neo4j** knowledge graph with chemical-biological relationships using **LangGraph** orchestration.

## Overview

Lit2Chem-GraphRAG v2 is an intelligent pipeline that transforms scientific literature into structured knowledge graphs. It leverages cutting-edge document processing, chemical and biological entity extraction, and multi-agent orchestration to build comprehensive chemical-biological relationship networks.

### Key Features

- **Multi-Format Document Processing**: PDF, HTML, DOCX, XML parsing via Docling
- **Specialized Entity Extraction**:
  - Chemical entities: ChemDataExtractor v2
  - Biological entities: LangExtract with LLMs
- **Cross-Database Entity Linking**: ChEMBL, PubChem, UniProt integration
- **Graph-Based Knowledge Representation**: Neo4j knowledge graphs with rich relationships
- **Multi-Agent Architecture**: LangGraph orchestration for scalable, modular workflows
- **Source Provenance**: Full traceability from graph entities back to source documents

## Architecture

```mermaid
graph TB
    A[Document Input<br/>PDF/HTML/XML/DOCX] --> B[Document Ingestion Agent<br/>Docling]
    B --> C[State: Parsed Documents]
    C --> D[Chemical Extraction Agent<br/>ChemDataExtractor]
    C --> E[Biological Extraction Agent<br/>LangExtract + LLM]
    D --> F[State: Extracted Entities]
    E --> F
    F --> G[Entity Linking Agent<br/>ChEMBL/PubChem/UniProt]
    G --> H[State: Linked Entities]
    H --> I[Graph Construction Agent<br/>Neo4j GraphRAG]
    I --> J[Neo4j Knowledge Graph]

    K[Supervisor Agent<br/>LangGraph] -.coordinates.-> B
    K -.coordinates.-> D
    K -.coordinates.-> E
    K -.coordinates.-> G
    K -.coordinates.-> I

    style K fill:#f9f,stroke:#333,stroke-width:2px
    style J fill:#9f9,stroke:#333,stroke-width:2px
```

### Multi-Agent System

The pipeline employs six specialized agents orchestrated by LangGraph:

1. **Supervisor Agent**: Coordinates workflow, manages state, handles errors
2. **Document Ingestion Agent**: Parses documents using Docling
3. **Chemical Entity Extraction Agent**: Extracts chemicals with ChemDataExtractor
4. **Biological Entity Extraction Agent**: Extracts proteins/genes with LangExtract
5. **Entity Linking Agent**: Links entities to external databases
6. **Graph Construction Agent**: Builds Neo4j knowledge graph

## Installation

### Prerequisites

- Python 3.9-3.11
- Docker & Docker Compose (for Neo4j)
- Anthropic API key (for LLM-powered extraction)

### Setup

1. **Clone the repository**:
```bash
git clone https://github.com/IshaanKalra2103/lit2chem.git
cd lit2chem
```

2. **Create a virtual environment**:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -e ".[dev]"
```

4. **Set up environment variables**:
```bash
cp .env.example .env
# Edit .env with your API keys
```

5. **Start Neo4j database**:
```bash
docker-compose up -d
```

6. **Verify installation**:
```bash
lit2chem --help
```

## Quick Start

### Process a Single Document

```python
from lit2chem import Lit2ChemPipeline, Settings

# Initialize pipeline
settings = Settings()
pipeline = Lit2ChemPipeline(settings)

# Process a document
result = await pipeline.process_document(
    file_path="path/to/paper.pdf",
    extract_chemicals=True,
    extract_biologicals=True,
    link_entities=True,
    build_graph=True
)

print(f"Extracted {len(result.chemicals)} chemicals")
print(f"Extracted {len(result.proteins)} proteins")
print(f"Created {result.graph_stats.nodes} graph nodes")
```

### Batch Processing

```python
from lit2chem import Lit2ChemPipeline
from pathlib import Path

pipeline = Lit2ChemPipeline()

# Process multiple documents
documents = list(Path("data/raw").glob("*.pdf"))
results = await pipeline.process_batch(
    documents,
    max_concurrent=5,
    save_intermediate=True
)
```

### Query the Knowledge Graph

```python
from lit2chem.services import Neo4jService

neo4j = Neo4jService()

# Find chemical-protein interactions
query = """
MATCH (c:Chemical)-[r:INTERACTS_WITH]->(p:Protein)
WHERE c.name CONTAINS 'aspirin'
RETURN c.name, r.interaction_type, p.name, r.confidence
LIMIT 10
"""

results = neo4j.query(query)
for record in results:
    print(f"{record['c.name']} {record['r.interaction_type']} {record['p.name']}")
```

## Project Structure

```
lit2chem/
├── src/lit2chem/
│   ├── agents/          # Multi-agent implementations
│   │   ├── supervisor.py
│   │   ├── document_ingestion.py
│   │   ├── chemical_extraction.py
│   │   ├── biological_extraction.py
│   │   ├── entity_linking.py
│   │   └── graph_construction.py
│   ├── models/          # Pydantic models & schemas
│   │   ├── entities.py
│   │   ├── graph.py
│   │   └── state.py
│   ├── pipelines/       # Main pipeline orchestration
│   │   └── lit2chem_pipeline.py
│   ├── services/        # External service integrations
│   │   ├── neo4j_service.py
│   │   ├── chembl_client.py
│   │   ├── pubchem_client.py
│   │   └── uniprot_client.py
│   ├── config/          # Configuration management
│   │   └── settings.py
│   ├── utils/           # Utility functions
│   └── cli.py           # Command-line interface
├── tests/               # Test suite
├── examples/            # Example scripts
├── notebooks/           # Jupyter notebooks
├── docker/              # Docker configurations
├── data/                # Data storage
└── docs/                # Documentation
```

## Configuration

Edit `.env` file or set environment variables:

```bash
# LLM Configuration
ANTHROPIC_API_KEY=your_api_key_here

# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# Entity Linking (optional - uses public APIs)
CHEMBL_BASE_URL=https://www.ebi.ac.uk/chembl/api/data
PUBCHEM_BASE_URL=https://pubchem.ncbi.nlm.nih.gov/rest/pug
UNIPROT_BASE_URL=https://rest.uniprot.org

# Pipeline Settings
MAX_CONCURRENT_AGENTS=5
ENABLE_CACHING=true
CACHE_DIR=.cache
LOG_LEVEL=INFO
```

## Usage Examples

See the `examples/` directory and `notebooks/` for detailed examples:

- `examples/process_single_paper.py` - Process a single research paper
- `examples/batch_processing.py` - Batch process multiple documents
- `examples/custom_workflow.py` - Build custom agent workflows
- `notebooks/01_getting_started.ipynb` - Interactive tutorial
- `notebooks/02_entity_extraction.ipynb` - Entity extraction deep dive
- `notebooks/03_graph_analysis.ipynb` - Knowledge graph analysis

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src/lit2chem --cov-report=html

# Run specific test file
pytest tests/unit/test_agents.py
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code
ruff check src/ tests/

# Type checking
mypy src/
```

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Citation

If you use Lit2Chem-GraphRAG in your research, please cite:

```bibtex
@software{lit2chem_graphrag,
  author = {Kalra, Ishaan},
  title = {Lit2Chem-GraphRAG: Multi-Agent Literature to Knowledge Graph Pipeline},
  year = {2025},
  url = {https://github.com/IshaanKalra2103/lit2chem}
}
```

## Acknowledgments

- **Docling**: IBM Research's document processing toolkit
- **ChemDataExtractor**: Chemical information extraction from Cambridge Molecular Engineering
- **LangExtract**: Google's structured information extraction library
- **Neo4j**: Graph database and GraphRAG package
- **LangGraph**: Multi-agent orchestration framework
- **ChEMBL, PubChem, UniProt**: Chemical and biological databases

## Support

- **Issues**: [GitHub Issues](https://github.com/IshaanKalra2103/lit2chem/issues)
- **Discussions**: [GitHub Discussions](https://github.com/IshaanKalra2103/lit2chem/discussions)

---

Built with ❤️ by [Ishaan Kalra](https://github.com/IshaanKalra2103)
