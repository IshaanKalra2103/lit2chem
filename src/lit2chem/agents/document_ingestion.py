"""
Document Ingestion Agent using Docling.
Parses documents in various formats (PDF, HTML, DOCX, XML) into structured text.
"""

import hashlib
import logging
from pathlib import Path
from typing import List, Optional

from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions

from lit2chem.config import Settings
from lit2chem.models.state import ParsedDocument

logger = logging.getLogger(__name__)


class DocumentIngestionAgent:
    """Agent responsible for document parsing using Docling."""

    def __init__(self, settings: Settings):
        """Initialize the Document Ingestion Agent.

        Args:
            settings: Application settings
        """
        self.settings = settings

        # Configure Docling pipeline options
        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = settings.docling_ocr_enabled
        pipeline_options.do_table_structure = settings.docling_table_extraction

        # Initialize DocumentConverter with options
        self.converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
            }
        )

        logger.info("DocumentIngestionAgent initialized")

    def parse_document(self, file_path: str | Path) -> ParsedDocument:
        """Parse a document into structured text.

        Args:
            file_path: Path to the document file

        Returns:
            ParsedDocument with extracted content

        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file format is not supported
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Check if format is supported
        file_extension = file_path.suffix.lower().lstrip(".")
        if file_extension not in self.settings.supported_formats_list:
            raise ValueError(
                f"Unsupported file format: {file_extension}. "
                f"Supported formats: {self.settings.supported_formats_list}"
            )

        logger.info(f"Parsing document: {file_path}")

        try:
            # Convert document using Docling
            result = self.converter.convert(str(file_path))
            doc = result.document

            # Extract metadata
            title = self._extract_title(doc)
            authors = self._extract_authors(doc)
            abstract = self._extract_abstract(doc)

            # Extract full text
            full_text = doc.export_to_markdown()

            # Generate document ID
            document_id = self._generate_document_id(file_path, full_text)

            # Extract bibliographic metadata
            doi = self._extract_doi(doc)
            pmid = self._extract_pmid(doc)
            pmcid = self._extract_pmcid(doc)

            # Create text chunks for processing
            chunks = self._create_chunks(full_text)

            parsed_doc = ParsedDocument(
                document_id=document_id,
                file_path=str(file_path),
                file_type=file_extension,
                title=title,
                authors=authors,
                abstract=abstract,
                full_text=full_text,
                doi=doi,
                pmid=pmid,
                pmcid=pmcid,
                num_pages=len(doc.pages) if hasattr(doc, "pages") else None,
                chunks=chunks,
                metadata={
                    "original_format": file_extension,
                    "file_size_bytes": file_path.stat().st_size,
                }
            )

            logger.info(
                f"Successfully parsed document: {document_id} "
                f"({len(full_text)} chars, {len(chunks)} chunks)"
            )

            return parsed_doc

        except Exception as e:
            logger.error(f"Error parsing document {file_path}: {e}")
            raise

    def _generate_document_id(self, file_path: Path, content: str) -> str:
        """Generate a unique document ID.

        Args:
            file_path: Path to the document
            content: Document content

        Returns:
            Unique document ID
        """
        # Use hash of file path and content
        hash_input = f"{file_path.name}_{content[:1000]}"
        hash_digest = hashlib.sha256(hash_input.encode()).hexdigest()[:12]
        return f"doc_{hash_digest}"

    def _extract_title(self, doc) -> Optional[str]:
        """Extract document title from Docling document.

        Args:
            doc: Docling document object

        Returns:
            Document title or None
        """
        try:
            # Try to get title from document metadata
            if hasattr(doc, "name") and doc.name:
                return doc.name

            # Try to extract from first heading
            if hasattr(doc, "body") and hasattr(doc.body, "children"):
                for item in doc.body.children:
                    if hasattr(item, "label") and item.label == "title":
                        return item.text

            return None
        except Exception as e:
            logger.warning(f"Could not extract title: {e}")
            return None

    def _extract_authors(self, doc) -> List[str]:
        """Extract authors from Docling document.

        Args:
            doc: Docling document object

        Returns:
            List of author names
        """
        try:
            authors = []

            # Try to extract from document metadata
            if hasattr(doc, "authors") and doc.authors:
                authors = doc.authors

            return authors
        except Exception as e:
            logger.warning(f"Could not extract authors: {e}")
            return []

    def _extract_abstract(self, doc) -> Optional[str]:
        """Extract abstract from Docling document.

        Args:
            doc: Docling document object

        Returns:
            Abstract text or None
        """
        try:
            # Try to find abstract section
            if hasattr(doc, "body") and hasattr(doc.body, "children"):
                for item in doc.body.children:
                    if hasattr(item, "label") and item.label == "abstract":
                        return item.text

            return None
        except Exception as e:
            logger.warning(f"Could not extract abstract: {e}")
            return None

    def _extract_doi(self, doc) -> Optional[str]:
        """Extract DOI from document.

        Args:
            doc: Docling document object

        Returns:
            DOI or None
        """
        try:
            # Look for DOI in metadata or text
            # This is a simplified implementation
            return None
        except Exception:
            return None

    def _extract_pmid(self, doc) -> Optional[str]:
        """Extract PubMed ID from document.

        Args:
            doc: Docling document object

        Returns:
            PMID or None
        """
        try:
            return None
        except Exception:
            return None

    def _extract_pmcid(self, doc) -> Optional[str]:
        """Extract PubMed Central ID from document.

        Args:
            doc: Docling document object

        Returns:
            PMCID or None
        """
        try:
            return None
        except Exception:
            return None

    def _create_chunks(self, text: str) -> List[str]:
        """Create overlapping text chunks for processing.

        Args:
            text: Full document text

        Returns:
            List of text chunks
        """
        chunks = []
        chunk_size = self.settings.max_chunk_size
        overlap = self.settings.chunk_overlap

        if len(text) <= chunk_size:
            return [text]

        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            chunks.append(chunk)

            # Move to next chunk with overlap
            start = end - overlap

            # Avoid infinite loop
            if start >= len(text):
                break

        logger.debug(f"Created {len(chunks)} chunks from {len(text)} characters")
        return chunks


async def run_document_ingestion_agent(
    file_path: str,
    settings: Settings
) -> ParsedDocument:
    """Run the document ingestion agent.

    Args:
        file_path: Path to the document
        settings: Application settings

    Returns:
        ParsedDocument with extracted content
    """
    agent = DocumentIngestionAgent(settings)
    return agent.parse_document(file_path)
