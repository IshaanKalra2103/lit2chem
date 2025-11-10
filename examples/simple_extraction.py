"""
Simple example: Extract entities from a scientific paper.

This example demonstrates the basic pipeline:
1. Parse a PDF document
2. Extract chemical entities
3. Extract biological entities (proteins/genes)
4. Link entities to external databases

Usage:
    python examples/simple_extraction.py path/to/paper.pdf
"""

import asyncio
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from lit2chem.config import get_settings
from lit2chem.agents.document_ingestion import run_document_ingestion_agent
from lit2chem.agents.chemical_extraction import run_chemical_extraction_agent
from lit2chem.agents.biological_extraction import run_biological_extraction_agent
from lit2chem.agents.entity_linking import run_entity_linking_agent

console = Console()


async def main(file_path: str):
    """Run the extraction pipeline on a document.

    Args:
        file_path: Path to the document file
    """
    console.print(f"\n[bold cyan]Lit2Chem-GraphRAG v2[/bold cyan]")
    console.print(f"Processing: [yellow]{file_path}[/yellow]\n")

    # Load settings
    settings = get_settings()

    # Step 1: Parse document
    with console.status("[bold green]Parsing document..."):
        parsed_doc = await run_document_ingestion_agent(file_path, settings)

    console.print(f"✓ [green]Document parsed successfully[/green]")
    console.print(f"  Title: {parsed_doc.title or 'Unknown'}")
    console.print(f"  Characters: {len(parsed_doc.full_text):,}")
    console.print(f"  Chunks: {len(parsed_doc.chunks)}\n")

    # Step 2: Extract chemicals
    with console.status("[bold green]Extracting chemical entities..."):
        chemicals = await run_chemical_extraction_agent(parsed_doc, settings)

    console.print(f"✓ [green]Found {len(chemicals)} chemical entities[/green]\n")

    if chemicals:
        table = Table(title="Top 5 Chemicals", show_header=True, header_style="bold magenta")
        table.add_column("Name", style="cyan")
        table.add_column("SMILES", style="yellow")
        table.add_column("Confidence", justify="right")

        for chem in chemicals[:5]:
            table.add_row(
                chem.name,
                chem.smiles[:30] + "..." if chem.smiles and len(chem.smiles) > 30 else (chem.smiles or "N/A"),
                f"{chem.confidence.value:.2f}"
            )

        console.print(table)
        console.print()

    # Step 3: Extract biological entities
    with console.status("[bold green]Extracting biological entities..."):
        proteins, genes, relationships = await run_biological_extraction_agent(
            parsed_doc,
            settings
        )

    console.print(f"✓ [green]Found {len(proteins)} proteins[/green]")
    console.print(f"✓ [green]Found {len(genes)} genes[/green]")
    console.print(f"✓ [green]Found {len(relationships)} relationships[/green]\n")

    if proteins:
        table = Table(title="Top 5 Proteins", show_header=True, header_style="bold magenta")
        table.add_column("Name", style="cyan")
        table.add_column("Gene", style="yellow")
        table.add_column("Organism", style="green")

        for protein in proteins[:5]:
            table.add_row(
                protein.name,
                protein.gene_symbol or "N/A",
                protein.organism or "Unknown"
            )

        console.print(table)
        console.print()

    # Step 4: Entity linking
    console.print("[bold cyan]Linking entities to external databases...[/bold cyan]")

    with console.status("[bold green]Searching ChEMBL, PubChem, UniProt..."):
        linked_entities = await run_entity_linking_agent(
            chemicals=chemicals[:10],  # Limit to 10 for demo
            proteins=proteins[:10],
            genes=genes[:10],
            settings=settings
        )

    # Count successful links
    linked_chemicals = sum(
        1 for e in linked_entities
        if e.entity_type == "chemical" and e.external_ids
    )
    linked_proteins = sum(
        1 for e in linked_entities
        if e.entity_type == "protein" and e.external_ids
    )

    console.print(f"\n✓ [green]Linked {linked_chemicals} chemicals to external databases[/green]")
    console.print(f"✓ [green]Linked {linked_proteins} proteins to external databases[/green]\n")

    # Show some linked entities
    if linked_entities:
        table = Table(title="Sample Linked Entities", show_header=True, header_style="bold magenta")
        table.add_column("Name", style="cyan")
        table.add_column("Type", style="yellow")
        table.add_column("External IDs", style="green")

        for entity in linked_entities[:5]:
            if entity.external_ids:
                ids_str = ", ".join([f"{db.upper()}: {id}" for db, id in entity.external_ids.items()])
                table.add_row(
                    entity.entity_name,
                    entity.entity_type,
                    ids_str
                )

        console.print(table)

    console.print("\n[bold green]✓ Pipeline completed successfully![/bold green]\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        console.print("[bold red]Error: Please provide a file path[/bold red]")
        console.print("\nUsage: python examples/simple_extraction.py path/to/paper.pdf")
        sys.exit(1)

    file_path = sys.argv[1]

    if not Path(file_path).exists():
        console.print(f"[bold red]Error: File not found: {file_path}[/bold red]")
        sys.exit(1)

    asyncio.run(main(file_path))
