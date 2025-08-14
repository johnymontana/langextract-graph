"""Command-line interface for langextract-graph."""

import json
import os
from pathlib import Path
from typing import List, Optional

import click
from dotenv import load_dotenv
from loguru import logger
from rich.console import Console
from rich.table import Table

from .models import DgraphConfig, ExtractionConfig
from .pipeline import ExtractionPipeline

# Load environment variables
load_dotenv()

console = Console()


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
def main(verbose: bool) -> None:
    """LangExtract Graph - Extract entities from documents and load into Dgraph."""
    if verbose:
        logger.configure(level="DEBUG")
    else:
        logger.configure(level="INFO")


@main.command()
@click.option('--text', '-t', help='Text to extract entities from')
@click.option('--file', '-f', 'file_path', type=click.Path(exists=True), help='File to process')
@click.option('--output', '-o', type=click.Path(), help='Output file for results (JSON)')
@click.option('--model', '-m', default='gemini-2.5-flash', help='Model to use for extraction')
@click.option('--dgraph-host', default='localhost', help='Dgraph Alpha host')
@click.option('--dgraph-port', default=9080, help='Dgraph Alpha port')
@click.option('--entity-types', help='Comma-separated list of entity types to focus on')
@click.option('--relationship-types', help='Comma-separated list of relationship types to identify')
@click.option('--prompt', help='Custom extraction prompt')
@click.option('--dry-run', is_flag=True, help='Extract entities but do not store in Dgraph')
def extract(
    text: Optional[str],
    file_path: Optional[str],
    output: Optional[str],
    model: str,
    dgraph_host: str,
    dgraph_port: int,
    entity_types: Optional[str],
    relationship_types: Optional[str],
    prompt: Optional[str],
    dry_run: bool
) -> None:
    """Extract entities from text or file and load into Dgraph."""
    
    if not text and not file_path:
        click.echo("Either --text or --file must be provided", err=True)
        return
    
    try:
        # Configure extraction
        extraction_config = ExtractionConfig(
            model_id=model,
            prompt_description=prompt or "Extract entities, their properties, and relationships",
            entity_types=entity_types.split(',') if entity_types else [],
            relationship_types=relationship_types.split(',') if relationship_types else []
        )
        
        # Configure Dgraph (only needed if not dry run)
        dgraph_config = DgraphConfig(
            alpha_host=dgraph_host,
            alpha_port=dgraph_port,
            connection_string=f"dgraph://{dgraph_host}:{dgraph_port}"
        ) if not dry_run else None
        
        if dry_run:
            # Extract only, don't store
            from .extractor import EntityExtractor
            extractor = EntityExtractor(extraction_config)
            
            if file_path:
                with open(file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
                doc_id = Path(file_path).stem
                doc_title = Path(file_path).name
            else:
                doc_id = "text_input"
                doc_title = "Direct text input"
            
            result = extractor.extract_from_text(text, doc_id, doc_title)
            
            console.print(f"[green]Extracted {len(result.entities)} entities and "
                         f"{len(result.relationships)} relationships[/green]")
            
            # Display results
            _display_extraction_results(result)
            
            # Save to file if requested
            if output:
                with open(output, 'w') as f:
                    json.dump(result.dict(), f, indent=2, default=str)
                console.print(f"[blue]Results saved to {output}[/blue]")
        else:
            # Full pipeline with storage
            with ExtractionPipeline(extraction_config, dgraph_config) as pipeline:
                if file_path:
                    result = pipeline.process_file(file_path)
                else:
                    result = pipeline.process_text(text, "text_input")
                
                if result["success"]:
                    console.print("[green]✓ Document processed successfully![/green]")
                    console.print(f"Entities extracted: {result['extracted_entities']}")
                    console.print(f"Relationships extracted: {result['extracted_relationships']}")
                    
                    # Display extracted data
                    if 'extracted_data' in result:
                        _display_extraction_results(result['extracted_data'])
                else:
                    console.print(f"[red]✗ Failed to process document: {result.get('error', 'Unknown error')}[/red]")
                
                # Save to file if requested
                if output:
                    with open(output, 'w') as f:
                        json.dump(result, f, indent=2, default=str)
                    console.print(f"[blue]Results saved to {output}[/blue]")
    
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.error(f"Extraction failed: {e}")


@main.command()
@click.option('--directory', '-d', type=click.Path(exists=True), required=True, help='Directory containing documents')
@click.option('--pattern', '-p', default='*.txt', help='File pattern to match')
@click.option('--model', '-m', default='gemini-2.5-flash', help='Model to use for extraction')
@click.option('--dgraph-host', default='localhost', help='Dgraph Alpha host')
@click.option('--dgraph-port', default=9080, help='Dgraph Alpha port')
@click.option('--output', '-o', type=click.Path(), help='Output file for batch results (JSON)')
@click.option('--entity-types', help='Comma-separated list of entity types to focus on')
@click.option('--relationship-types', help='Comma-separated list of relationship types to identify')
def batch(
    directory: str,
    pattern: str,
    model: str,
    dgraph_host: str,
    dgraph_port: int,
    output: Optional[str],
    entity_types: Optional[str],
    relationship_types: Optional[str]
) -> None:
    """Process multiple documents from a directory."""
    
    try:
        # Find files
        dir_path = Path(directory)
        files = list(dir_path.glob(pattern))
        
        if not files:
            console.print(f"[yellow]No files matching pattern '{pattern}' found in {directory}[/yellow]")
            return
        
        console.print(f"Found {len(files)} files to process")
        
        # Prepare documents
        documents = []
        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
                
                documents.append({
                    "id": file_path.stem,
                    "title": file_path.name,
                    "text": text
                })
            except Exception as e:
                console.print(f"[yellow]Warning: Could not read {file_path}: {e}[/yellow]")
        
        if not documents:
            console.print("[red]No valid documents to process[/red]")
            return
        
        # Configure pipeline
        extraction_config = ExtractionConfig(
            model_id=model,
            entity_types=entity_types.split(',') if entity_types else [],
            relationship_types=relationship_types.split(',') if relationship_types else []
        )
        
        dgraph_config = DgraphConfig(
            alpha_host=dgraph_host,
            alpha_port=dgraph_port,
            connection_string=f"dgraph://{dgraph_host}:{dgraph_port}"
        )
        
        # Process documents
        with ExtractionPipeline(extraction_config, dgraph_config) as pipeline:
            results = pipeline.process_documents(documents)
            
            # Summary
            successful = sum(1 for r in results if r["success"])
            total_entities = sum(r["extracted_entities"] for r in results if r["success"])
            total_relationships = sum(r["extracted_relationships"] for r in results if r["success"])
            
            console.print(f"\n[green]Batch processing completed:[/green]")
            console.print(f"  • Processed: {successful}/{len(results)} documents")
            console.print(f"  • Total entities: {total_entities}")
            console.print(f"  • Total relationships: {total_relationships}")
            
            # Save results if requested
            if output:
                with open(output, 'w') as f:
                    json.dump(results, f, indent=2, default=str)
                console.print(f"[blue]Results saved to {output}[/blue]")
    
    except Exception as e:
        console.print(f"[red]Batch processing failed: {e}[/red]")
        logger.error(f"Batch processing error: {e}")


@main.command()
@click.option('--dgraph-host', default='localhost', help='Dgraph Alpha host')
@click.option('--dgraph-port', default=9080, help='Dgraph Alpha port')
@click.option('--entity-type', help='Filter by entity type')
@click.option('--limit', default=50, help='Maximum number of entities to display')
def query(
    dgraph_host: str,
    dgraph_port: int,
    entity_type: Optional[str],
    limit: int
) -> None:
    """Query entities from Dgraph."""
    
    try:
        dgraph_config = DgraphConfig(
            alpha_host=dgraph_host,
            alpha_port=dgraph_port,
            connection_string=f"dgraph://{dgraph_host}:{dgraph_port}"
        )
        
        from .dgraph_client import DgraphClient
        
        with DgraphClient(dgraph_config) as client:
            entities = client.query_entities(entity_type=entity_type, limit=limit)
            
            if not entities:
                console.print("[yellow]No entities found[/yellow]")
                return
            
            # Display as table
            table = Table(title=f"Entities ({len(entities)} found)")
            table.add_column("Name", style="cyan")
            table.add_column("Type", style="magenta")
            table.add_column("Properties", style="green")
            table.add_column("Confidence", style="yellow")
            
            for entity in entities:
                name = entity.get("entity.name", "N/A")
                etype = entity.get("entity.type", "N/A")
                props = entity.get("entity.properties", "{}")
                confidence = entity.get("entity.confidence", "N/A")
                
                # Truncate long property strings
                if len(props) > 50:
                    props = props[:47] + "..."
                
                table.add_row(
                    name,
                    etype,
                    props,
                    str(confidence) if confidence != "N/A" else "N/A"
                )
            
            console.print(table)
    
    except Exception as e:
        console.print(f"[red]Query failed: {e}[/red]")
        logger.error(f"Query error: {e}")


@main.command()
@click.option('--dgraph-host', default='localhost', help='Dgraph Alpha host')
@click.option('--dgraph-port', default=9080, help='Dgraph Alpha port')
def stats(dgraph_host: str, dgraph_port: int) -> None:
    """Display statistics about extracted entities."""
    
    try:
        extraction_config = ExtractionConfig()  # Default config
        dgraph_config = DgraphConfig(
            alpha_host=dgraph_host,
            alpha_port=dgraph_port,
            connection_string=f"dgraph://{dgraph_host}:{dgraph_port}"
        )
        
        with ExtractionPipeline(extraction_config, dgraph_config) as pipeline:
            stats = pipeline.get_extraction_stats()
            
            console.print(f"\n[bold]Entity Statistics:[/bold]")
            console.print(f"Total entities: {stats.get('total_entities', 0)}")
            
            # Entity types breakdown
            type_counts = stats.get('entity_types', {})
            if type_counts:
                console.print("\n[bold]Entities by type:[/bold]")
                for entity_type, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
                    console.print(f"  • {entity_type}: {count}")
            
            if 'error' in stats:
                console.print(f"[red]Error getting stats: {stats['error']}[/red]")
    
    except Exception as e:
        console.print(f"[red]Stats failed: {e}[/red]")
        logger.error(f"Stats error: {e}")


def _display_extraction_results(extracted_data) -> None:
    """Display extraction results in a nice format."""
    
    # Entities table
    if extracted_data.entities:
        table = Table(title="Extracted Entities")
        table.add_column("Name", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Source Text", style="green")
        table.add_column("Confidence", style="yellow")
        
        for entity in extracted_data.entities[:10]:  # Show first 10
            source_text = entity.source_text or "N/A"
            if len(source_text) > 40:
                source_text = source_text[:37] + "..."
            
            table.add_row(
                entity.name,
                entity.type,
                source_text,
                f"{entity.confidence:.2f}" if entity.confidence else "N/A"
            )
        
        console.print(table)
        
        if len(extracted_data.entities) > 10:
            console.print(f"[dim]... and {len(extracted_data.entities) - 10} more entities[/dim]")
    
    # Relationships table
    if extracted_data.relationships:
        rel_table = Table(title="Extracted Relationships")
        rel_table.add_column("Source", style="cyan")
        rel_table.add_column("Relationship", style="magenta")
        rel_table.add_column("Target", style="green")
        
        for rel in extracted_data.relationships[:10]:  # Show first 10
            rel_table.add_row(
                rel.source_entity,
                rel.relationship_type,
                rel.target_entity
            )
        
        console.print(rel_table)
        
        if len(extracted_data.relationships) > 10:
            console.print(f"[dim]... and {len(extracted_data.relationships) - 10} more relationships[/dim]")


if __name__ == "__main__":
    main()