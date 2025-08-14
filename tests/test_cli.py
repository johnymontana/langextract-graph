"""Tests for CLI functionality."""

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from click.testing import CliRunner

from langextract_graph.cli import main
from langextract_graph.models import ExtractedData, Entity, Relationship


class TestCLIMain:
    """Test cases for main CLI command."""
    
    def test_main_help(self):
        """Test main command help."""
        runner = CliRunner()
        result = runner.invoke(main, ['--help'])
        
        assert result.exit_code == 0
        assert "LangExtract Graph" in result.output
        assert "Extract entities from documents" in result.output
    
    def test_main_verbose_flag(self):
        """Test verbose flag affects logging."""
        runner = CliRunner()
        result = runner.invoke(main, ['--verbose', '--help'])
        
        assert result.exit_code == 0


class TestCLIExtractCommand:
    """Test cases for extract command."""
    
    @patch('langextract_graph.cli.ExtractionPipeline')
    def test_extract_text_success(self, mock_pipeline_class):
        """Test successful text extraction via CLI."""
        # Mock pipeline
        mock_pipeline = Mock()
        mock_pipeline.__enter__.return_value = mock_pipeline
        mock_pipeline.__exit__.return_value = None
        mock_pipeline.process_text.return_value = {
            "success": True,
            "document_id": "text_input",
            "extracted_entities": 2,
            "extracted_relationships": 1,
            "extracted_data": ExtractedData(
                document_id="text_input",
                entities=[
                    Entity(name="Apple", type="ORGANIZATION"),
                    Entity(name="Steve Jobs", type="PERSON")
                ],
                relationships=[
                    Relationship(source_entity="Steve Jobs", target_entity="Apple", relationship_type="FOUNDED")
                ]
            )
        }
        mock_pipeline_class.return_value = mock_pipeline
        
        runner = CliRunner()
        result = runner.invoke(main, [
            'extract',
            '--text', 'Apple was founded by Steve Jobs',
            '--model', 'test-model',
            '--entity-types', 'PERSON,ORGANIZATION',
            '--relationship-types', 'FOUNDED'
        ])
        
        assert result.exit_code == 0
        assert "Document processed successfully" in result.output
        assert "Entities extracted: 2" in result.output
        assert "Relationships extracted: 1" in result.output
        
        # Verify pipeline was called correctly
        mock_pipeline.process_text.assert_called_once()
    
    def test_extract_text_dry_run(self):
        """Test extract with dry-run flag."""
        with patch('langextract_graph.cli.EntityExtractor') as mock_extractor_class:
            mock_extractor = Mock()
            mock_extractor.extract_from_text.return_value = ExtractedData(
                document_id="text_input",
                entities=[Entity(name="Test", type="TEST")],
                relationships=[]
            )
            mock_extractor_class.return_value = mock_extractor
            
            runner = CliRunner()
            result = runner.invoke(main, [
                'extract',
                '--text', 'Test text',
                '--dry-run'
            ])
            
            assert result.exit_code == 0
            assert "Extracted 1 entities" in result.output
    
    def test_extract_file_success(self):
        """Test successful file extraction."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("Test file content for extraction")
            temp_file = f.name
        
        try:
            with patch('langextract_graph.cli.ExtractionPipeline') as mock_pipeline_class:
                mock_pipeline = Mock()
                mock_pipeline.__enter__.return_value = mock_pipeline
                mock_pipeline.__exit__.return_value = None
                mock_pipeline.process_file.return_value = {
                    "success": True,
                    "document_id": "test_file",
                    "extracted_entities": 1,
                    "extracted_relationships": 0
                }
                mock_pipeline_class.return_value = mock_pipeline
                
                runner = CliRunner()
                result = runner.invoke(main, [
                    'extract',
                    '--file', temp_file,
                    '--model', 'test-model'
                ])
                
                assert result.exit_code == 0
                assert "Document processed successfully" in result.output
                mock_pipeline.process_file.assert_called_once_with(temp_file)
        finally:
            Path(temp_file).unlink()
    
    def test_extract_missing_input(self):
        """Test extract command with missing input."""
        runner = CliRunner()
        result = runner.invoke(main, ['extract'])
        
        assert result.exit_code == 0  # Click doesn't exit with error for this
        assert "Either --text or --file must be provided" in result.output
    
    def test_extract_with_output_file(self):
        """Test extract command with output file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            output_file = f.name
        
        try:
            with patch('langextract_graph.cli.ExtractionPipeline') as mock_pipeline_class:
                mock_pipeline = Mock()
                mock_pipeline.__enter__.return_value = mock_pipeline
                mock_pipeline.__exit__.return_value = None
                mock_pipeline.process_text.return_value = {
                    "success": True,
                    "document_id": "text_input",
                    "extracted_entities": 1,
                    "extracted_relationships": 0
                }
                mock_pipeline_class.return_value = mock_pipeline
                
                runner = CliRunner()
                result = runner.invoke(main, [
                    'extract',
                    '--text', 'Test text',
                    '--output', output_file
                ])
                
                assert result.exit_code == 0
                assert f"Results saved to {output_file}" in result.output
                
                # Check file was created and contains results
                assert Path(output_file).exists()
        finally:
            Path(output_file).unlink(missing_ok=True)
    
    @patch('langextract_graph.cli.ExtractionPipeline')
    def test_extract_processing_failure(self, mock_pipeline_class):
        """Test extract command with processing failure."""
        mock_pipeline = Mock()
        mock_pipeline.__enter__.return_value = mock_pipeline
        mock_pipeline.__exit__.return_value = None
        mock_pipeline.process_text.return_value = {
            "success": False,
            "document_id": "text_input",
            "error": "Processing failed",
            "extracted_entities": 0,
            "extracted_relationships": 0
        }
        mock_pipeline_class.return_value = mock_pipeline
        
        runner = CliRunner()
        result = runner.invoke(main, [
            'extract',
            '--text', 'Test text'
        ])
        
        assert result.exit_code == 0
        assert "Failed to process document: Processing failed" in result.output
    
    def test_extract_custom_parameters(self):
        """Test extract with custom parameters."""
        with patch('langextract_graph.cli.ExtractionPipeline') as mock_pipeline_class:
            mock_pipeline = Mock()
            mock_pipeline.__enter__.return_value = mock_pipeline
            mock_pipeline.__exit__.return_value = None
            mock_pipeline.process_text.return_value = {
                "success": True,
                "document_id": "text_input",
                "extracted_entities": 1,
                "extracted_relationships": 0
            }
            mock_pipeline_class.return_value = mock_pipeline
            
            runner = CliRunner()
            result = runner.invoke(main, [
                'extract',
                '--text', 'Test text',
                '--model', 'custom-model',
                '--dgraph-host', 'custom-host',
                '--dgraph-port', '9999',
                '--entity-types', 'CUSTOM_ENTITY',
                '--relationship-types', 'CUSTOM_RELATION',
                '--prompt', 'Custom extraction prompt'
            ])
            
            assert result.exit_code == 0
            
            # Verify configuration was created correctly
            mock_pipeline_class.assert_called_once()
            extraction_config, dgraph_config = mock_pipeline_class.call_args[0]
            
            assert extraction_config.model_id == 'custom-model'
            assert extraction_config.entity_types == ['CUSTOM_ENTITY']
            assert extraction_config.relationship_types == ['CUSTOM_RELATION']
            assert extraction_config.prompt_description == 'Custom extraction prompt'
            
            assert dgraph_config.alpha_host == 'custom-host'
            assert dgraph_config.alpha_port == 9999


class TestCLIBatchCommand:
    """Test cases for batch command."""
    
    def test_batch_success(self):
        """Test successful batch processing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test files
            test_files = ["doc1.txt", "doc2.txt", "doc3.txt"]
            for i, filename in enumerate(test_files):
                file_path = Path(temp_dir) / filename
                file_path.write_text(f"Content of document {i+1}")
            
            with patch('langextract_graph.cli.ExtractionPipeline') as mock_pipeline_class:
                mock_pipeline = Mock()
                mock_pipeline.__enter__.return_value = mock_pipeline
                mock_pipeline.__exit__.return_value = None
                mock_pipeline.process_documents.return_value = [
                    {"success": True, "document_id": "doc1", "extracted_entities": 2, "extracted_relationships": 1},
                    {"success": True, "document_id": "doc2", "extracted_entities": 1, "extracted_relationships": 0},
                    {"success": True, "document_id": "doc3", "extracted_entities": 3, "extracted_relationships": 2}
                ]
                mock_pipeline_class.return_value = mock_pipeline
                
                runner = CliRunner()
                result = runner.invoke(main, [
                    'batch',
                    '--directory', temp_dir,
                    '--pattern', '*.txt'
                ])
                
                assert result.exit_code == 0
                assert "Found 3 files to process" in result.output
                assert "Processed: 3/3 documents" in result.output
                assert "Total entities: 6" in result.output
                assert "Total relationships: 3" in result.output
    
    def test_batch_no_files(self):
        """Test batch command with no matching files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            runner = CliRunner()
            result = runner.invoke(main, [
                'batch',
                '--directory', temp_dir,
                '--pattern', '*.txt'
            ])
            
            assert result.exit_code == 0
            assert "No files matching pattern" in result.output
    
    def test_batch_with_output(self):
        """Test batch command with output file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test file
            test_file = Path(temp_dir) / "test.txt"
            test_file.write_text("Test content")
            
            # Output file
            output_file = Path(temp_dir) / "results.json"
            
            with patch('langextract_graph.cli.ExtractionPipeline') as mock_pipeline_class:
                mock_pipeline = Mock()
                mock_pipeline.__enter__.return_value = mock_pipeline
                mock_pipeline.__exit__.return_value = None
                mock_pipeline.process_documents.return_value = [
                    {"success": True, "document_id": "test", "extracted_entities": 1, "extracted_relationships": 0}
                ]
                mock_pipeline_class.return_value = mock_pipeline
                
                runner = CliRunner()
                result = runner.invoke(main, [
                    'batch',
                    '--directory', temp_dir,
                    '--output', str(output_file)
                ])
                
                assert result.exit_code == 0
                assert f"Results saved to {output_file}" in result.output
                assert output_file.exists()
    
    def test_batch_unreadable_files(self):
        """Test batch command with some unreadable files."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create files
            good_file = Path(temp_dir) / "good.txt"
            good_file.write_text("Good content")
            
            # Create a directory that will cause read error when treated as file
            bad_file = Path(temp_dir) / "bad.txt"
            bad_file.mkdir()  # Directory, not file
            
            runner = CliRunner()
            result = runner.invoke(main, [
                'batch',
                '--directory', temp_dir,
                '--pattern', '*.txt'
            ])
            
            # Should warn about unreadable files but continue
            assert "Warning: Could not read" in result.output or result.exit_code == 0


class TestCLIQueryCommand:
    """Test cases for query command."""
    
    @patch('langextract_graph.cli.DgraphClient')
    def test_query_all_entities(self, mock_dgraph_class):
        """Test querying all entities."""
        mock_dgraph = Mock()
        mock_dgraph.__enter__.return_value = mock_dgraph
        mock_dgraph.__exit__.return_value = None
        mock_dgraph.query_entities.return_value = [
            {
                "uid": "0x1",
                "entity.name": "Apple Inc.",
                "entity.type": "ORGANIZATION",
                "entity.properties": '{"industry": "Technology"}',
                "entity.confidence": 0.95
            },
            {
                "uid": "0x2",
                "entity.name": "Steve Jobs",
                "entity.type": "PERSON", 
                "entity.properties": '{}',
                "entity.confidence": 0.98
            }
        ]
        mock_dgraph_class.return_value = mock_dgraph
        
        runner = CliRunner()
        result = runner.invoke(main, ['query'])
        
        assert result.exit_code == 0
        assert "Apple Inc." in result.output
        assert "Steve Jobs" in result.output
        assert "ORGANIZATION" in result.output
        assert "PERSON" in result.output
        
        mock_dgraph.query_entities.assert_called_once_with(entity_type=None, limit=50)
    
    @patch('langextract_graph.cli.DgraphClient')
    def test_query_by_entity_type(self, mock_dgraph_class):
        """Test querying entities by type."""
        mock_dgraph = Mock()
        mock_dgraph.__enter__.return_value = mock_dgraph
        mock_dgraph.__exit__.return_value = None
        mock_dgraph.query_entities.return_value = [
            {"entity.name": "John Doe", "entity.type": "PERSON", "entity.properties": '{}', "entity.confidence": 0.9}
        ]
        mock_dgraph_class.return_value = mock_dgraph
        
        runner = CliRunner()
        result = runner.invoke(main, [
            'query',
            '--entity-type', 'PERSON',
            '--limit', '10'
        ])
        
        assert result.exit_code == 0
        assert "John Doe" in result.output
        
        mock_dgraph.query_entities.assert_called_once_with(entity_type="PERSON", limit=10)
    
    @patch('langextract_graph.cli.DgraphClient')
    def test_query_no_entities(self, mock_dgraph_class):
        """Test querying with no results."""
        mock_dgraph = Mock()
        mock_dgraph.__enter__.return_value = mock_dgraph
        mock_dgraph.__exit__.return_value = None
        mock_dgraph.query_entities.return_value = []
        mock_dgraph_class.return_value = mock_dgraph
        
        runner = CliRunner()
        result = runner.invoke(main, ['query'])
        
        assert result.exit_code == 0
        assert "No entities found" in result.output
    
    @patch('langextract_graph.cli.DgraphClient')
    def test_query_connection_error(self, mock_dgraph_class):
        """Test query command with connection error."""
        mock_dgraph_class.side_effect = Exception("Connection failed")
        
        runner = CliRunner()
        result = runner.invoke(main, ['query'])
        
        assert result.exit_code == 0
        assert "Query failed: Connection failed" in result.output


class TestCLIStatsCommand:
    """Test cases for stats command."""
    
    @patch('langextract_graph.cli.ExtractionPipeline')
    def test_stats_success(self, mock_pipeline_class):
        """Test successful stats retrieval."""
        mock_pipeline = Mock()
        mock_pipeline.__enter__.return_value = mock_pipeline
        mock_pipeline.__exit__.return_value = None
        mock_pipeline.get_extraction_stats.return_value = {
            "total_entities": 10,
            "entity_types": {
                "PERSON": 4,
                "ORGANIZATION": 3,
                "LOCATION": 2,
                "PRODUCT": 1
            }
        }
        mock_pipeline_class.return_value = mock_pipeline
        
        runner = CliRunner()
        result = runner.invoke(main, ['stats'])
        
        assert result.exit_code == 0
        assert "Total entities: 10" in result.output
        assert "PERSON: 4" in result.output
        assert "ORGANIZATION: 3" in result.output
        assert "LOCATION: 2" in result.output
        assert "PRODUCT: 1" in result.output
    
    @patch('langextract_graph.cli.ExtractionPipeline')
    def test_stats_with_error(self, mock_pipeline_class):
        """Test stats command with error."""
        mock_pipeline = Mock()
        mock_pipeline.__enter__.return_value = mock_pipeline
        mock_pipeline.__exit__.return_value = None
        mock_pipeline.get_extraction_stats.return_value = {
            "total_entities": 0,
            "entity_types": {},
            "error": "Database connection failed"
        }
        mock_pipeline_class.return_value = mock_pipeline
        
        runner = CliRunner()
        result = runner.invoke(main, ['stats'])
        
        assert result.exit_code == 0
        assert "Total entities: 0" in result.output
        assert "Error getting stats: Database connection failed" in result.output
    
    @patch('langextract_graph.cli.ExtractionPipeline')
    def test_stats_no_entities(self, mock_pipeline_class):
        """Test stats command with no entities."""
        mock_pipeline = Mock()
        mock_pipeline.__enter__.return_value = mock_pipeline
        mock_pipeline.__exit__.return_value = None
        mock_pipeline.get_extraction_stats.return_value = {
            "total_entities": 0,
            "entity_types": {}
        }
        mock_pipeline_class.return_value = mock_pipeline
        
        runner = CliRunner()
        result = runner.invoke(main, ['stats'])
        
        assert result.exit_code == 0
        assert "Total entities: 0" in result.output


class TestCLIDisplayHelpers:
    """Test cases for CLI display helper functions."""
    
    def test_display_extraction_results_with_data(self):
        """Test display helper with data."""
        from langextract_graph.cli import _display_extraction_results
        
        extracted_data = ExtractedData(
            document_id="test",
            entities=[
                Entity(name="Apple Inc.", type="ORGANIZATION", source_text="Apple Inc. is", confidence=0.95),
                Entity(name="Steve Jobs", type="PERSON", source_text="Steve Jobs was", confidence=0.98),
            ],
            relationships=[
                Relationship(source_entity="Steve Jobs", target_entity="Apple Inc.", relationship_type="FOUNDED")
            ]
        )
        
        # This should not raise an exception
        _display_extraction_results(extracted_data)
    
    def test_display_extraction_results_empty(self):
        """Test display helper with empty data."""
        from langextract_graph.cli import _display_extraction_results
        
        extracted_data = ExtractedData(
            document_id="test",
            entities=[],
            relationships=[]
        )
        
        # Should handle empty data gracefully
        _display_extraction_results(extracted_data)
    
    def test_display_extraction_results_long_text(self):
        """Test display helper with long text that needs truncation."""
        from langextract_graph.cli import _display_extraction_results
        
        long_text = "This is a very long piece of source text that should be truncated when displayed"
        
        extracted_data = ExtractedData(
            document_id="test",
            entities=[
                Entity(name="Test Entity", type="TEST", source_text=long_text)
            ],
            relationships=[]
        )
        
        # Should handle long text without issues
        _display_extraction_results(extracted_data)


class TestCLICommandHelp:
    """Test help for individual commands."""
    
    def test_extract_help(self):
        """Test extract command help."""
        runner = CliRunner()
        result = runner.invoke(main, ['extract', '--help'])
        
        assert result.exit_code == 0
        assert "Extract entities from text or file" in result.output
        assert "--text" in result.output
        assert "--file" in result.output
        assert "--dry-run" in result.output
    
    def test_batch_help(self):
        """Test batch command help."""
        runner = CliRunner()
        result = runner.invoke(main, ['batch', '--help'])
        
        assert result.exit_code == 0
        assert "Process multiple documents" in result.output
        assert "--directory" in result.output
        assert "--pattern" in result.output
    
    def test_query_help(self):
        """Test query command help."""
        runner = CliRunner()
        result = runner.invoke(main, ['query', '--help'])
        
        assert result.exit_code == 0
        assert "Query entities from Dgraph" in result.output
        assert "--entity-type" in result.output
        assert "--limit" in result.output
    
    def test_stats_help(self):
        """Test stats command help."""
        runner = CliRunner()
        result = runner.invoke(main, ['stats', '--help'])
        
        assert result.exit_code == 0
        assert "Display statistics" in result.output