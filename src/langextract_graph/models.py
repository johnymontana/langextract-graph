"""Data models for entity extraction and graph storage."""

from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class Entity(BaseModel):
    """Represents an extracted entity with its properties and relationships."""
    
    uid: Optional[str] = None
    name: str
    type: str
    properties: Dict[str, Any] = Field(default_factory=dict)
    source_text: Optional[str] = None
    confidence: Optional[float] = None
    start_position: Optional[int] = None
    end_position: Optional[int] = None


class Relationship(BaseModel):
    """Represents a relationship between entities."""
    
    uid: Optional[str] = None
    source_entity: str
    target_entity: str
    relationship_type: str
    properties: Dict[str, Any] = Field(default_factory=dict)
    confidence: Optional[float] = None


class ExtractedData(BaseModel):
    """Container for all extracted data from a document."""
    
    document_id: str
    document_title: Optional[str] = None
    entities: List[Entity] = Field(default_factory=list)
    relationships: List[Relationship] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    extraction_timestamp: Optional[str] = None
    model_used: Optional[str] = None


class ExtractionConfig(BaseModel):
    """Configuration for entity extraction."""
    
    model_id: str = "gemini-2.5-flash"
    prompt_description: str = "Extract entities, their properties, and relationships"
    examples: List[Dict[str, Any]] = Field(default_factory=list)
    entity_types: List[str] = Field(default_factory=list)
    relationship_types: List[str] = Field(default_factory=list)
    max_tokens: Optional[int] = None
    temperature: float = 0.1


class DgraphConfig(BaseModel):
    """Configuration for Dgraph connection."""
    
    connection_string: str = "dgraph://localhost:9080"
    alpha_host: str = "localhost"
    alpha_port: int = 9080
    zero_host: str = "localhost"
    zero_port: int = 5080
    use_tls: bool = False
    drop_all: bool = False