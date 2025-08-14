"""Integration tests for the extraction pipeline."""

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from langextract_graph.pipeline import ExtractionPipeline
from langextract_graph.models import DgraphConfig, ExtractionConfig


class TestPipelineInitialization:
    """Test cases for pipeline initialization."""
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_pipeline_initialization(self, mock_extractor_class, mock_dgraph_class, extraction_config, dgraph_config):
        """Test successful pipeline initialization."""
        mock_extractor = Mock()
        mock_dgraph = Mock()
        mock_extractor_class.return_value = mock_extractor
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        
        assert pipeline.extraction_config == extraction_config
        assert pipeline.dgraph_config == dgraph_config
        assert pipeline.extractor == mock_extractor
        assert pipeline.dgraph_client == mock_dgraph
        
        # Verify components were initialized with correct configs
        mock_extractor_class.assert_called_once_with(extraction_config)
        mock_dgraph_class.assert_called_once_with(dgraph_config)


class TestSingleTextProcessing:
    """Test cases for processing single text documents."""
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_process_text_success(self, mock_extractor_class, mock_dgraph_class, 
                                 extraction_config, dgraph_config, sample_extracted_data):
        """Test successful text processing."""
        # Mock extractor
        mock_extractor = Mock()
        mock_extractor.extract_from_text.return_value = sample_extracted_data
        mock_extractor_class.return_value = mock_extractor
        
        # Mock Dgraph client
        mock_dgraph = Mock()
        mock_dgraph.store_extracted_data.return_value = {
            "document_uid": "0x999",
            "entity_uids": {"Apple Inc.": "0x123", "Steve Jobs": "0x124"},
            "commit_response": "success"
        }
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        result = pipeline.process_text("Sample text", "test_doc", "Test Document")
        
        assert result["success"] is True
        assert result["document_id"] == "test_doc"
        assert result["extracted_entities"] == len(sample_extracted_data.entities)
        assert result["extracted_relationships"] == len(sample_extracted_data.relationships)
        assert "storage_result" in result
        assert "extracted_data" in result
        
        # Verify method calls
        mock_extractor.extract_from_text.assert_called_once_with(
            "Sample text", "test_doc", "Test Document"
        )
        mock_dgraph.store_extracted_data.assert_called_once_with(sample_extracted_data)
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_process_text_extraction_failure(self, mock_extractor_class, mock_dgraph_class,
                                           extraction_config, dgraph_config):
        """Test text processing with extraction failure."""
        # Mock extractor failure
        mock_extractor = Mock()
        mock_extractor.extract_from_text.side_effect = Exception("Extraction failed")
        mock_extractor_class.return_value = mock_extractor
        
        mock_dgraph = Mock()
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        result = pipeline.process_text("Sample text", "test_doc")
        
        assert result["success"] is False
        assert result["document_id"] == "test_doc"
        assert result["extracted_entities"] == 0
        assert result["extracted_relationships"] == 0
        assert "Extraction failed" in result["error"]
        
        # Dgraph should not be called on extraction failure
        mock_dgraph.store_extracted_data.assert_not_called()
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_process_text_storage_failure(self, mock_extractor_class, mock_dgraph_class,
                                        extraction_config, dgraph_config, sample_extracted_data):
        """Test text processing with storage failure."""
        # Mock successful extraction
        mock_extractor = Mock()
        mock_extractor.extract_from_text.return_value = sample_extracted_data
        mock_extractor_class.return_value = mock_extractor
        
        # Mock storage failure
        mock_dgraph = Mock()
        mock_dgraph.store_extracted_data.side_effect = Exception("Storage failed")
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        result = pipeline.process_text("Sample text", "test_doc")
        
        assert result["success"] is False
        assert result["document_id"] == "test_doc"
        assert "Storage failed" in result["error"]


class TestFileProcessing:
    """Test cases for file processing."""
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_process_file_success(self, mock_extractor_class, mock_dgraph_class,
                                 extraction_config, dgraph_config, sample_extracted_data):
        """Test successful file processing."""
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("Test file content")
            temp_file_path = f.name
        
        try:
            # Mock components
            mock_extractor = Mock()
            mock_extractor.extract_from_text.return_value = sample_extracted_data
            mock_extractor_class.return_value = mock_extractor
            
            mock_dgraph = Mock()
            mock_dgraph.store_extracted_data.return_value = {"document_uid": "0x999"}
            mock_dgraph_class.return_value = mock_dgraph
            
            pipeline = ExtractionPipeline(extraction_config, dgraph_config)
            result = pipeline.process_file(temp_file_path, "custom_doc_id")
            
            assert result["success"] is True
            assert result["document_id"] == "custom_doc_id"
            
            # Verify extraction was called with file content
            mock_extractor.extract_from_text.assert_called_once_with(
                "Test file content", "custom_doc_id", Path(temp_file_path).name
            )
        finally:
            # Cleanup
            Path(temp_file_path).unlink()
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_process_file_not_found(self, mock_extractor_class, mock_dgraph_class,
                                   extraction_config, dgraph_config):
        """Test file processing with non-existent file."""
        mock_extractor_class.return_value = Mock()
        mock_dgraph_class.return_value = Mock()
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        result = pipeline.process_file("/non/existent/file.txt")
        
        assert result["success"] is False
        assert "File processing error" in result["error"]
    
    @patch('langextract_graph.pipeline.DgraphClient') 
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_process_file_default_doc_id(self, mock_extractor_class, mock_dgraph_class,
                                        extraction_config, dgraph_config, sample_extracted_data):
        """Test file processing with default document ID."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("Content")
            temp_file_path = f.name
        
        try:
            mock_extractor = Mock()
            mock_extractor.extract_from_text.return_value = sample_extracted_data
            mock_extractor_class.return_value = mock_extractor
            
            mock_dgraph = Mock()
            mock_dgraph.store_extracted_data.return_value = {}
            mock_dgraph_class.return_value = mock_dgraph
            
            pipeline = ExtractionPipeline(extraction_config, dgraph_config)
            result = pipeline.process_file(temp_file_path)  # No custom doc_id
            
            assert result["success"] is True
            assert result["document_id"] == temp_file_path  # Should use file path
        finally:
            Path(temp_file_path).unlink()


class TestBatchProcessing:
    """Test cases for batch document processing."""
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_process_documents_success(self, mock_extractor_class, mock_dgraph_class,
                                     extraction_config, dgraph_config, sample_documents, sample_extracted_data):
        """Test successful batch processing."""
        # Mock extractor to return different results for each document
        mock_extractor = Mock()
        results = []
        for i, doc in enumerate(sample_documents):
            result = sample_extracted_data.copy()
            result.document_id = doc["id"]
            result.entities = result.entities[:i+1]  # Different number of entities
            results.append(result)
        
        mock_extractor.extract_from_text.side_effect = results
        mock_extractor_class.return_value = mock_extractor
        
        mock_dgraph = Mock()
        mock_dgraph.store_extracted_data.return_value = {"document_uid": "0x999"}
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        batch_results = pipeline.process_documents(sample_documents)
        
        assert len(batch_results) == 3
        assert all(result["success"] for result in batch_results)
        assert batch_results[0]["document_id"] == "doc1"
        assert batch_results[1]["document_id"] == "doc2"
        assert batch_results[2]["document_id"] == "doc3"
        
        # Should have called extract for each document
        assert mock_extractor.extract_from_text.call_count == 3
        assert mock_dgraph.store_extracted_data.call_count == 3
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_process_documents_with_empty_documents(self, mock_extractor_class, mock_dgraph_class,
                                                  extraction_config, dgraph_config, caplog):
        """Test batch processing with empty documents."""
        documents = [
            {"id": "doc1", "text": "Valid text"},
            {"id": "doc2", "text": ""},  # Empty
            {"id": "doc3"},  # No text field
            {"id": "doc4", "text": "   "}  # Whitespace only
        ]
        
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        mock_dgraph = Mock()
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        results = pipeline.process_documents(documents)
        
        assert len(results) == 4
        assert results[0]["success"] is True  # Valid document
        assert results[1]["success"] is False  # Empty text
        assert results[2]["success"] is False  # No text
        assert results[3]["success"] is False  # Whitespace only
        
        # Should only process valid document
        mock_extractor.extract_from_text.assert_called_once()
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_process_documents_partial_failures(self, mock_extractor_class, mock_dgraph_class,
                                               extraction_config, dgraph_config, sample_documents):
        """Test batch processing with some failures."""
        # Mock extractor to fail on second document
        mock_extractor = Mock()
        
        def extract_side_effect(text, doc_id, doc_title=None):
            if doc_id == "doc2":
                raise Exception("Extraction failed for doc2")
            # Return minimal result for others
            from langextract_graph.models import ExtractedData
            return ExtractedData(document_id=doc_id, entities=[], relationships=[])
        
        mock_extractor.extract_from_text.side_effect = extract_side_effect
        mock_extractor_class.return_value = mock_extractor
        
        mock_dgraph = Mock()
        mock_dgraph.store_extracted_data.return_value = {}
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        results = pipeline.process_documents(sample_documents)
        
        assert len(results) == 3
        assert results[0]["success"] is True   # doc1
        assert results[1]["success"] is False  # doc2 (failed)
        assert results[2]["success"] is True   # doc3
        
        # Should have tried to extract from all documents
        assert mock_extractor.extract_from_text.call_count == 3


class TestExtractionStatistics:
    """Test cases for extraction statistics."""
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_get_extraction_stats_success(self, mock_extractor_class, mock_dgraph_class,
                                        extraction_config, dgraph_config):
        """Test getting extraction statistics."""
        mock_entities = [
            {"uid": "0x1", "entity.name": "Apple", "entity.type": "ORGANIZATION"},
            {"uid": "0x2", "entity.name": "Steve", "entity.type": "PERSON"},
            {"uid": "0x3", "entity.name": "Google", "entity.type": "ORGANIZATION"},
            {"uid": "0x4", "entity.name": "California", "entity.type": "LOCATION"},
        ]
        
        mock_extractor_class.return_value = Mock()
        
        mock_dgraph = Mock()
        mock_dgraph.query_entities.return_value = mock_entities
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        stats = pipeline.get_extraction_stats()
        
        assert stats["total_entities"] == 4
        assert stats["entity_types"]["ORGANIZATION"] == 2
        assert stats["entity_types"]["PERSON"] == 1
        assert stats["entity_types"]["LOCATION"] == 1
        assert len(stats["top_entities"]) == 4
        
        # Should query with reasonable limit
        mock_dgraph.query_entities.assert_called_once_with(limit=1000)
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_get_extraction_stats_error(self, mock_extractor_class, mock_dgraph_class,
                                      extraction_config, dgraph_config):
        """Test getting extraction statistics with error."""
        mock_extractor_class.return_value = Mock()
        
        mock_dgraph = Mock()
        mock_dgraph.query_entities.side_effect = Exception("Query failed")
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        stats = pipeline.get_extraction_stats()
        
        assert stats["total_entities"] == 0
        assert stats["entity_types"] == {}
        assert stats["top_entities"] == []
        assert "error" in stats
        assert "Query failed" in stats["error"]


class TestPipelineContextManager:
    """Test cases for pipeline context manager functionality."""
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_context_manager_usage(self, mock_extractor_class, mock_dgraph_class,
                                  extraction_config, dgraph_config):
        """Test pipeline as context manager."""
        mock_extractor = Mock()
        mock_extractor_class.return_value = mock_extractor
        
        mock_dgraph = Mock()
        mock_dgraph_class.return_value = mock_dgraph
        
        with ExtractionPipeline(extraction_config, dgraph_config) as pipeline:
            assert pipeline is not None
            assert pipeline.extractor == mock_extractor
            assert pipeline.dgraph_client == mock_dgraph
        
        # Should close the pipeline
        mock_dgraph.close.assert_called_once()
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_manual_close(self, mock_extractor_class, mock_dgraph_class,
                         extraction_config, dgraph_config):
        """Test manual pipeline close."""
        mock_extractor_class.return_value = Mock()
        mock_dgraph = Mock()
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        pipeline.close()
        
        mock_dgraph.close.assert_called_once()


class TestPipelineIntegrationScenarios:
    """Integration test scenarios combining multiple pipeline operations."""
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_end_to_end_workflow(self, mock_extractor_class, mock_dgraph_class,
                                extraction_config, dgraph_config, sample_text, sample_extracted_data):
        """Test complete end-to-end workflow."""
        # Mock extractor
        mock_extractor = Mock()
        mock_extractor.extract_from_text.return_value = sample_extracted_data
        mock_extractor_class.return_value = mock_extractor
        
        # Mock Dgraph
        mock_dgraph = Mock()
        mock_dgraph.store_extracted_data.return_value = {
            "document_uid": "0x999",
            "entity_uids": {"Apple Inc.": "0x123"}
        }
        mock_dgraph.query_entities.return_value = [
            {"uid": "0x123", "entity.name": "Apple Inc.", "entity.type": "ORGANIZATION"}
        ]
        mock_dgraph_class.return_value = mock_dgraph
        
        with ExtractionPipeline(extraction_config, dgraph_config) as pipeline:
            # Process text
            result = pipeline.process_text(sample_text, "test_doc", "Test Document")
            assert result["success"] is True
            
            # Get statistics
            stats = pipeline.get_extraction_stats()
            assert stats["total_entities"] == 1
            
            # Process file (create temp file)
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
                f.write(sample_text)
                temp_file = f.name
            
            try:
                file_result = pipeline.process_file(temp_file)
                assert file_result["success"] is True
            finally:
                Path(temp_file).unlink()
        
        # Verify all operations were performed
        assert mock_extractor.extract_from_text.call_count == 2
        assert mock_dgraph.store_extracted_data.call_count == 2
        mock_dgraph.query_entities.assert_called_once()
        mock_dgraph.close.assert_called_once()
    
    @patch('langextract_graph.pipeline.DgraphClient')
    @patch('langextract_graph.pipeline.EntityExtractor')
    def test_resilient_batch_processing(self, mock_extractor_class, mock_dgraph_class,
                                       extraction_config, dgraph_config):
        """Test that batch processing is resilient to individual failures."""
        documents = [
            {"id": "success1", "text": "Valid document 1"},
            {"id": "fail1", "text": "This will fail"},
            {"id": "success2", "text": "Valid document 2"},
            {"id": "fail2", "text": "This will also fail"},
            {"id": "success3", "text": "Valid document 3"}
        ]
        
        # Mock extractor with specific failures
        mock_extractor = Mock()
        
        def extract_side_effect(text, doc_id, doc_title=None):
            if "fail" in doc_id:
                raise Exception(f"Extraction failed for {doc_id}")
            
            from langextract_graph.models import ExtractedData, Entity
            return ExtractedData(
                document_id=doc_id,
                entities=[Entity(name=f"Entity from {doc_id}", type="TEST")],
                relationships=[]
            )
        
        mock_extractor.extract_from_text.side_effect = extract_side_effect
        mock_extractor_class.return_value = mock_extractor
        
        # Mock Dgraph to occasionally fail storage
        mock_dgraph = Mock()
        
        def storage_side_effect(extracted_data):
            if extracted_data.document_id == "success2":
                raise Exception("Storage failed for success2")
            return {"document_uid": "0x999"}
        
        mock_dgraph.store_extracted_data.side_effect = storage_side_effect
        mock_dgraph_class.return_value = mock_dgraph
        
        pipeline = ExtractionPipeline(extraction_config, dgraph_config)
        results = pipeline.process_documents(documents)
        
        # Should have results for all documents
        assert len(results) == 5
        
        # Check specific results
        result_by_id = {r["document_id"]: r for r in results}
        assert result_by_id["success1"]["success"] is True
        assert result_by_id["fail1"]["success"] is False
        assert result_by_id["success2"]["success"] is False  # Storage failed
        assert result_by_id["fail2"]["success"] is False
        assert result_by_id["success3"]["success"] is True
        
        # Should have tried extraction for all valid documents
        assert mock_extractor.extract_from_text.call_count == 5