"""Unit tests for entity extractor."""

import json
import os
from unittest.mock import Mock, patch

import pytest
from pydantic import ValidationError

from langextract_graph.extractor import EntityExtractor
from langextract_graph.models import Entity, ExtractionConfig, ExtractedData, Relationship


class TestEntityExtractor:
    """Test cases for EntityExtractor class."""
    
    def test_extractor_initialization(self, extraction_config):
        """Test extractor initialization with valid config."""
        extractor = EntityExtractor(extraction_config)
        
        assert extractor.config == extraction_config
        assert extractor.config.model_id == "test-model"
    
    def test_extractor_initialization_empty_model_id(self):
        """Test extractor initialization with empty model ID."""
        config = ExtractionConfig(model_id="")
        
        with pytest.raises(ValueError, match="Model ID is required"):
            EntityExtractor(config)
    
    def test_validate_config_gemini_warning(self, monkeypatch, caplog):
        """Test config validation warning for missing Gemini API key."""
        # Remove API key if it exists
        monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
        
        config = ExtractionConfig(model_id="gemini-2.5-flash")
        extractor = EntityExtractor(config)
        
        # Check that warning was logged
        assert "GOOGLE_API_KEY not found" in caplog.text
    
    def test_validate_config_openai_warning(self, monkeypatch, caplog):
        """Test config validation warning for missing OpenAI API key."""
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        
        config = ExtractionConfig(model_id="gpt-4")
        extractor = EntityExtractor(config)
        
        assert "OPENAI_API_KEY not found" in caplog.text
    
    def test_validate_config_ollama_no_warning(self, monkeypatch, caplog):
        """Test config validation with Ollama (no API key needed)."""
        monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        
        config = ExtractionConfig(model_id="ollama/llama2")
        extractor = EntityExtractor(config)
        
        # Should not warn about missing API keys
        assert "API_KEY not found" not in caplog.text


class TestExtractionPromptBuilding:
    """Test cases for extraction prompt building."""
    
    def test_build_extraction_prompt_basic(self, extraction_config):
        """Test basic prompt building."""
        extractor = EntityExtractor(extraction_config)
        prompt = extractor._build_extraction_prompt()
        
        assert extraction_config.prompt_description in prompt
        assert "JSON structure" in prompt
        assert "entities" in prompt
        assert "relationships" in prompt
    
    def test_build_extraction_prompt_with_entity_types(self):
        """Test prompt building with specific entity types."""
        config = ExtractionConfig(
            entity_types=["PERSON", "ORGANIZATION", "LOCATION"]
        )
        extractor = EntityExtractor(config)
        prompt = extractor._build_extraction_prompt()
        
        assert "PERSON" in prompt
        assert "ORGANIZATION" in prompt
        assert "LOCATION" in prompt
        assert "Focus on these entity types" in prompt
    
    def test_build_extraction_prompt_with_relationship_types(self):
        """Test prompt building with specific relationship types."""
        config = ExtractionConfig(
            relationship_types=["WORKS_FOR", "FOUNDED", "LOCATED_IN"]
        )
        extractor = EntityExtractor(config)
        prompt = extractor._build_extraction_prompt()
        
        assert "WORKS_FOR" in prompt
        assert "FOUNDED" in prompt
        assert "LOCATED_IN" in prompt
        assert "Identify these relationship types" in prompt
    
    def test_build_extraction_prompt_comprehensive(self):
        """Test prompt building with all options."""
        config = ExtractionConfig(
            prompt_description="Extract business entities",
            entity_types=["COMPANY", "PERSON"],
            relationship_types=["CEO_OF", "OWNS"]
        )
        extractor = EntityExtractor(config)
        prompt = extractor._build_extraction_prompt()
        
        assert "Extract business entities" in prompt
        assert "COMPANY, PERSON" in prompt
        assert "CEO_OF, OWNS" in prompt


class TestEntityExtractionFromText:
    """Test cases for entity extraction from text."""
    
    @patch('langextract_graph.extractor.lx.extract')
    def test_extract_from_text_success(self, mock_extract, extraction_config, sample_text):
        """Test successful extraction from text."""
        # Mock langextract response
        mock_result = Mock()
        mock_extraction = Mock()
        mock_extraction.text = sample_text
        mock_extraction.data = {
            "entities": [
                {
                    "name": "Apple Inc.",
                    "type": "ORGANIZATION",
                    "properties": {"industry": "Technology"},
                    "source_text": "Apple Inc.",
                    "start_position": 0,
                    "end_position": 10,
                    "confidence": 0.95
                }
            ],
            "relationships": [
                {
                    "source_entity": "Steve Jobs",
                    "target_entity": "Apple Inc.",
                    "relationship_type": "FOUNDED",
                    "confidence": 0.9
                }
            ]
        }
        mock_result.extractions = [mock_extraction]
        mock_extract.return_value = mock_result
        
        extractor = EntityExtractor(extraction_config)
        result = extractor.extract_from_text(sample_text, "test_doc", "Test Document")
        
        assert isinstance(result, ExtractedData)
        assert result.document_id == "test_doc"
        assert result.document_title == "Test Document"
        assert len(result.entities) == 1
        assert len(result.relationships) == 1
        assert result.entities[0].name == "Apple Inc."
        assert result.relationships[0].source_entity == "Steve Jobs"
        
        # Verify langextract was called correctly
        mock_extract.assert_called_once()
        call_args = mock_extract.call_args
        assert call_args[1]['text_or_documents'] == sample_text
        assert call_args[1]['model_id'] == "test-model"
    
    @patch('langextract_graph.extractor.lx.extract')
    def test_extract_from_text_langextract_error(self, mock_extract, extraction_config):
        """Test extraction handling langextract errors."""
        mock_extract.side_effect = Exception("API Error")
        
        extractor = EntityExtractor(extraction_config)
        
        with pytest.raises(Exception, match="API Error"):
            extractor.extract_from_text("test text", "test_doc")
    
    @patch('langextract_graph.extractor.lx.extract')
    def test_extract_from_text_empty_result(self, mock_extract, extraction_config):
        """Test extraction with empty results."""
        mock_result = Mock()
        mock_result.extractions = []
        mock_extract.return_value = mock_result
        
        extractor = EntityExtractor(extraction_config)
        result = extractor.extract_from_text("test text", "test_doc")
        
        assert len(result.entities) == 0
        assert len(result.relationships) == 0
    
    @patch('langextract_graph.extractor.lx.extract')
    def test_extract_from_text_json_string_result(self, mock_extract, extraction_config):
        """Test extraction when result is a JSON string."""
        # Some models might return JSON strings directly
        json_result = json.dumps({
            "entities": [
                {"name": "Test Entity", "type": "TEST", "properties": {}}
            ],
            "relationships": []
        })
        
        mock_extract.return_value = json_result
        
        extractor = EntityExtractor(extraction_config)
        result = extractor.extract_from_text("test text", "test_doc")
        
        assert len(result.entities) == 1
        assert result.entities[0].name == "Test Entity"


class TestEntityExtractionFromDocuments:
    """Test cases for batch document extraction."""
    
    @patch('langextract_graph.extractor.lx.extract')
    def test_extract_from_documents_success(self, mock_extract, extraction_config):
        """Test successful batch extraction."""
        # Mock successful extraction for each document
        mock_result = Mock()
        mock_extraction = Mock()
        mock_extraction.text = "sample text"
        mock_extraction.data = {
            "entities": [{"name": "Entity", "type": "TEST", "properties": {}}],
            "relationships": []
        }
        mock_result.extractions = [mock_extraction]
        mock_extract.return_value = mock_result
        
        documents = [
            {"id": "doc1", "title": "Doc 1", "text": "Text 1"},
            {"id": "doc2", "title": "Doc 2", "text": "Text 2"}
        ]
        
        extractor = EntityExtractor(extraction_config)
        results = extractor.extract_from_documents(documents)
        
        assert len(results) == 2
        assert all(len(result.entities) == 1 for result in results)
        assert results[0].document_id == "doc1"
        assert results[1].document_id == "doc2"
        
        # Should have called extract twice
        assert mock_extract.call_count == 2
    
    @patch('langextract_graph.extractor.lx.extract')
    def test_extract_from_documents_skip_empty(self, mock_extract, extraction_config, caplog):
        """Test batch extraction skipping empty documents."""
        documents = [
            {"id": "doc1", "text": "Valid text"},
            {"id": "doc2", "text": ""},  # Empty text
            {"id": "doc3", "text": "   "},  # Whitespace only
            {"id": "doc4", "text": "Another valid text"}
        ]
        
        mock_result = Mock()
        mock_extraction = Mock()
        mock_extraction.text = "sample"
        mock_extraction.data = {"entities": [], "relationships": []}
        mock_result.extractions = [mock_extraction]
        mock_extract.return_value = mock_result
        
        extractor = EntityExtractor(extraction_config)
        results = extractor.extract_from_documents(documents)
        
        # Should only process non-empty documents
        assert len(results) == 2
        assert "Skipping empty document" in caplog.text
        
        # Should only call extract for valid documents
        assert mock_extract.call_count == 2
    
    @patch('langextract_graph.extractor.lx.extract')
    def test_extract_from_documents_partial_failure(self, mock_extract, extraction_config, caplog):
        """Test batch extraction with some failures."""
        documents = [
            {"id": "doc1", "text": "Valid text 1"},
            {"id": "doc2", "text": "Valid text 2"},
            {"id": "doc3", "text": "Valid text 3"}
        ]
        
        # Mock extract to fail on second document
        def extract_side_effect(*args, **kwargs):
            if "Valid text 2" in kwargs.get('text_or_documents', ''):
                raise Exception("Extraction failed")
            
            mock_result = Mock()
            mock_extraction = Mock()
            mock_extraction.text = "sample"
            mock_extraction.data = {"entities": [], "relationships": []}
            mock_result.extractions = [mock_extraction]
            return mock_result
        
        mock_extract.side_effect = extract_side_effect
        
        extractor = EntityExtractor(extraction_config)
        results = extractor.extract_from_documents(documents)
        
        # Should return results for all documents (including failed ones)
        assert len(results) == 3
        
        # Check that failure was logged
        assert "Failed to process document doc2" in caplog.text


class TestExtractionResultParsing:
    """Test cases for parsing extraction results."""
    
    def test_create_entities_from_dict(self, extraction_config):
        """Test creating entities from dictionary data."""
        entities_data = [
            {
                "name": "Apple Inc.",
                "type": "ORGANIZATION",
                "properties": {"founded": 1976},
                "source_text": "Apple Inc.",
                "confidence": 0.95,
                "start_position": 0,
                "end_position": 10
            },
            {
                "name": "Steve Jobs",
                "type": "PERSON",
                "properties": {"role": "Founder"}
            }
        ]
        
        extractor = EntityExtractor(extraction_config)
        entities = extractor._create_entities_from_dict(entities_data)
        
        assert len(entities) == 2
        assert entities[0].name == "Apple Inc."
        assert entities[0].type == "ORGANIZATION"
        assert entities[0].confidence == 0.95
        assert entities[1].name == "Steve Jobs"
        assert entities[1].type == "PERSON"
    
    def test_create_entities_from_dict_invalid_data(self, extraction_config, caplog):
        """Test creating entities from invalid dictionary data."""
        entities_data = [
            {"name": "Valid Entity", "type": "VALID"},
            {"invalid": "data"},  # Missing required fields
            {"name": "", "type": "INVALID"}  # Invalid name
        ]
        
        extractor = EntityExtractor(extraction_config)
        entities = extractor._create_entities_from_dict(entities_data)
        
        # Should create valid entities and skip invalid ones
        assert len(entities) == 1
        assert entities[0].name == "Valid Entity"
        
        # Should log errors for invalid entities
        assert "Error creating entity" in caplog.text
    
    def test_create_relationships_from_dict(self, extraction_config):
        """Test creating relationships from dictionary data."""
        relationships_data = [
            {
                "source_entity": "Steve Jobs",
                "target_entity": "Apple Inc.",
                "relationship_type": "FOUNDED",
                "properties": {"year": 1976},
                "confidence": 0.9
            },
            {
                "source_entity": "Tim Cook",
                "target_entity": "Apple Inc.",
                "relationship_type": "CEO_OF"
            }
        ]
        
        extractor = EntityExtractor(extraction_config)
        relationships = extractor._create_relationships_from_dict(relationships_data)
        
        assert len(relationships) == 2
        assert relationships[0].source_entity == "Steve Jobs"
        assert relationships[0].target_entity == "Apple Inc."
        assert relationships[0].relationship_type == "FOUNDED"
        assert relationships[0].confidence == 0.9
        assert relationships[1].relationship_type == "CEO_OF"
    
    def test_create_relationships_from_dict_invalid_data(self, extraction_config, caplog):
        """Test creating relationships from invalid dictionary data."""
        relationships_data = [
            {
                "source_entity": "Valid Source",
                "target_entity": "Valid Target",
                "relationship_type": "VALID_RELATIONSHIP"
            },
            {
                "invalid": "relationship data"
            },
            {
                "source_entity": "",  # Invalid empty source
                "target_entity": "Target",
                "relationship_type": "INVALID"
            }
        ]
        
        extractor = EntityExtractor(extraction_config)
        relationships = extractor._create_relationships_from_dict(relationships_data)
        
        # Should create valid relationships and skip invalid ones
        assert len(relationships) == 1
        assert relationships[0].source_entity == "Valid Source"
        
        # Should log errors
        assert "Error creating relationship" in caplog.text
    
    def test_parse_extraction_result_complete(self, extraction_config):
        """Test parsing complete extraction result."""
        mock_result = Mock()
        mock_extraction = Mock()
        mock_extraction.text = "Sample text"
        mock_extraction.data = {
            "entities": [
                {"name": "Entity 1", "type": "TYPE1", "properties": {}}
            ],
            "relationships": [
                {
                    "source_entity": "Entity 1",
                    "target_entity": "Entity 2", 
                    "relationship_type": "RELATED"
                }
            ]
        }
        mock_result.extractions = [mock_extraction]
        
        extractor = EntityExtractor(extraction_config)
        result = extractor._parse_extraction_result(
            mock_result, "test_doc", "Test Doc", "Original text"
        )
        
        assert result.document_id == "test_doc"
        assert result.document_title == "Test Doc"
        assert len(result.entities) == 1
        assert len(result.relationships) == 1
        assert result.metadata["original_text_length"] == len("Original text")
        assert result.model_used == "test-model"
    
    def test_parse_extraction_result_error_handling(self, extraction_config, caplog):
        """Test parsing extraction result with errors."""
        # Invalid result structure
        mock_result = Mock()
        mock_result.extractions = None
        
        extractor = EntityExtractor(extraction_config)
        result = extractor._parse_extraction_result(
            mock_result, "test_doc", None, "text"
        )
        
        # Should return empty result without crashing
        assert result.document_id == "test_doc"
        assert len(result.entities) == 0
        assert len(result.relationships) == 0