// ============================================================================
// Lit2Chem-GraphRAG v2 - Neo4j Schema Initialization
// ============================================================================
// This script creates constraints, indexes, and initial schema for the
// chemical-biological knowledge graph

// ============================================================================
// Create Constraints (Unique identifiers)
// ============================================================================

// Chemical entities
CREATE CONSTRAINT chemical_id IF NOT EXISTS
FOR (c:Chemical) REQUIRE c.id IS UNIQUE;

CREATE CONSTRAINT chemical_chembl_id IF NOT EXISTS
FOR (c:Chemical) REQUIRE c.chembl_id IS UNIQUE;

CREATE CONSTRAINT chemical_pubchem_cid IF NOT EXISTS
FOR (c:Chemical) REQUIRE c.pubchem_cid IS UNIQUE;

// Protein entities
CREATE CONSTRAINT protein_id IF NOT EXISTS
FOR (p:Protein) REQUIRE p.id IS UNIQUE;

CREATE CONSTRAINT protein_uniprot_id IF NOT EXISTS
FOR (p:Protein) REQUIRE p.uniprot_id IS UNIQUE;

// Gene entities
CREATE CONSTRAINT gene_id IF NOT EXISTS
FOR (g:Gene) REQUIRE g.id IS UNIQUE;

// Disease entities
CREATE CONSTRAINT disease_id IF NOT EXISTS
FOR (d:Disease) REQUIRE d.id IS UNIQUE;

// Publication entities
CREATE CONSTRAINT publication_doi IF NOT EXISTS
FOR (pub:Publication) REQUIRE pub.doi IS UNIQUE;

// ============================================================================
// Create Indexes (For faster queries)
// ============================================================================

// Text search indexes
CREATE INDEX chemical_name_idx IF NOT EXISTS
FOR (c:Chemical) ON (c.name);

CREATE INDEX chemical_smiles_idx IF NOT EXISTS
FOR (c:Chemical) ON (c.smiles);

CREATE INDEX protein_name_idx IF NOT EXISTS
FOR (p:Protein) ON (p.name);

CREATE INDEX gene_symbol_idx IF NOT EXISTS
FOR (g:Gene) ON (g.symbol);

CREATE INDEX disease_name_idx IF NOT EXISTS
FOR (d:Disease) ON (d.name);

CREATE INDEX publication_title_idx IF NOT EXISTS
FOR (pub:Publication) ON (pub.title);

// Confidence score indexes for filtering
CREATE INDEX relationship_confidence_idx IF NOT EXISTS
FOR ()-[r:INTERACTS_WITH]-() ON (r.confidence);

CREATE INDEX relationship_source_idx IF NOT EXISTS
FOR ()-[r]-() ON (r.source);

// ============================================================================
// Create Full-Text Search Indexes
// ============================================================================

// Full-text search for chemicals
CREATE FULLTEXT INDEX chemical_fulltext IF NOT EXISTS
FOR (c:Chemical)
ON EACH [c.name, c.synonyms, c.iupac_name];

// Full-text search for proteins
CREATE FULLTEXT INDEX protein_fulltext IF NOT EXISTS
FOR (p:Protein)
ON EACH [p.name, p.function, p.synonyms];

// Full-text search for publications
CREATE FULLTEXT INDEX publication_fulltext IF NOT EXISTS
FOR (pub:Publication)
ON EACH [pub.title, pub.abstract];

// ============================================================================
// Create Vector Indexes (For semantic search)
// ============================================================================

// Vector index for chemical embeddings
CREATE VECTOR INDEX chemical_embedding_idx IF NOT EXISTS
FOR (c:Chemical) ON (c.embedding)
OPTIONS {indexConfig: {
  `vector.dimensions`: 1536,
  `vector.similarity_function`: 'cosine'
}};

// Vector index for protein embeddings
CREATE VECTOR INDEX protein_embedding_idx IF NOT EXISTS
FOR (p:Protein) ON (p.embedding)
OPTIONS {indexConfig: {
  `vector.dimensions`: 1536,
  `vector.similarity_function`: 'cosine'
}};

// ============================================================================
// Database Metadata
// ============================================================================

// Create a metadata node to track schema version
MERGE (meta:DatabaseMetadata {key: 'lit2chem'})
SET meta.schema_version = '2.0.0',
    meta.created_at = datetime(),
    meta.description = 'Lit2Chem-GraphRAG v2 Knowledge Graph',
    meta.last_updated = datetime();

// Log completion
RETURN 'Lit2Chem-GraphRAG schema initialized successfully' AS status;
