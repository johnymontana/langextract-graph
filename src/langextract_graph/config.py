"""Configuration management for langextract-graph."""

import os
from typing import Dict, List, Optional

from pydantic import BaseModel

from .models import DgraphConfig, ExtractionConfig


class AppConfig(BaseModel):
    """Application configuration."""
    
    # Extraction settings
    default_model: str = "gemini-2.5-flash"
    default_prompt: str = "Extract entities, their properties, and relationships from the text"
    default_entity_types: List[str] = ["PERSON", "ORGANIZATION", "LOCATION", "EVENT"]
    default_relationship_types: List[str] = ["RELATED_TO", "LOCATED_IN", "WORKS_FOR", "PARTICIPATED_IN"]
    
    # Dgraph settings
    dgraph_host: str = "localhost"
    dgraph_port: int = 9080
    dgraph_zero_port: int = 5080
    dgraph_use_tls: bool = False
    
    # Logging settings
    log_level: str = "INFO"
    log_format: str = "{time} | {level} | {message}"
    
    @classmethod
    def from_env(cls) -> "AppConfig":
        """Create configuration from environment variables."""
        return cls(
            default_model=os.getenv("LANGEXTRACT_MODEL", "gemini-2.5-flash"),
            default_prompt=os.getenv("LANGEXTRACT_PROMPT", 
                                   "Extract entities, their properties, and relationships from the text"),
            dgraph_host=os.getenv("DGRAPH_HOST", "localhost"),
            dgraph_port=int(os.getenv("DGRAPH_PORT", "9080")),
            dgraph_zero_port=int(os.getenv("DGRAPH_ZERO_PORT", "5080")),
            dgraph_use_tls=os.getenv("DGRAPH_USE_TLS", "false").lower() == "true",
            log_level=os.getenv("LOG_LEVEL", "INFO"),
        )
    
    def to_extraction_config(
        self,
        model_id: Optional[str] = None,
        prompt: Optional[str] = None,
        entity_types: Optional[List[str]] = None,
        relationship_types: Optional[List[str]] = None,
        examples: Optional[List[Dict]] = None
    ) -> ExtractionConfig:
        """Create ExtractionConfig from app config."""
        return ExtractionConfig(
            model_id=model_id or self.default_model,
            prompt_description=prompt or self.default_prompt,
            entity_types=entity_types or self.default_entity_types,
            relationship_types=relationship_types or self.default_relationship_types,
            examples=examples or []
        )
    
    def to_dgraph_config(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        zero_port: Optional[int] = None,
        use_tls: Optional[bool] = None,
        drop_all: bool = False
    ) -> DgraphConfig:
        """Create DgraphConfig from app config."""
        alpha_host = host or self.dgraph_host
        alpha_port = port or self.dgraph_port
        zero_host = host or self.dgraph_host  # Assume same host
        zero_port_val = zero_port or self.dgraph_zero_port
        use_tls_val = use_tls if use_tls is not None else self.dgraph_use_tls
        
        return DgraphConfig(
            connection_string=f"dgraph://{alpha_host}:{alpha_port}",
            alpha_host=alpha_host,
            alpha_port=alpha_port,
            zero_host=zero_host,
            zero_port=zero_port_val,
            use_tls=use_tls_val,
            drop_all=drop_all
        )