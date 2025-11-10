# Getting Started with Lit2Chem-GraphRAG v2

This guide will help you set up and run your first literature-to-knowledge-graph pipeline.

## Installation

### 1. Prerequisites

- **Python 3.9-3.11** (Python 3.12+ not yet supported due to ChemDataExtractor)
- **Docker & Docker Compose** (for Neo4j database)
- **API Keys**:
  - Google API key (for Gemini - required for biological entity extraction)
  - Anthropic API key (optional, for additional LLM features)

### 2. Clone and Install

```bash
# Clone the repository
git clone https://github.com/IshaanKalra2103/lit2chem.git
cd lit2chem

# Create virtual environment
python3.10 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"
```

### 3. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your API keys
nano .env  # or use your preferred editor
```

**Required configuration in `.env`**:
```bash
# Google API Key (REQUIRED)
GOOGLE_API_KEY=your-google-api-key-here

# Neo4j Configuration
NEO4J_PASSWORD=your_secure_password_here
```

### 4. Start Neo4j Database

```bash
# Start Neo4j with Docker Compose
docker-compose up -d

# Wait for Neo4j to be ready (check logs)
docker-compose logs -f neo4j

# Once you see "Started.", press Ctrl+C
```

Access Neo4j Browser at http://localhost:7474 (credentials: neo4j / your_secure_password_here)

## Quick Start

### Example 1: Process a Single PDF

Create `example_simple.py`:

```python
import asyncio
from pathlib import Path
from lit2chem.config import get_settings
from lit2chem.agents.document_ingestion import run_document_ingestion_agent
from lit2chem.agents.chemical_extraction import run_chemical_extraction_agent
from lit2chem.agents.biological_extraction import run_biological_extraction_agent

async def main():
    settings = get_settings()

    # Step 1: Parse document
    print("📄 Parsing document...")
    parsed_doc = await run_document_ingestion_agent(
        file_path="data/raw/your_paper.pdf",
        settings=settings
    )
    print(f"✓ Parsed: {parsed_doc.title}")
    print(f"  - {len(parsed_doc.full_text)} characters")
    print(f"  - {len(parsed_doc.chunks)} chunks")

    # Step 2: Extract chemicals
    print("\n🧪 Extracting chemicals...")
    chemicals = await run_chemical_extraction_agent(parsed_doc, settings)
    print(f"✓ Found {len(chemicals)} chemicals")
    for chem in chemicals[:5]:
        print(f"  - {chem.name} (confidence: {chem.confidence.value:.2f})")

    # Step 3: Extract biological entities
    print("\n🧬 Extracting proteins and genes...")
    proteins, genes, relationships = await run_biological_extraction_agent(
        parsed_doc,
        settings
    )
    print(f"✓ Found {len(proteins)} proteins")
    print(f"✓ Found {len(genes)} genes")
    print(f"✓ Found {len(relationships)} relationships")

if __name__ == "__main__":
    asyncio.run(main())
```

Run it:
```bash
python example_simple.py
```

### Example 2: Full Pipeline with Entity Linking

Create `example_full.py`:

```python
import asyncio
from lit2chem.config import get_settings
from lit2chem.agents.document_ingestion import run_document_ingestion_agent
from lit2chem.agents.chemical_extraction import run_chemical_extraction_agent
from lit2chem.agents.biological_extraction import run_biological_extraction_agent
from lit2chem.agents.entity_linking import run_entity_linking_agent

async def main():
    settings = get_settings()

    # Parse and extract
    parsed_doc = await run_document_ingestion_agent(
        "data/raw/your_paper.pdf",
        settings
    )

    chemicals = await run_chemical_extraction_agent(parsed_doc, settings)
    proteins, genes, relationships = await run_biological_extraction_agent(
        parsed_doc,
        settings
    )

    # Link entities to external databases
    print("\n🔗 Linking entities to external databases...")
    linked_entities = await run_entity_linking_agent(
        chemicals=chemicals,
        proteins=proteins,
        genes=genes,
        settings=settings
    )

    # Show linked entities
    for entity in linked_entities[:10]:
        if entity.external_ids:
            print(f"\n{entity.entity_name}:")
            for db, db_id in entity.external_ids.items():
                print(f"  - {db.upper()}: {db_id}")

if __name__ == "__main__":
    asyncio.run(main())
```

## Project Structure

```
lit2chem/
├── src/lit2chem/
│   ├── agents/               # Multi-agent implementations
│   │   ├── document_ingestion.py      # Docling integration
│   │   ├── chemical_extraction.py     # ChemDataExtractor
│   │   ├── biological_extraction.py   # LangExtract + Gemini
│   │   ├── entity_linking.py          # ChEMBL/PubChem/UniProt
│   │   └── graph_construction.py      # Neo4j graph builder
│   ├── models/               # Pydantic models
│   │   ├── entities.py       # Entity models
│   │   ├── graph.py          # Graph models
│   │   └── state.py          # Pipeline state
│   ├── services/             # External API clients
│   │   ├── neo4j_service.py
│   │   ├── chembl_client.py
│   │   ├── pubchem_client.py
│   │   └── uniprot_client.py
│   ├── config/               # Configuration
│   └── pipelines/            # Full pipeline orchestration
├── data/
│   ├── raw/                  # Input documents (PDF, HTML, etc.)
│   ├── processed/            # Intermediate outputs
│   └── graphs/               # Graph exports
├── notebooks/                # Jupyter notebooks
├── tests/                    # Test suite
└── docker/                   # Docker configuration
```

## What Each Agent Does

### 1. Document Ingestion Agent (Docling)
- **Input**: PDF, HTML, DOCX, XML files
- **Output**: Structured text with metadata
- **Features**: OCR, table extraction, metadata extraction

### 2. Chemical Extraction Agent (ChemDataExtractor)
- **Input**: Parsed document text
- **Output**: Chemical entities with SMILES, InChI, properties
- **Features**: Named entity recognition, structure extraction

### 3. Biological Extraction Agent (LangExtract + Gemini)
- **Input**: Parsed document text
- **Output**: Proteins, genes, and relationships
- **Features**: LLM-powered extraction with high accuracy

### 4. Entity Linking Agent
- **Input**: Extracted entities
- **Output**: Entities linked to ChEMBL, PubChem, UniProt
- **Features**: Multi-database linking, confidence scoring

### 5. Graph Construction Agent
- **Input**: Linked entities and relationships
- **Output**: Neo4j knowledge graph
- **Features**: Graph building, relationship mapping, provenance tracking

## Next Steps

1. **Explore Examples**: Check out `examples/` directory for more use cases
2. **Try Notebooks**: Open `notebooks/01_getting_started.ipynb` in JupyterLab
3. **Read the Docs**: See `README.md` for full documentation
4. **Customize**: Modify agents or add new extraction rules
5. **Scale Up**: Process multiple documents in batch

## Troubleshooting

### Neo4j Connection Issues
```bash
# Check if Neo4j is running
docker-compose ps

# Restart Neo4j
docker-compose restart neo4j

# View logs
docker-compose logs neo4j
```

### Memory Issues with Large PDFs
Adjust chunk size in `.env`:
```bash
MAX_CHUNK_SIZE=3000  # Reduce from 5000
```

### API Rate Limits
PubChem has rate limits. Adjust in `.env`:
```bash
PUBCHEM_RATE_LIMIT=3  # Reduce from 5 requests/second
```

### ChemDataExtractor Errors
Some chemical names may not be recognized. This is expected - the agent will create basic entities for unrecognized chemicals.

## Getting Help

- **Issues**: https://github.com/IshaanKalra2103/lit2chem/issues
- **Discussions**: https://github.com/IshaanKalra2103/lit2chem/discussions

## API Key Setup

### Google API Key (Required)
1. Go to https://makersuite.google.com/app/apikey
2. Create a new API key
3. Add to `.env`: `GOOGLE_API_KEY=your-key-here`

### Anthropic API Key (Optional)
1. Go to https://console.anthropic.com/
2. Create an API key
3. Add to `.env`: `ANTHROPIC_API_KEY=sk-ant-...`

## What's Next?

Once you're comfortable with the basics, explore:
- **Multi-agent orchestration** with LangGraph (coming soon)
- **Graph querying** with Cypher
- **Visualization** with Neo4j Bloom
- **Batch processing** for large document collections
