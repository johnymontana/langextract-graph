#!/usr/bin/env python3
"""
Example usage of the langextract-graph library.

This script demonstrates how to use the library programmatically
to extract entities from documents and store them in Dgraph.
"""

import os
from pathlib import Path

from langextract_graph import ExtractionPipeline
from langextract_graph.models import DgraphConfig, ExtractionConfig


def main():
    """Main example function."""
    
    # Configure extraction settings
    extraction_config = ExtractionConfig(
        model_id="gemini-2.5-flash",  # or "gpt-4", "ollama/llama2", etc.
        prompt_description=(
            "Extract people, organizations, locations, products, and their relationships. "
            "Focus on business relationships, collaborations, and geographic connections."
        ),
        entity_types=[
            "PERSON", "ORGANIZATION", "LOCATION", "PRODUCT", 
            "EVENT", "TECHNOLOGY", "FINANCIAL_INSTRUMENT"
        ],
        relationship_types=[
            "WORKS_FOR", "FOUNDED_BY", "LOCATED_IN", "ACQUIRED_BY",
            "COLLABORATES_WITH", "COMPETES_WITH", "INVESTED_IN"
        ],
        temperature=0.1,  # Low temperature for consistent results
    )
    
    # Configure Dgraph connection
    dgraph_config = DgraphConfig(
        connection_string="dgraph://localhost:9080",
        alpha_host="localhost",
        alpha_port=9080,
        drop_all=False  # Set to True to clear existing data
    )
    
    # Create the extraction pipeline
    with ExtractionPipeline(extraction_config, dgraph_config) as pipeline:
        
        # Example 1: Process a single text
        print("=== Example 1: Processing single text ===")
        
        text = """
        Microsoft Corporation announced its acquisition of GitHub Inc. for $7.5 billion. 
        CEO Satya Nadella stated that GitHub will continue to operate independently 
        from Microsoft's Redmond, Washington headquarters. GitHub CEO Nat Friedman 
        will report directly to Microsoft's Executive Vice President Scott Guthrie.
        """
        
        result = pipeline.process_text(
            text=text,
            document_id="microsoft_github_acquisition",
            document_title="Microsoft Acquires GitHub"
        )
        
        print(f"✓ Processed: {result['extracted_entities']} entities, "
              f"{result['extracted_relationships']} relationships")
        
        # Example 2: Process a file
        print("\n=== Example 2: Processing file ===")
        
        # Get the current script directory
        examples_dir = Path(__file__).parent / "sample_documents"
        tech_news_file = examples_dir / "tech_news.txt"
        
        if tech_news_file.exists():
            result = pipeline.process_file(str(tech_news_file))
            print(f"✓ Processed file: {result['extracted_entities']} entities, "
                  f"{result['extracted_relationships']} relationships")
        else:
            print("Sample file not found, skipping file processing example")
        
        # Example 3: Batch process multiple documents
        print("\n=== Example 3: Batch processing ===")
        
        documents = []
        
        # Load all sample documents
        if examples_dir.exists():
            for txt_file in examples_dir.glob("*.txt"):
                try:
                    with open(txt_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    documents.append({
                        "id": txt_file.stem,
                        "title": txt_file.name,
                        "text": content
                    })
                except Exception as e:
                    print(f"Warning: Could not read {txt_file}: {e}")
        
        if documents:
            results = pipeline.process_documents(documents)
            
            total_entities = sum(r["extracted_entities"] for r in results if r["success"])
            total_relationships = sum(r["extracted_relationships"] for r in results if r["success"])
            successful = sum(1 for r in results if r["success"])
            
            print(f"✓ Batch processed {successful}/{len(results)} documents")
            print(f"  Total entities: {total_entities}")
            print(f"  Total relationships: {total_relationships}")
        
        # Example 4: Query the extracted data
        print("\n=== Example 4: Querying extracted data ===")
        
        stats = pipeline.get_extraction_stats()
        print(f"Database contains {stats['total_entities']} entities")
        
        if stats['entity_types']:
            print("Entity types found:")
            for entity_type, count in sorted(stats['entity_types'].items(), 
                                           key=lambda x: x[1], reverse=True):
                print(f"  • {entity_type}: {count}")
        
        # Example 5: Advanced configuration with examples
        print("\n=== Example 5: Custom extraction with few-shot examples ===")
        
        advanced_config = ExtractionConfig(
            model_id="gemini-2.5-flash",
            prompt_description="Extract financial entities and relationships from business news",
            entity_types=["COMPANY", "PERSON", "FINANCIAL_METRIC", "LOCATION"],
            relationship_types=["CEO_OF", "HEADQUARTERED_IN", "REPORTS_METRIC"],
            examples=[
                {
                    "text": "Apple Inc. reported quarterly revenue of $89.5 billion. CEO Tim Cook is based in Cupertino.",
                    "entities": [
                        {"name": "Apple Inc.", "type": "COMPANY"},
                        {"name": "Tim Cook", "type": "PERSON"},
                        {"name": "$89.5 billion", "type": "FINANCIAL_METRIC"},
                        {"name": "Cupertino", "type": "LOCATION"}
                    ],
                    "relationships": [
                        {"source": "Tim Cook", "target": "Apple Inc.", "type": "CEO_OF"},
                        {"source": "Apple Inc.", "target": "Cupertino", "type": "HEADQUARTERED_IN"},
                        {"source": "Apple Inc.", "target": "$89.5 billion", "type": "REPORTS_METRIC"}
                    ]
                }
            ]
        )
        
        # Create a new pipeline with advanced config
        advanced_pipeline = ExtractionPipeline(advanced_config, dgraph_config)
        
        financial_text = """
        Tesla Inc. announced record quarterly profits of $3.3 billion. 
        CEO Elon Musk, speaking from Tesla's Austin, Texas facility, 
        credited strong demand for the Model Y electric vehicle.
        """
        
        result = advanced_pipeline.process_text(
            text=financial_text,
            document_id="tesla_earnings",
            document_title="Tesla Q3 Earnings"
        )
        
        print(f"✓ Advanced extraction: {result['extracted_entities']} entities, "
              f"{result['extracted_relationships']} relationships")
        
        advanced_pipeline.close()


if __name__ == "__main__":
    # Check for required environment variables
    if not any(os.getenv(key) for key in ["GOOGLE_API_KEY", "OPENAI_API_KEY"]):
        print("Warning: No API key found. Set GOOGLE_API_KEY or OPENAI_API_KEY environment variable.")
        print("For local models, you can use Ollama without an API key.")
    
    main()
    print("\n🎉 Example completed successfully!")
    print("\nNext steps:")
    print("1. Check your Dgraph instance at http://localhost:8080")
    print("2. Use the CLI: uv run langextract-graph query")
    print("3. Try different models and configurations")