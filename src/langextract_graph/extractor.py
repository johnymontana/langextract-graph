"""Entity extraction using langextract library."""

import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

import langextract as lx
from loguru import logger

from .models import Entity, ExtractionConfig, ExtractedData, Relationship


class EntityExtractor:
    """Extracts entities from text documents using langextract."""
    
    def __init__(self, config: ExtractionConfig):
        """Initialize the entity extractor with configuration."""
        self.config = config
        self._validate_config()
    
    def _validate_config(self) -> None:
        """Validate the extraction configuration."""
        if not self.config.model_id:
            raise ValueError("Model ID is required for extraction")
        
        if "gemini" in self.config.model_id.lower():
            if not os.getenv("GOOGLE_API_KEY"):
                logger.warning("GOOGLE_API_KEY not found. Set it for Gemini models.")
        elif "gpt" in self.config.model_id.lower() or "openai" in self.config.model_id.lower():
            if not os.getenv("OPENAI_API_KEY"):
                logger.warning("OPENAI_API_KEY not found. Set it for OpenAI models.")
    
    def extract_from_text(
        self, 
        text: str, 
        document_id: str,
        document_title: Optional[str] = None
    ) -> ExtractedData:
        """Extract entities and relationships from a single text document."""
        logger.info(f"Extracting entities from document: {document_id}")
        
        try:
            # Prepare the prompt for structured extraction
            extraction_prompt = self._build_extraction_prompt()
            
            # Use langextract to extract structured data
            result = lx.extract(
                text_or_documents=text,
                prompt_description=extraction_prompt,
                examples=self.config.examples,
                model_id=self.config.model_id,
            )
            
            # Parse the extraction results
            extracted_data = self._parse_extraction_result(
                result, document_id, document_title, text
            )
            
            logger.success(f"Extracted {len(extracted_data.entities)} entities and "
                         f"{len(extracted_data.relationships)} relationships")
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"Failed to extract entities from document {document_id}: {e}")
            raise
    
    def extract_from_documents(
        self, 
        documents: List[Dict[str, str]]
    ) -> List[ExtractedData]:
        """Extract entities from multiple documents."""
        results = []
        
        for doc in documents:
            doc_id = doc.get("id", f"doc_{len(results)}")
            doc_title = doc.get("title")
            doc_text = doc.get("text", "")
            
            if not doc_text.strip():
                logger.warning(f"Skipping empty document: {doc_id}")
                continue
            
            try:
                extracted = self.extract_from_text(doc_text, doc_id, doc_title)
                results.append(extracted)
            except Exception as e:
                logger.error(f"Failed to process document {doc_id}: {e}")
                continue
        
        return results
    
    def _build_extraction_prompt(self) -> str:
        """Build the extraction prompt based on configuration."""
        base_prompt = self.config.prompt_description
        
        if self.config.entity_types:
            entity_types_str = ", ".join(self.config.entity_types)
            base_prompt += f"\n\nFocus on these entity types: {entity_types_str}"
        
        if self.config.relationship_types:
            rel_types_str = ", ".join(self.config.relationship_types)
            base_prompt += f"\n\nIdentify these relationship types: {rel_types_str}"
        
        base_prompt += """
        
        Return the results in the following JSON structure:
        {
            "entities": [
                {
                    "name": "entity name",
                    "type": "entity type",
                    "properties": {"key": "value"},
                    "source_text": "original text span",
                    "start_position": 0,
                    "end_position": 10
                }
            ],
            "relationships": [
                {
                    "source_entity": "source entity name",
                    "target_entity": "target entity name", 
                    "relationship_type": "relationship type",
                    "properties": {"key": "value"}
                }
            ]
        }
        """
        
        return base_prompt
    
    def _parse_extraction_result(
        self, 
        result: Any,
        document_id: str,
        document_title: Optional[str],
        original_text: str
    ) -> ExtractedData:
        """Parse the langextract result into our data models."""
        
        entities = []
        relationships = []
        
        try:
            # langextract returns results in a specific format
            # We need to adapt this based on the actual return format
            if hasattr(result, 'extractions') and result.extractions:
                for extraction in result.extractions:
                    parsed_data = self._parse_single_extraction(extraction)
                    entities.extend(parsed_data.get('entities', []))
                    relationships.extend(parsed_data.get('relationships', []))
            else:
                # Fallback: try to parse as JSON if it's a string
                if isinstance(result, str):
                    try:
                        data = json.loads(result)
                        entities.extend(self._create_entities_from_dict(data.get('entities', [])))
                        relationships.extend(self._create_relationships_from_dict(data.get('relationships', [])))
                    except json.JSONDecodeError:
                        logger.warning("Could not parse extraction result as JSON")
        except Exception as e:
            logger.error(f"Error parsing extraction result: {e}")
        
        return ExtractedData(
            document_id=document_id,
            document_title=document_title,
            entities=entities,
            relationships=relationships,
            metadata={
                "original_text_length": len(original_text),
                "extraction_model": self.config.model_id,
            },
            extraction_timestamp=datetime.utcnow().isoformat(),
            model_used=self.config.model_id
        )
    
    def _parse_single_extraction(self, extraction: Any) -> Dict[str, List]:
        """Parse a single extraction result."""
        entities = []
        relationships = []
        
        try:
            # This will depend on langextract's actual return format
            if hasattr(extraction, 'text') and hasattr(extraction, 'data'):
                source_text = extraction.text
                data = extraction.data
                
                # Try to parse as JSON
                if isinstance(data, str):
                    data = json.loads(data)
                
                entities = self._create_entities_from_dict(
                    data.get('entities', []), source_text
                )
                relationships = self._create_relationships_from_dict(
                    data.get('relationships', [])
                )
        except Exception as e:
            logger.error(f"Error parsing single extraction: {e}")
        
        return {"entities": entities, "relationships": relationships}
    
    def _create_entities_from_dict(
        self, 
        entities_data: List[Dict], 
        source_text: Optional[str] = None
    ) -> List[Entity]:
        """Create Entity objects from dictionary data."""
        entities = []
        
        for entity_dict in entities_data:
            try:
                entity = Entity(
                    name=entity_dict.get('name', ''),
                    type=entity_dict.get('type', 'Unknown'),
                    properties=entity_dict.get('properties', {}),
                    source_text=entity_dict.get('source_text', source_text),
                    start_position=entity_dict.get('start_position'),
                    end_position=entity_dict.get('end_position'),
                    confidence=entity_dict.get('confidence')
                )
                entities.append(entity)
            except Exception as e:
                logger.error(f"Error creating entity from {entity_dict}: {e}")
        
        return entities
    
    def _create_relationships_from_dict(
        self, relationships_data: List[Dict]
    ) -> List[Relationship]:
        """Create Relationship objects from dictionary data."""
        relationships = []
        
        for rel_dict in relationships_data:
            try:
                relationship = Relationship(
                    source_entity=rel_dict.get('source_entity', ''),
                    target_entity=rel_dict.get('target_entity', ''),
                    relationship_type=rel_dict.get('relationship_type', 'Related'),
                    properties=rel_dict.get('properties', {}),
                    confidence=rel_dict.get('confidence')
                )
                relationships.append(relationship)
            except Exception as e:
                logger.error(f"Error creating relationship from {rel_dict}: {e}")
        
        return relationships