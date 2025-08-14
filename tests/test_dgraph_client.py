"""Unit tests for Dgraph client."""

import json
from unittest.mock import MagicMock, Mock, patch

import pytest
from pydgraph import DgraphClientStub

from langextract_graph.dgraph_client import DgraphClient
from langextract_graph.models import DgraphConfig, Entity, ExtractedData, Relationship


class TestDgraphClientInitialization:
    """Test cases for DgraphClient initialization."""
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_client_initialization_success(self, mock_stub_class, mock_client_class, dgraph_config):
        """Test successful client initialization."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock successful connection test
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        
        # Mock successful schema setup
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        assert client.config == dgraph_config
        assert client.client_stub == mock_stub
        assert client.client == mock_client
        
        # Verify stub was created with correct address
        mock_stub_class.assert_called_once_with(
            addr="localhost:9080",
            use_tls=False
        )
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_client_initialization_with_connection_string(self, mock_stub_class, mock_client_class):
        """Test client initialization with connection string parsing."""
        config = DgraphConfig(connection_string="dgraph://custom-host:9999")
        
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock successful operations
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(config)
        
        # Should parse connection string correctly
        mock_stub_class.assert_called_once_with(
            addr="custom-host:9999",
            use_tls=False
        )
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_client_initialization_connection_failure(self, mock_stub_class, dgraph_config):
        """Test client initialization with connection failure."""
        mock_stub_class.side_effect = Exception("Connection failed")
        
        with pytest.raises(Exception, match="Connection failed"):
            DgraphClient(dgraph_config)
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_client_initialization_test_connection_failure(self, mock_stub_class, mock_client_class, dgraph_config):
        """Test client initialization with connection test failure."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock connection test failure
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.side_effect = Exception("Query failed")
        
        with pytest.raises(Exception, match="Query failed"):
            DgraphClient(dgraph_config)


class TestDgraphSchemaSetup:
    """Test cases for Dgraph schema setup."""
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_setup_schema_success(self, mock_stub_class, mock_client_class, dgraph_config):
        """Test successful schema setup."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock successful operations
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Verify schema was set up
        mock_client.alter.assert_called()
        alter_call = mock_client.alter.call_args[0][0]
        assert "type Entity" in alter_call.schema
        assert "type Document" in alter_call.schema
        assert "entity.name" in alter_call.schema
        assert "document.id" in alter_call.schema
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_setup_schema_failure(self, mock_stub_class, mock_client_class, dgraph_config):
        """Test schema setup failure."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock successful connection test
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        
        # Mock schema setup failure
        mock_client.alter.side_effect = Exception("Schema error")
        
        with pytest.raises(Exception, match="Schema error"):
            DgraphClient(dgraph_config)


class TestDgraphDropAll:
    """Test cases for drop all functionality."""
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_drop_all_enabled(self, mock_stub_class, mock_client_class):
        """Test drop all when enabled in config."""
        config = DgraphConfig(drop_all=True)
        
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock successful operations
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(config)
        client.drop_all()
        
        # Should call alter twice: once for drop_all, once for schema setup
        assert mock_client.alter.call_count == 3  # init + drop_all + re-setup schema
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_drop_all_disabled(self, mock_stub_class, mock_client_class, dgraph_config, caplog):
        """Test drop all when disabled in config."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock successful operations
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        client.drop_all()
        
        # Should warn and not drop
        assert "Drop all is disabled" in caplog.text
        # Only one alter call for schema setup during init
        assert mock_client.alter.call_count == 1


class TestEntityStorage:
    """Test cases for storing entities."""
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_store_entities_new(self, mock_stub_class, mock_client_class, dgraph_config, sample_entities):
        """Test storing new entities."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock successful initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Mock transaction for entity storage
        mock_storage_txn = Mock()
        
        # Mock find existing entity (return None for new entities)
        mock_storage_txn.query.return_value = Mock(json='{"entities":[]}')
        
        # Mock mutation response
        mock_assigned = Mock()
        mock_assigned.uids = {
            "_:entity_0": "0x123",
            "_:entity_1": "0x124",
            "_:entity_2": "0x125",
            "_:entity_3": "0x126"
        }
        mock_storage_txn.mutate.return_value = mock_assigned
        
        # Test the storage method
        entity_uids = client._store_entities(mock_storage_txn, sample_entities)
        
        assert len(entity_uids) == 4
        assert "Apple Inc." in entity_uids
        assert "Steve Jobs" in entity_uids
        assert "Tim Cook" in entity_uids
        assert "Cupertino" in entity_uids
        
        # Should have called mutate for each entity
        assert mock_storage_txn.mutate.call_count == 4
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_store_entities_existing(self, mock_stub_class, mock_client_class, dgraph_config):
        """Test storing entities that already exist."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Mock transaction
        mock_storage_txn = Mock()
        
        # Mock finding existing entity
        mock_storage_txn.query.return_value = Mock(
            json='{"entities":[{"uid":"0x999"}]}'
        )
        
        entities = [Entity(name="Existing Entity", type="TEST")]
        entity_uids = client._store_entities(mock_storage_txn, entities)
        
        # Should return existing UID
        assert entity_uids["Existing Entity"] == "0x999"
        
        # Should not call mutate for existing entity
        mock_storage_txn.mutate.assert_not_called()


class TestRelationshipStorage:
    """Test cases for storing relationships."""
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_store_relationships(self, mock_stub_class, mock_client_class, dgraph_config, sample_relationships):
        """Test storing relationships."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Mock transaction
        mock_storage_txn = Mock()
        
        # Mock entity UIDs
        entity_uids = {
            "Apple Inc.": "0x123",
            "Steve Jobs": "0x124", 
            "Tim Cook": "0x125",
            "Cupertino": "0x126"
        }
        
        client._store_relationships(mock_storage_txn, sample_relationships, entity_uids)
        
        # Should mutate for each relationship
        assert mock_storage_txn.mutate.call_count == 3
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_store_relationships_missing_entities(self, mock_stub_class, mock_client_class, dgraph_config, caplog):
        """Test storing relationships with missing entity UIDs."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Mock transaction
        mock_storage_txn = Mock()
        
        # Incomplete entity UIDs
        entity_uids = {"Steve Jobs": "0x124"}  # Missing "Apple Inc."
        
        relationships = [
            Relationship(
                source_entity="Steve Jobs",
                target_entity="Apple Inc.",  # Missing UID
                relationship_type="FOUNDED"
            )
        ]
        
        client._store_relationships(mock_storage_txn, relationships, entity_uids)
        
        # Should skip and warn
        assert "Skipping relationship" in caplog.text
        mock_storage_txn.mutate.assert_not_called()


class TestFullDataStorage:
    """Test cases for storing complete extracted data."""
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_store_extracted_data_success(self, mock_stub_class, mock_client_class, dgraph_config, sample_extracted_data):
        """Test successful storage of extracted data."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Mock storage transaction
        mock_storage_txn = Mock()
        mock_client.txn.return_value = mock_storage_txn
        
        # Mock existing entity queries (return none)
        mock_storage_txn.query.return_value = Mock(json='{"entities":[]}')
        
        # Mock mutation responses
        mock_assigned = Mock()
        mock_assigned.uids = {
            "_:entity_0": "0x123",
            "_:entity_1": "0x124",
            "_:entity_2": "0x125", 
            "_:entity_3": "0x126",
            "_:document_0": "0x999"
        }
        mock_storage_txn.mutate.return_value = mock_assigned
        mock_storage_txn.commit.return_value = mock_assigned
        
        result = client.store_extracted_data(sample_extracted_data)
        
        assert "document_uid" in result
        assert "entity_uids" in result
        assert result["document_uid"] == "0x999"
        assert len(result["entity_uids"]) == 4
        
        # Should have committed the transaction
        mock_storage_txn.commit.assert_called_once()
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_store_extracted_data_failure(self, mock_stub_class, mock_client_class, dgraph_config, sample_extracted_data):
        """Test storage failure handling."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Mock storage transaction failure
        mock_storage_txn = Mock()
        mock_client.txn.return_value = mock_storage_txn
        mock_storage_txn.query.side_effect = Exception("Storage error")
        
        with pytest.raises(Exception, match="Storage error"):
            client.store_extracted_data(sample_extracted_data)
        
        # Should discard transaction on error
        mock_storage_txn.discard.assert_called()


class TestQueryOperations:
    """Test cases for querying operations."""
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_query_entities_all(self, mock_stub_class, mock_client_class, dgraph_config):
        """Test querying all entities."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Mock query transaction
        mock_query_txn = Mock()
        mock_client.txn.return_value = mock_query_txn
        
        # Mock query response
        mock_query_result = Mock()
        mock_query_result.json = json.dumps({
            "entities": [
                {
                    "uid": "0x123",
                    "entity.name": "Apple Inc.",
                    "entity.type": "ORGANIZATION",
                    "entity.properties": '{"industry":"Technology"}',
                    "entity.confidence": 0.95
                }
            ]
        })
        mock_query_txn.query.return_value = mock_query_result
        
        entities = client.query_entities()
        
        assert len(entities) == 1
        assert entities[0]["entity.name"] == "Apple Inc."
        assert entities[0]["entity.type"] == "ORGANIZATION"
        
        # Should discard read-only transaction
        mock_query_txn.discard.assert_called()
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_query_entities_by_type(self, mock_stub_class, mock_client_class, dgraph_config):
        """Test querying entities by type."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Mock query
        mock_query_txn = Mock()
        mock_client.txn.return_value = mock_query_txn
        mock_query_txn.query.return_value = Mock(json='{"entities":[]}')
        
        client.query_entities(entity_type="PERSON", limit=50)
        
        # Check query was called with correct parameters
        query_call = mock_query_txn.query.call_args[0][0]
        assert 'eq(entity.type, "PERSON")' in query_call
        assert "first: 50" in query_call
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_query_entities_error(self, mock_stub_class, mock_client_class, dgraph_config, caplog):
        """Test query error handling."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Mock query failure
        mock_query_txn = Mock()
        mock_client.txn.return_value = mock_query_txn
        mock_query_txn.query.side_effect = Exception("Query failed")
        
        entities = client.query_entities()
        
        # Should return empty list and log error
        assert entities == []
        assert "Failed to query entities" in caplog.text


class TestUtilityMethods:
    """Test cases for utility methods."""
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_normalize_predicate_name(self, mock_stub_class, mock_client_class, dgraph_config):
        """Test predicate name normalization."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        
        # Test normalization
        assert client._normalize_predicate_name("WORKS FOR") == "works_for"
        assert client._normalize_predicate_name("CEO-OF") == "ceo_of"
        assert client._normalize_predicate_name("Founded By") == "founded_by"
        assert client._normalize_predicate_name("@#$%") == "related_to"  # Invalid chars
        assert client._normalize_predicate_name("") == "related_to"  # Empty
    
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClient')
    @patch('langextract_graph.dgraph_client.pydgraph.DgraphClientStub')
    def test_client_close(self, mock_stub_class, mock_client_class, dgraph_config):
        """Test client close method."""
        mock_stub = Mock()
        mock_client = Mock()
        mock_stub_class.return_value = mock_stub
        mock_client_class.return_value = mock_client
        
        # Mock initialization
        mock_txn = Mock()
        mock_client.txn.return_value = mock_txn
        mock_txn.query.return_value = Mock(json='{"q":[{"count":0}]}')
        mock_client.alter.return_value = None
        
        client = DgraphClient(dgraph_config)
        client.close()
        
        # Should close the client stub
        mock_stub.close.assert_called_once()