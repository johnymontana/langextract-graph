"""Main pipeline for extracting entities and loading them into Dgraph."""

from typing import Dict, List, Optional

from loguru import logger

from .dgraph_client import DgraphClient
from .extractor import EntityExtractor
from .models import DgraphConfig, ExtractionConfig, ExtractedData


class ExtractionPipeline:
    """Main pipeline for entity extraction and graph storage."""
    
    def __init__(
        self,
        extraction_config: ExtractionConfig,
        dgraph_config: DgraphConfig
    ):
        """Initialize the extraction pipeline."""
        self.extraction_config = extraction_config
        self.dgraph_config = dgraph_config
        
        self.extractor = EntityExtractor(extraction_config)
        self.dgraph_client = DgraphClient(dgraph_config)
        
        logger.info("Extraction pipeline initialized")
    
    def process_text(
        self,
        text: str,
        document_id: str,
        document_title: Optional[str] = None
    ) -> Dict[str, any]:
        """Process a single text document through the entire pipeline."""
        logger.info(f"Processing document: {document_id}")
        
        try:
            # Extract entities and relationships
            extracted_data = self.extractor.extract_from_text(
                text, document_id, document_title
            )
            
            # Store in Dgraph
            storage_result = self.dgraph_client.store_extracted_data(extracted_data)
            
            result = {
                "document_id": document_id,
                "success": True,
                "extracted_entities": len(extracted_data.entities),
                "extracted_relationships": len(extracted_data.relationships),
                "storage_result": storage_result,
                "extracted_data": extracted_data
            }
            
            logger.success(f"Successfully processed document {document_id}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to process document {document_id}: {e}")
            return {
                "document_id": document_id,
                "success": False,
                "error": str(e),
                "extracted_entities": 0,
                "extracted_relationships": 0
            }
    
    def process_documents(self, documents: List[Dict[str, str]]) -> List[Dict[str, any]]:
        """Process multiple documents through the pipeline."""
        logger.info(f"Processing {len(documents)} documents")
        
        results = []
        successful = 0
        failed = 0
        
        for doc in documents:
            doc_id = doc.get("id", f"doc_{len(results)}")
            doc_title = doc.get("title")
            doc_text = doc.get("text", "")
            
            if not doc_text.strip():
                logger.warning(f"Skipping empty document: {doc_id}")
                results.append({
                    "document_id": doc_id,
                    "success": False,
                    "error": "Empty document text",
                    "extracted_entities": 0,
                    "extracted_relationships": 0
                })
                failed += 1
                continue
            
            result = self.process_text(doc_text, doc_id, doc_title)
            results.append(result)
            
            if result["success"]:
                successful += 1
            else:
                failed += 1
        
        logger.info(f"Batch processing completed: {successful} successful, {failed} failed")
        return results
    
    def process_file(self, file_path: str, document_id: Optional[str] = None) -> Dict[str, any]:
        """Process a text file through the pipeline."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            doc_id = document_id or file_path
            doc_title = file_path.split('/')[-1]  # Use filename as title
            
            return self.process_text(text, doc_id, doc_title)
            
        except Exception as e:
            logger.error(f"Failed to process file {file_path}: {e}")
            return {
                "document_id": document_id or file_path,
                "success": False,
                "error": f"File processing error: {e}",
                "extracted_entities": 0,
                "extracted_relationships": 0
            }
    
    def get_extraction_stats(self) -> Dict[str, any]:
        """Get statistics about extracted entities in Dgraph."""
        try:
            entities = self.dgraph_client.query_entities(limit=1000)
            
            # Count entities by type
            type_counts = {}
            for entity in entities:
                entity_type = entity.get("entity.type", "Unknown")
                type_counts[entity_type] = type_counts.get(entity_type, 0) + 1
            
            return {
                "total_entities": len(entities),
                "entity_types": type_counts,
                "top_entities": entities[:10]  # Top 10 entities
            }
            
        except Exception as e:
            logger.error(f"Failed to get extraction stats: {e}")
            return {
                "total_entities": 0,
                "entity_types": {},
                "top_entities": [],
                "error": str(e)
            }
    
    def close(self) -> None:
        """Close the pipeline and clean up resources."""
        if hasattr(self, 'dgraph_client'):
            self.dgraph_client.close()
        logger.info("Pipeline closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()