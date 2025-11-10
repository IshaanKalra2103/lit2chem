"""
Neo4j database service.
Handles all Neo4j database operations and graph construction.
"""

import logging
from typing import Any, Dict, List, Optional

from neo4j import AsyncGraphDatabase, AsyncSession
from neo4j.exceptions import ServiceUnavailable

from lit2chem.config import Settings
from lit2chem.models.graph import (
    ChemicalNode,
    DiseaseNode,
    GeneNode,
    GraphNode,
    GraphRelationship,
    GraphStatistics,
    ProteinNode,
    PublicationNode,
)

logger = logging.getLogger(__name__)


class Neo4jService:
    """Service for Neo4j database operations."""

    def __init__(self, settings: Settings):
        """Initialize Neo4j service.

        Args:
            settings: Application settings
        """
        self.settings = settings

        self.driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
            max_connection_lifetime=settings.neo4j_max_connection_lifetime,
            max_connection_pool_size=settings.neo4j_max_connection_pool_size,
            connection_timeout=settings.neo4j_connection_timeout,
        )

        logger.info(f"Neo4j service initialized: {settings.neo4j_uri}")

    async def close(self):
        """Close the Neo4j driver connection."""
        await self.driver.close()
        logger.info("Neo4j service closed")

    async def verify_connectivity(self) -> bool:
        """Verify connection to Neo4j database.

        Returns:
            True if connection successful
        """
        try:
            async with self.driver.session(database=self.settings.neo4j_database) as session:
                result = await session.run("RETURN 1 AS test")
                await result.single()
                logger.info("Neo4j connectivity verified")
                return True
        except ServiceUnavailable as e:
            logger.error(f"Neo4j service unavailable: {e}")
            return False
        except Exception as e:
            logger.error(f"Error verifying Neo4j connectivity: {e}")
            return False

    async def create_chemical_node(self, node: ChemicalNode) -> str:
        """Create a chemical node in Neo4j.

        Args:
            node: Chemical node to create

        Returns:
            Created node ID
        """
        query = """
        MERGE (c:Chemical {id: $id})
        SET c.name = $name,
            c.chembl_id = $chembl_id,
            c.pubchem_cid = $pubchem_cid,
            c.smiles = $smiles,
            c.inchi = $inchi,
            c.inchi_key = $inchi_key,
            c.created_at = datetime($created_at),
            c.updated_at = datetime($updated_at),
            c.properties = $properties,
            c.source_documents = $source_documents
        RETURN c.id AS id
        """

        params = {
            "id": node.id,
            "name": node.name,
            "chembl_id": node.chembl_id,
            "pubchem_cid": node.pubchem_cid,
            "smiles": node.smiles,
            "inchi": node.inchi,
            "inchi_key": node.inchi_key,
            "created_at": node.created_at.isoformat(),
            "updated_at": node.updated_at.isoformat(),
            "properties": node.properties,
            "source_documents": node.source_documents,
        }

        async with self.driver.session(database=self.settings.neo4j_database) as session:
            result = await session.run(query, params)
            record = await result.single()
            return record["id"]

    async def create_protein_node(self, node: ProteinNode) -> str:
        """Create a protein node in Neo4j.

        Args:
            node: Protein node to create

        Returns:
            Created node ID
        """
        query = """
        MERGE (p:Protein {id: $id})
        SET p.name = $name,
            p.uniprot_id = $uniprot_id,
            p.gene_symbol = $gene_symbol,
            p.created_at = datetime($created_at),
            p.updated_at = datetime($updated_at),
            p.properties = $properties,
            p.source_documents = $source_documents
        RETURN p.id AS id
        """

        params = {
            "id": node.id,
            "name": node.name,
            "uniprot_id": node.uniprot_id,
            "gene_symbol": node.gene_symbol,
            "created_at": node.created_at.isoformat(),
            "updated_at": node.updated_at.isoformat(),
            "properties": node.properties,
            "source_documents": node.source_documents,
        }

        async with self.driver.session(database=self.settings.neo4j_database) as session:
            result = await session.run(query, params)
            record = await result.single()
            return record["id"]

    async def create_gene_node(self, node: GeneNode) -> str:
        """Create a gene node in Neo4j.

        Args:
            node: Gene node to create

        Returns:
            Created node ID
        """
        query = """
        MERGE (g:Gene {id: $id})
        SET g.symbol = $symbol,
            g.name = $name,
            g.gene_id = $gene_id,
            g.ensembl_id = $ensembl_id,
            g.created_at = datetime($created_at),
            g.updated_at = datetime($updated_at),
            g.properties = $properties,
            g.source_documents = $source_documents
        RETURN g.id AS id
        """

        params = {
            "id": node.id,
            "symbol": node.symbol,
            "name": node.name,
            "gene_id": node.gene_id,
            "ensembl_id": node.ensembl_id,
            "created_at": node.created_at.isoformat(),
            "updated_at": node.updated_at.isoformat(),
            "properties": node.properties,
            "source_documents": node.source_documents,
        }

        async with self.driver.session(database=self.settings.neo4j_database) as session:
            result = await session.run(query, params)
            record = await result.single()
            return record["id"]

    async def create_publication_node(self, node: PublicationNode) -> str:
        """Create a publication node in Neo4j.

        Args:
            node: Publication node to create

        Returns:
            Created node ID
        """
        query = """
        MERGE (pub:Publication {id: $id})
        SET pub.title = $title,
            pub.doi = $doi,
            pub.pmid = $pmid,
            pub.pmcid = $pmcid,
            pub.authors = $authors,
            pub.journal = $journal,
            pub.publication_year = $publication_year,
            pub.abstract = $abstract,
            pub.file_path = $file_path,
            pub.file_type = $file_type,
            pub.created_at = datetime($created_at)
        RETURN pub.id AS id
        """

        params = {
            "id": node.id,
            "title": node.title,
            "doi": node.doi,
            "pmid": node.pmid,
            "pmcid": node.pmcid,
            "authors": node.authors,
            "journal": node.journal,
            "publication_year": node.publication_year,
            "abstract": node.abstract,
            "file_path": node.file_path,
            "file_type": node.file_type,
            "created_at": node.created_at.isoformat(),
        }

        async with self.driver.session(database=self.settings.neo4j_database) as session:
            result = await session.run(query, params)
            record = await result.single()
            return record["id"]

    async def create_relationship(self, relationship: GraphRelationship) -> str:
        """Create a relationship between two nodes.

        Args:
            relationship: Relationship to create

        Returns:
            Created relationship ID
        """
        # Build the relationship type dynamically
        query = f"""
        MATCH (source {{id: $source_id}})
        MATCH (target {{id: $target_id}})
        MERGE (source)-[r:{relationship.relationship_type.value} {{id: $id}}]->(target)
        SET r.confidence = $confidence,
            r.evidence = $evidence,
            r.source_document = $source_document,
            r.source_text = $source_text,
            r.properties = $properties,
            r.created_at = datetime($created_at)
        RETURN r.id AS id
        """

        params = {
            "id": relationship.id,
            "source_id": relationship.source_node_id,
            "target_id": relationship.target_node_id,
            "confidence": relationship.confidence,
            "evidence": relationship.evidence,
            "source_document": relationship.source_document,
            "source_text": relationship.source_text,
            "properties": relationship.properties,
            "created_at": relationship.created_at.isoformat(),
        }

        async with self.driver.session(database=self.settings.neo4j_database) as session:
            result = await session.run(query, params)
            record = await result.single()
            return record["id"]

    async def get_graph_statistics(self) -> GraphStatistics:
        """Get statistics about the knowledge graph.

        Returns:
            GraphStatistics object
        """
        query = """
        MATCH (n)
        WITH labels(n) AS labels, count(n) AS count
        UNWIND labels AS label
        RETURN label, sum(count) AS node_count
        """

        async with self.driver.session(database=self.settings.neo4j_database) as session:
            result = await session.run(query)
            records = await result.data()

            nodes_by_type = {record["label"]: record["node_count"] for record in records}
            total_nodes = sum(nodes_by_type.values())

            # Get relationship counts
            rel_query = """
            MATCH ()-[r]->()
            WITH type(r) AS type, count(r) AS count
            RETURN type, count
            """

            result = await session.run(rel_query)
            rel_records = await result.data()

            relationships_by_type = {record["type"]: record["count"] for record in rel_records}
            total_relationships = sum(relationships_by_type.values())

            # Get average confidence
            conf_query = """
            MATCH ()-[r]->()
            WHERE r.confidence IS NOT NULL
            RETURN avg(r.confidence) AS avg_confidence
            """

            result = await session.run(conf_query)
            conf_record = await result.single()
            avg_confidence = conf_record["avg_confidence"] if conf_record else 0.0

            # Get source documents count
            doc_query = """
            MATCH (pub:Publication)
            RETURN count(pub) AS doc_count
            """

            result = await session.run(doc_query)
            doc_record = await result.single()
            source_documents = doc_record["doc_count"] if doc_record else 0

            return GraphStatistics(
                total_nodes=total_nodes,
                total_relationships=total_relationships,
                nodes_by_type=nodes_by_type,
                relationships_by_type=relationships_by_type,
                avg_confidence=float(avg_confidence) if avg_confidence else 0.0,
                source_documents=source_documents,
            )

    async def query(self, cypher_query: str, parameters: Optional[Dict[str, Any]] = None) -> List[Dict]:
        """Execute a Cypher query.

        Args:
            cypher_query: Cypher query string
            parameters: Query parameters

        Returns:
            List of result records
        """
        async with self.driver.session(database=self.settings.neo4j_database) as session:
            result = await session.run(cypher_query, parameters or {})
            return await result.data()
