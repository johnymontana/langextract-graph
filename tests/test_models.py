"""Unit tests for data models."""

import json
from datetime import datetime
from typing import Dict, List

import pytest
from pydantic import ValidationError

from langextract_graph.models import (
    DgraphConfig,
    Entity,
    ExtractionConfig,
    ExtractedData,
    Relationship,
)


class TestEntity:
    """Test cases for Entity model."""
    
    def test_entity_creation_minimal(self):
        """Test creating entity with minimal required fields."""
        entity = Entity(name="Apple Inc.", type="ORGANIZATION")
        
        assert entity.name == "Apple Inc."
        assert entity.type == "ORGANIZATION"
        assert entity.properties == {}
        assert entity.source_text is None
        assert entity.confidence is None
        assert entity.start_position is None
        assert entity.end_position is None
        assert entity.uid is None
    
    def test_entity_creation_full(self):
        """Test creating entity with all fields."""
        entity = Entity(
            uid="0x123",
            name="Steve Jobs",
            type="PERSON",
            properties={"role": "CEO", "company": "Apple"},
            source_text="CEO Steve Jobs",
            confidence=0.95,
            start_position=10,
            end_position=20
        )
        
        assert entity.uid == "0x123"
        assert entity.name == "Steve Jobs"
        assert entity.type == "PERSON"
        assert entity.properties == {"role": "CEO", "company": "Apple"}
        assert entity.source_text == "CEO Steve Jobs"
        assert entity.confidence == 0.95
        assert entity.start_position == 10
        assert entity.end_position == 20
    
    def test_entity_validation_empty_name(self):
        """Test entity validation with empty name."""
        with pytest.raises(ValidationError):
            Entity(name="", type="PERSON")
    
    def test_entity_validation_empty_type(self):
        """Test entity validation with empty type."""
        with pytest.raises(ValidationError):
            Entity(name="John Doe", type="")
    
    def test_entity_validation_invalid_confidence(self):
        """Test entity validation with invalid confidence values."""
        # Negative confidence
        entity = Entity(name="Test", type="PERSON", confidence=-0.1)
        assert entity.confidence == -0.1  # Pydantic allows this by default
        
        # Confidence > 1.0
        entity = Entity(name="Test", type="PERSON", confidence=1.5)
        assert entity.confidence == 1.5  # Pydantic allows this by default
    
    def test_entity_json_serialization(self):
        """Test entity JSON serialization and deserialization."""
        original_entity = Entity(
            name="Apple Inc.",
            type="ORGANIZATION",
            properties={"founded": 1976, "hq": "Cupertino"},
            confidence=0.95
        )
        
        # Serialize to JSON
        json_str = original_entity.json()
        
        # Deserialize from JSON
        deserialized_entity = Entity.parse_raw(json_str)
        
        assert deserialized_entity == original_entity
    
    def test_entity_dict_conversion(self):
        """Test entity dictionary conversion."""
        entity = Entity(
            name="Test Entity",
            type="TEST",
            properties={"key": "value"},
            confidence=0.8
        )
        
        entity_dict = entity.dict()
        
        assert entity_dict["name"] == "Test Entity"
        assert entity_dict["type"] == "TEST"
        assert entity_dict["properties"] == {"key": "value"}
        assert entity_dict["confidence"] == 0.8


class TestRelationship:
    """Test cases for Relationship model."""
    
    def test_relationship_creation_minimal(self):
        """Test creating relationship with minimal required fields."""
        relationship = Relationship(
            source_entity="Steve Jobs",
            target_entity="Apple Inc.",
            relationship_type="FOUNDED"
        )
        
        assert relationship.source_entity == "Steve Jobs"
        assert relationship.target_entity == "Apple Inc."
        assert relationship.relationship_type == "FOUNDED"
        assert relationship.properties == {}
        assert relationship.confidence is None
        assert relationship.uid is None
    
    def test_relationship_creation_full(self):
        """Test creating relationship with all fields."""
        relationship = Relationship(
            uid="0x456",
            source_entity="Tim Cook",
            target_entity="Apple Inc.",
            relationship_type="CEO_OF",
            properties={"since": "2011", "tenure": "13 years"},
            confidence=0.98
        )
        
        assert relationship.uid == "0x456"
        assert relationship.source_entity == "Tim Cook"
        assert relationship.target_entity == "Apple Inc."
        assert relationship.relationship_type == "CEO_OF"
        assert relationship.properties == {"since": "2011", "tenure": "13 years"}
        assert relationship.confidence == 0.98
    
    def test_relationship_validation_empty_entities(self):
        """Test relationship validation with empty entity names."""
        with pytest.raises(ValidationError):
            Relationship(
                source_entity="",
                target_entity="Apple Inc.",
                relationship_type="FOUNDED"
            )
        
        with pytest.raises(ValidationError):
            Relationship(
                source_entity="Steve Jobs",
                target_entity="",
                relationship_type="FOUNDED"
            )
    
    def test_relationship_validation_empty_type(self):
        """Test relationship validation with empty relationship type."""
        with pytest.raises(ValidationError):
            Relationship(
                source_entity="Steve Jobs",
                target_entity="Apple Inc.",
                relationship_type=""
            )
    
    def test_relationship_json_serialization(self):
        """Test relationship JSON serialization."""
        relationship = Relationship(
            source_entity="Company A",
            target_entity="Company B",
            relationship_type="ACQUIRED_BY",
            properties={"year": 2020, "amount": "$1B"},
            confidence=0.9
        )
        
        json_str = relationship.json()
        deserialized = Relationship.parse_raw(json_str)
        
        assert deserialized == relationship


class TestExtractedData:
    """Test cases for ExtractedData model."""
    
    def test_extracted_data_creation_minimal(self):
        """Test creating extracted data with minimal fields."""
        data = ExtractedData(document_id="test_doc")
        
        assert data.document_id == "test_doc"
        assert data.document_title is None
        assert data.entities == []
        assert data.relationships == []
        assert data.metadata == {}
        assert data.extraction_timestamp is None
        assert data.model_used is None
    
    def test_extracted_data_creation_full(self, sample_entities, sample_relationships):
        """Test creating extracted data with all fields."""
        data = ExtractedData(
            document_id="full_test_doc",
            document_title="Test Document",
            entities=sample_entities,
            relationships=sample_relationships,
            metadata={"source": "test", "length": 1000},
            extraction_timestamp="2024-01-01T10:00:00Z",
            model_used="test-model"
        )
        
        assert data.document_id == "full_test_doc"
        assert data.document_title == "Test Document"
        assert len(data.entities) == len(sample_entities)
        assert len(data.relationships) == len(sample_relationships)
        assert data.metadata["source"] == "test"
        assert data.extraction_timestamp == "2024-01-01T10:00:00Z"
        assert data.model_used == "test-model"
    
    def test_extracted_data_validation_empty_document_id(self):
        """Test validation with empty document ID."""
        with pytest.raises(ValidationError):
            ExtractedData(document_id="")
    
    def test_extracted_data_json_serialization(self, sample_extracted_data):
        """Test extracted data JSON serialization."""
        json_str = sample_extracted_data.json()
        deserialized = ExtractedData.parse_raw(json_str)
        
        assert deserialized.document_id == sample_extracted_data.document_id
        assert len(deserialized.entities) == len(sample_extracted_data.entities)
        assert len(deserialized.relationships) == len(sample_extracted_data.relationships)


class TestExtractionConfig:
    """Test cases for ExtractionConfig model."""
    
    def test_extraction_config_defaults(self):
        """Test extraction config with default values."""
        config = ExtractionConfig()
        
        assert config.model_id == "gemini-2.5-flash"
        assert config.prompt_description == "Extract entities, their properties, and relationships"
        assert config.examples == []
        assert config.entity_types == []
        assert config.relationship_types == []
        assert config.max_tokens is None
        assert config.temperature == 0.1
    
    def test_extraction_config_custom(self):
        """Test extraction config with custom values."""
        config = ExtractionConfig(
            model_id="gpt-4",
            prompt_description="Custom extraction prompt",
            entity_types=["PERSON", "ORG"],
            relationship_types=["WORKS_FOR"],
            temperature=0.5,
            max_tokens=1000,
            examples=[{"text": "test", "entities": []}]
        )
        
        assert config.model_id == "gpt-4"
        assert config.prompt_description == "Custom extraction prompt"
        assert config.entity_types == ["PERSON", "ORG"]
        assert config.relationship_types == ["WORKS_FOR"]
        assert config.temperature == 0.5
        assert config.max_tokens == 1000
        assert len(config.examples) == 1
    
    def test_extraction_config_validation_temperature_range(self):
        """Test temperature validation (should allow any float)."""
        # Test extreme values (Pydantic doesn't restrict by default)
        config = ExtractionConfig(temperature=2.0)
        assert config.temperature == 2.0
        
        config = ExtractionConfig(temperature=-1.0)
        assert config.temperature == -1.0
    
    def test_extraction_config_validation_max_tokens(self):
        """Test max tokens validation."""
        config = ExtractionConfig(max_tokens=100)
        assert config.max_tokens == 100
        
        # Test negative max tokens
        config = ExtractionConfig(max_tokens=-100)
        assert config.max_tokens == -100  # Pydantic allows this by default


class TestDgraphConfig:
    """Test cases for DgraphConfig model."""
    
    def test_dgraph_config_defaults(self):
        """Test Dgraph config with default values."""
        config = DgraphConfig()
        
        assert config.connection_string == "dgraph://localhost:9080"
        assert config.alpha_host == "localhost"
        assert config.alpha_port == 9080
        assert config.zero_host == "localhost"
        assert config.zero_port == 5080
        assert config.use_tls is False
        assert config.drop_all is False
    
    def test_dgraph_config_custom(self):
        """Test Dgraph config with custom values."""
        config = DgraphConfig(
            connection_string="dgraph://custom-host:9090",
            alpha_host="custom-host",
            alpha_port=9090,
            zero_host="zero-host",
            zero_port=5050,
            use_tls=True,
            drop_all=True
        )
        
        assert config.connection_string == "dgraph://custom-host:9090"
        assert config.alpha_host == "custom-host"
        assert config.alpha_port == 9090
        assert config.zero_host == "zero-host"
        assert config.zero_port == 5050
        assert config.use_tls is True
        assert config.drop_all is True
    
    def test_dgraph_config_validation_ports(self):
        """Test port validation."""
        # Valid ports
        config = DgraphConfig(alpha_port=8080, zero_port=6080)
        assert config.alpha_port == 8080
        assert config.zero_port == 6080
        
        # Test edge case ports
        config = DgraphConfig(alpha_port=1, zero_port=65535)
        assert config.alpha_port == 1
        assert config.zero_port == 65535
    
    def test_dgraph_config_json_serialization(self):
        """Test Dgraph config JSON serialization."""
        config = DgraphConfig(
            alpha_host="test-host",
            alpha_port=9999,
            use_tls=True
        )
        
        json_str = config.json()
        deserialized = DgraphConfig.parse_raw(json_str)
        
        assert deserialized == config


class TestModelIntegration:
    """Integration tests between different models."""
    
    def test_extracted_data_with_entities_and_relationships(self):
        """Test ExtractedData containing entities and relationships."""
        entities = [
            Entity(name="Apple", type="ORG"),
            Entity(name="Steve Jobs", type="PERSON")
        ]
        
        relationships = [
            Relationship(
                source_entity="Steve Jobs",
                target_entity="Apple",
                relationship_type="FOUNDED"
            )
        ]
        
        data = ExtractedData(
            document_id="integration_test",
            entities=entities,
            relationships=relationships
        )
        
        assert len(data.entities) == 2
        assert len(data.relationships) == 1
        assert data.entities[0].name == "Apple"
        assert data.relationships[0].source_entity == "Steve Jobs"
    
    def test_model_dict_export_and_import(self, sample_extracted_data):
        """Test converting models to dict and back."""
        # Convert to dict
        data_dict = sample_extracted_data.dict()
        
        # Verify structure
        assert "document_id" in data_dict
        assert "entities" in data_dict
        assert "relationships" in data_dict
        assert isinstance(data_dict["entities"], list)
        assert isinstance(data_dict["relationships"], list)
        
        # Convert back from dict
        reconstructed = ExtractedData(**data_dict)
        
        assert reconstructed.document_id == sample_extracted_data.document_id
        assert len(reconstructed.entities) == len(sample_extracted_data.entities)
        assert len(reconstructed.relationships) == len(sample_extracted_data.relationships)
    
    def test_nested_model_serialization(self, sample_extracted_data):
        """Test serialization of nested models."""
        # Test JSON serialization of complex nested structure
        json_str = sample_extracted_data.json(indent=2)
        
        # Should be valid JSON
        parsed = json.loads(json_str)
        assert "document_id" in parsed
        assert "entities" in parsed
        assert "relationships" in parsed
        
        # Test deserialization
        reconstructed = ExtractedData.parse_raw(json_str)
        assert reconstructed.document_id == sample_extracted_data.document_id
    
    def test_model_field_updates(self):
        """Test updating model fields."""
        entity = Entity(name="Original Name", type="PERSON")
        
        # Test updating with copy
        updated_entity = entity.copy(update={"name": "Updated Name"})
        
        assert entity.name == "Original Name"  # Original unchanged
        assert updated_entity.name == "Updated Name"
        assert updated_entity.type == "PERSON"  # Other fields preserved
    
    def test_model_validation_edge_cases(self):
        """Test model validation with edge cases."""
        # Test with Unicode characters
        entity = Entity(name="José María", type="PERSONA")
        assert entity.name == "José María"
        
        # Test with special characters in properties
        entity = Entity(
            name="Test",
            type="TEST",
            properties={"special": "!@#$%^&*()"}
        )
        assert entity.properties["special"] == "!@#$%^&*()"
        
        # Test with None values in optional fields
        relationship = Relationship(
            source_entity="A",
            target_entity="B",
            relationship_type="RELATED",
            confidence=None  # Explicitly None
        )
        assert relationship.confidence is None