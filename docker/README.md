# Docker Configuration

This directory contains Docker-related configurations for Lit2Chem-GraphRAG v2.

## Neo4j Setup

### Quick Start

```bash
# Start Neo4j database
docker-compose up -d

# View logs
docker-compose logs -f neo4j

# Stop database
docker-compose down

# Stop and remove all data
docker-compose down -v
```

### Accessing Neo4j

- **Neo4j Browser**: http://localhost:7474
- **Bolt Protocol**: bolt://localhost:7687
- **Default Credentials**: neo4j/your_secure_password_here (change in docker-compose.yml)

### With Bloom Visualization (Optional)

```bash
# Start with visualization tools
docker-compose --profile visualization up -d

# Access Bloom at http://localhost:8080
```

### Database Initialization

The `neo4j/init-scripts/` directory contains Cypher scripts that run automatically when the database is first created:

- `01-init-schema.cypher`: Creates constraints, indexes, and schema

### Memory Configuration

Default configuration allocates:
- Heap: 1-2GB
- Page cache: 1GB

To adjust for larger datasets, edit `docker-compose.yml`:

```yaml
environment:
  - NEO4J_server_memory_heap_initial__size=2G
  - NEO4J_server_memory_heap_max__size=4G
  - NEO4J_server_memory_pagecache_size=2G
```

### Data Persistence

Data is persisted in Docker volumes:
- `neo4j_data`: Database files
- `neo4j_logs`: Log files
- `neo4j_import`: Import directory
- `neo4j_plugins`: APOC and GDS plugins

### Troubleshooting

**Container won't start:**
```bash
# Check logs
docker-compose logs neo4j

# Verify ports are available
lsof -i :7474
lsof -i :7687
```

**Reset database:**
```bash
docker-compose down -v
docker-compose up -d
```

**Memory issues:**
```bash
# Increase Docker memory limit in Docker Desktop settings
# Recommended: At least 4GB for Docker
```
