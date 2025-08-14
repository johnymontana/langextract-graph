"""Pytest configuration and shared fixtures."""

import json
import os
import tempfile
from pathlib import Path
from typing import Dict, List
from unittest.mock import MagicMock, Mock

import pytest
from pydantic import BaseModel

from langextract_graph.models import (
    DgraphConfig,
    Entity,
    ExtractionConfig,
    ExtractedData,
    Relationship,
)


@pytest.fixture
def sample_text() -> str:
    """Sample text for testing."""
    return """
    Apple Inc. was founded by Steve Jobs and Steve Wozniak in Cupertino, California in 1976.
    The company is currently led by CEO Tim Cook, who took over from Jobs in 2011.
    Apple's headquarters, known as Apple Park, is located in Cupertino and houses over 12,000 employees.
    The company develops products like the iPhone, iPad, and Mac computers.
    """


@pytest.fixture
def sample_entities() -> List[Entity]:
    """Sample entities for testing."""
    return [
        Entity(
            name="Apple Inc.",
            type="ORGANIZATION",
            properties={"industry": "Technology", "founded": "1976"},
            source_text="Apple Inc. was founded",
            confidence=0.95,
            start_position=0,
            end_position=10
        ),
        Entity(
            name="Steve Jobs",
            type="PERSON",
            properties={"role": "Founder", "status": "Former CEO"},
            source_text="Steve Jobs",
            confidence=0.98,
            start_position=25,
            end_position=35
        ),
        Entity(
            name="Tim Cook",
            type="PERSON",
            properties={"role": "CEO", "started": "2011"},
            source_text="CEO Tim Cook",
            confidence=0.97,
            start_position=120,
            end_position=128
        ),
        Entity(
            name="Cupertino",
            type="LOCATION",
            properties={"state": "California", "country": "USA"},
            source_text="Cupertino, California",
            confidence=0.92,
            start_position=55,
            end_position=65
        ),
    ]


@pytest.fixture
def sample_relationships() -> List[Relationship]:
    """Sample relationships for testing."""
    return [
        Relationship(
            source_entity="Steve Jobs",
            target_entity="Apple Inc.",
            relationship_type="FOUNDED",
            properties={"year": "1976"},
            confidence=0.95
        ),
        Relationship(
            source_entity="Tim Cook",
            target_entity="Apple Inc.",
            relationship_type="CEO_OF",
            properties={"since": "2011"},
            confidence=0.98
        ),
        Relationship(
            source_entity="Apple Inc.",
            target_entity="Cupertino",
            relationship_type="LOCATED_IN",
            properties={"type": "headquarters"},
            confidence=0.90
        ),
    ]


@pytest.fixture
def sample_extracted_data(sample_entities, sample_relationships) -> ExtractedData:
    """Sample extracted data for testing."""
    return ExtractedData(
        document_id="test_doc_1",
        document_title="Apple Company Overview",
        entities=sample_entities,
        relationships=sample_relationships,
        metadata={"source": "test", "length": 500},
        extraction_timestamp="2024-01-01T10:00:00",
        model_used="test-model"
    )


@pytest.fixture
def extraction_config() -> ExtractionConfig:
    """Sample extraction configuration."""
    return ExtractionConfig(
        model_id="test-model",
        prompt_description="Extract test entities",
        entity_types=["PERSON", "ORGANIZATION", "LOCATION"],
        relationship_types=["FOUNDED", "CEO_OF", "LOCATED_IN"],
        temperature=0.1,
        examples=[
            {
                "text": "Apple was founded by Steve Jobs.",
                "entities": [
                    {"name": "Apple", "type": "ORGANIZATION"},
                    {"name": "Steve Jobs", "type": "PERSON"}
                ],
                "relationships": [
                    {"source": "Steve Jobs", "target": "Apple", "type": "FOUNDED"}
                ]
            }
        ]
    )


@pytest.fixture
def dgraph_config() -> DgraphConfig:
    """Sample Dgraph configuration."""
    return DgraphConfig(
        connection_string="dgraph://localhost:9080",
        alpha_host="localhost",
        alpha_port=9080,
        zero_host="localhost",
        zero_port=5080,
        use_tls=False,
        drop_all=False
    )


@pytest.fixture
def mock_langextract_result():
    """Mock langextract extraction result."""
    mock_extraction = Mock()
    mock_extraction.text = "Apple Inc. was founded by Steve Jobs."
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
            },
            {
                "name": "Steve Jobs",
                "type": "PERSON",
                "properties": {"role": "Founder"},
                "source_text": "Steve Jobs",
                "start_position": 25,
                "end_position": 35,
                "confidence": 0.98
            }
        ],
        "relationships": [
            {
                "source_entity": "Steve Jobs",
                "target_entity": "Apple Inc.",
                "relationship_type": "FOUNDED",
                "confidence": 0.95
            }
        ]
    }
    
    mock_result = Mock()
    mock_result.extractions = [mock_extraction]
    return mock_result


@pytest.fixture
def temp_file_with_content():
    """Create a temporary file with sample content."""
    def _create_temp_file(content: str) -> Path:
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
        temp_file.write(content)
        temp_file.close()
        return Path(temp_file.name)
    
    yield _create_temp_file
    
    # Cleanup is handled by the test that uses this fixture


@pytest.fixture
def temp_directory():
    """Create a temporary directory for testing."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    
    # Cleanup
    import shutil
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def sample_documents() -> List[Dict[str, str]]:
    """Sample documents for batch processing tests."""
    return [
        {
            "id": "doc1",
            "title": "Tech News",
            "text": "Apple Inc. announced a new iPhone. CEO Tim Cook presented the device."
        },
        {
            "id": "doc2",
            "title": "Business News",
            "text": "Microsoft Corporation acquired GitHub. Satya Nadella approved the deal."
        },
        {
            "id": "doc3",
            "title": "Research Paper",
            "text": "MIT researchers published findings on quantum computing. Dr. Smith led the study."
        }
    ]


@pytest.fixture
def mock_dgraph_client():
    """Mock Dgraph client for testing."""
    mock_client = MagicMock()
    mock_client_stub = MagicMock()
    
    # Mock successful connection
    mock_client.txn.return_value.__enter__.return_value = MagicMock()
    mock_client.txn.return_value.__exit__.return_value = None
    
    # Mock query results
    mock_query_result = MagicMock()
    mock_query_result.json = json.dumps({
        "entities": [
            {
                "uid": "0x1",
                "entity.name": "Apple Inc.",
                "entity.type": "ORGANIZATION",
                "entity.properties": '{"industry": "Technology"}',
                "entity.confidence": 0.95
            }
        ]
    })
    
    mock_client.txn.return_value.query.return_value = mock_query_result
    
    # Mock mutation results
    mock_assigned = MagicMock()
    mock_assigned.uids = {"_:entity_0": "0x123", "_:document_0": "0x456"}
    mock_client.txn.return_value.mutate.return_value = mock_assigned
    mock_client.txn.return_value.commit.return_value = mock_assigned
    
    return mock_client, mock_client_stub


@pytest.fixture
def mock_environment_variables(monkeypatch):
    """Set up mock environment variables for testing."""
    test_env_vars = {
        "GOOGLE_API_KEY": "test_google_key",
        "OPENAI_API_KEY": "test_openai_key",
        "DGRAPH_HOST": "localhost",
        "DGRAPH_PORT": "9080",
        "LOG_LEVEL": "DEBUG"
    }
    
    for key, value in test_env_vars.items():
        monkeypatch.setenv(key, value)
    
    yield test_env_vars


@pytest.fixture(scope="session")
def integration_dgraph_available():
    """Check if Dgraph is available for integration tests."""
    try:
        import requests
        response = requests.get("http://localhost:8080/health", timeout=2)
        return response.status_code == 200
    except:
        return False


@pytest.fixture
def mock_langextract_extract(monkeypatch):
    """Mock the langextract.extract function."""
    def mock_extract(text_or_documents, prompt_description, examples, model_id, **kwargs):
        # Simulate extraction results based on input
        mock_result = Mock()
        mock_extraction = Mock()
        
        if "Apple" in text_or_documents:
            mock_extraction.text = text_or_documents
            mock_extraction.data = {
                "entities": [
                    {"name": "Apple Inc.", "type": "ORGANIZATION", "properties": {}},
                    {"name": "Steve Jobs", "type": "PERSON", "properties": {}}
                ],
                "relationships": [
                    {"source_entity": "Steve Jobs", "target_entity": "Apple Inc.", "relationship_type": "FOUNDED"}
                ]
            }
        else:
            mock_extraction.text = text_or_documents
            mock_extraction.data = {
                "entities": [],
                "relationships": []
            }
        
        mock_result.extractions = [mock_extraction]
        return mock_result
    
    import langextract_graph.extractor
    monkeypatch.setattr(langextract_graph.extractor, "lx", Mock())
    monkeypatch.setattr(langextract_graph.extractor.lx, "extract", mock_extract)
    
    return mock_extract


# Pytest marks for different test categories
def pytest_configure(config):
    """Configure custom pytest marks."""
    config.addinivalue_line(
        "markers", "unit: mark test as a unit test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as an integration test"
    )
    config.addinivalue_line(
        "markers", "slow: mark test as slow running"
    )
    config.addinivalue_line(
        "markers", "requires_dgraph: mark test as requiring Dgraph connection"
    )
    config.addinivalue_line(
        "markers", "requires_api_key: mark test as requiring API key"
    )


# Helper functions for tests
class TestHelpers:
    """Helper functions for tests."""
    
    @staticmethod
    def assert_entity_equal(entity1: Entity, entity2: Entity, ignore_uid: bool = True):
        """Assert two entities are equal, optionally ignoring UID."""
        if ignore_uid:
            entity1_dict = entity1.dict()
            entity2_dict = entity2.dict()
            entity1_dict.pop('uid', None)
            entity2_dict.pop('uid', None)
            assert entity1_dict == entity2_dict
        else:
            assert entity1 == entity2
    
    @staticmethod
    def assert_relationship_equal(rel1: Relationship, rel2: Relationship, ignore_uid: bool = True):
        """Assert two relationships are equal, optionally ignoring UID."""
        if ignore_uid:
            rel1_dict = rel1.dict()
            rel2_dict = rel2.dict()
            rel1_dict.pop('uid', None)
            rel2_dict.pop('uid', None)
            assert rel1_dict == rel2_dict
        else:
            assert rel1 == rel2


@pytest.fixture
def test_helpers():
    """Provide test helper functions."""
    return TestHelpers()