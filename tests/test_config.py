"""Tests for configuration management."""

import os
from unittest.mock import patch

import pytest

from langextract_graph.config import AppConfig
from langextract_graph.models import DgraphConfig, ExtractionConfig


class TestAppConfig:
    """Test cases for AppConfig class."""
    
    def test_app_config_defaults(self):
        """Test AppConfig with default values."""
        config = AppConfig()
        
        assert config.default_model == "gemini-2.5-flash"
        assert config.default_prompt == "Extract entities, their properties, and relationships from the text"
        assert config.default_entity_types == ["PERSON", "ORGANIZATION", "LOCATION", "EVENT"]
        assert config.default_relationship_types == ["RELATED_TO", "LOCATED_IN", "WORKS_FOR", "PARTICIPATED_IN"]
        assert config.dgraph_host == "localhost"
        assert config.dgraph_port == 9080
        assert config.dgraph_zero_port == 5080
        assert config.dgraph_use_tls is False
        assert config.log_level == "INFO"
    
    def test_app_config_custom_values(self):
        """Test AppConfig with custom values."""
        config = AppConfig(
            default_model="gpt-4",
            default_prompt="Custom prompt",
            dgraph_host="custom-host",
            dgraph_port=9999,
            dgraph_use_tls=True,
            log_level="DEBUG"
        )
        
        assert config.default_model == "gpt-4"
        assert config.default_prompt == "Custom prompt"
        assert config.dgraph_host == "custom-host"
        assert config.dgraph_port == 9999
        assert config.dgraph_use_tls is True
        assert config.log_level == "DEBUG"
    
    def test_app_config_from_env(self, monkeypatch):
        """Test AppConfig creation from environment variables."""
        # Set environment variables
        env_vars = {
            "LANGEXTRACT_MODEL": "custom-model",
            "LANGEXTRACT_PROMPT": "Custom env prompt",
            "DGRAPH_HOST": "env-host",
            "DGRAPH_PORT": "8888",
            "DGRAPH_ZERO_PORT": "7777",
            "DGRAPH_USE_TLS": "true",
            "LOG_LEVEL": "WARNING"
        }
        
        for key, value in env_vars.items():
            monkeypatch.setenv(key, value)
        
        config = AppConfig.from_env()
        
        assert config.default_model == "custom-model"
        assert config.default_prompt == "Custom env prompt"
        assert config.dgraph_host == "env-host"
        assert config.dgraph_port == 8888
        assert config.dgraph_zero_port == 7777
        assert config.dgraph_use_tls is True
        assert config.log_level == "WARNING"
    
    def test_app_config_from_env_missing_vars(self, monkeypatch):
        """Test AppConfig from env with missing variables uses defaults."""
        # Remove all relevant env vars
        env_vars_to_remove = [
            "LANGEXTRACT_MODEL", "LANGEXTRACT_PROMPT", "DGRAPH_HOST", 
            "DGRAPH_PORT", "DGRAPH_ZERO_PORT", "DGRAPH_USE_TLS", "LOG_LEVEL"
        ]
        
        for var in env_vars_to_remove:
            monkeypatch.delenv(var, raising=False)
        
        config = AppConfig.from_env()
        
        # Should use defaults
        assert config.default_model == "gemini-2.5-flash"
        assert config.dgraph_host == "localhost"
        assert config.dgraph_port == 9080
        assert config.dgraph_use_tls is False
    
    def test_app_config_from_env_invalid_tls_value(self, monkeypatch):
        """Test AppConfig from env with invalid TLS value."""
        monkeypatch.setenv("DGRAPH_USE_TLS", "invalid")
        
        config = AppConfig.from_env()
        
        # Should default to False for invalid boolean values
        assert config.dgraph_use_tls is False
    
    def test_app_config_from_env_invalid_port(self, monkeypatch):
        """Test AppConfig from env with invalid port value."""
        monkeypatch.setenv("DGRAPH_PORT", "invalid_port")
        
        with pytest.raises(ValueError):
            AppConfig.from_env()


class TestAppConfigToExtractionConfig:
    """Test cases for converting AppConfig to ExtractionConfig."""
    
    def test_to_extraction_config_defaults(self):
        """Test conversion with default parameters."""
        app_config = AppConfig()
        extraction_config = app_config.to_extraction_config()
        
        assert extraction_config.model_id == app_config.default_model
        assert extraction_config.prompt_description == app_config.default_prompt
        assert extraction_config.entity_types == app_config.default_entity_types
        assert extraction_config.relationship_types == app_config.default_relationship_types
        assert extraction_config.examples == []
    
    def test_to_extraction_config_custom_params(self):
        """Test conversion with custom parameters."""
        app_config = AppConfig()
        
        custom_entity_types = ["CUSTOM_ENTITY"]
        custom_relationship_types = ["CUSTOM_RELATION"]
        custom_examples = [{"text": "example", "entities": []}]
        
        extraction_config = app_config.to_extraction_config(
            model_id="custom-model",
            prompt="Custom prompt",
            entity_types=custom_entity_types,
            relationship_types=custom_relationship_types,
            examples=custom_examples
        )
        
        assert extraction_config.model_id == "custom-model"
        assert extraction_config.prompt_description == "Custom prompt"
        assert extraction_config.entity_types == custom_entity_types
        assert extraction_config.relationship_types == custom_relationship_types
        assert extraction_config.examples == custom_examples
    
    def test_to_extraction_config_partial_override(self):
        """Test conversion with partial parameter override."""
        app_config = AppConfig(default_model="base-model")
        
        extraction_config = app_config.to_extraction_config(
            model_id="override-model"
            # Other parameters should use defaults
        )
        
        assert extraction_config.model_id == "override-model"
        assert extraction_config.prompt_description == app_config.default_prompt
        assert extraction_config.entity_types == app_config.default_entity_types


class TestAppConfigToDgraphConfig:
    """Test cases for converting AppConfig to DgraphConfig."""
    
    def test_to_dgraph_config_defaults(self):
        """Test conversion with default parameters."""
        app_config = AppConfig()
        dgraph_config = app_config.to_dgraph_config()
        
        assert dgraph_config.alpha_host == app_config.dgraph_host
        assert dgraph_config.alpha_port == app_config.dgraph_port
        assert dgraph_config.zero_host == app_config.dgraph_host
        assert dgraph_config.zero_port == app_config.dgraph_zero_port
        assert dgraph_config.use_tls == app_config.dgraph_use_tls
        assert dgraph_config.drop_all is False
        assert dgraph_config.connection_string == f"dgraph://{app_config.dgraph_host}:{app_config.dgraph_port}"
    
    def test_to_dgraph_config_custom_params(self):
        """Test conversion with custom parameters."""
        app_config = AppConfig()
        
        dgraph_config = app_config.to_dgraph_config(
            host="custom-host",
            port=8888,
            zero_port=7777,
            use_tls=True,
            drop_all=True
        )
        
        assert dgraph_config.alpha_host == "custom-host"
        assert dgraph_config.alpha_port == 8888
        assert dgraph_config.zero_host == "custom-host"  # Should use same host
        assert dgraph_config.zero_port == 7777
        assert dgraph_config.use_tls is True
        assert dgraph_config.drop_all is True
        assert dgraph_config.connection_string == "dgraph://custom-host:8888"
    
    def test_to_dgraph_config_partial_override(self):
        """Test conversion with partial parameter override."""
        app_config = AppConfig(dgraph_host="base-host", dgraph_port=9999)
        
        dgraph_config = app_config.to_dgraph_config(
            port=8888  # Override port only
        )
        
        assert dgraph_config.alpha_host == "base-host"  # From app config
        assert dgraph_config.alpha_port == 8888  # Overridden
        assert dgraph_config.zero_host == "base-host"  # From app config
        assert dgraph_config.zero_port == app_config.dgraph_zero_port  # Default
    
    def test_to_dgraph_config_connection_string_generation(self):
        """Test connection string generation with different hosts and ports."""
        app_config = AppConfig()
        
        test_cases = [
            ("localhost", 9080, "dgraph://localhost:9080"),
            ("example.com", 8080, "dgraph://example.com:8080"),
            ("192.168.1.100", 9999, "dgraph://192.168.1.100:9999")
        ]
        
        for host, port, expected_connection_string in test_cases:
            dgraph_config = app_config.to_dgraph_config(host=host, port=port)
            assert dgraph_config.connection_string == expected_connection_string


class TestConfigIntegration:
    """Integration tests for configuration classes."""
    
    def test_config_to_models_roundtrip(self):
        """Test creating models from config and back."""
        # Create app config with custom values
        app_config = AppConfig(
            default_model="test-model",
            default_prompt="Test prompt",
            dgraph_host="test-host",
            dgraph_port=8888
        )
        
        # Convert to extraction config
        extraction_config = app_config.to_extraction_config(
            entity_types=["TEST_ENTITY"],
            relationship_types=["TEST_RELATION"]
        )
        
        # Convert to dgraph config
        dgraph_config = app_config.to_dgraph_config(use_tls=True)
        
        # Verify values were preserved correctly
        assert extraction_config.model_id == "test-model"
        assert extraction_config.prompt_description == "Test prompt"
        assert extraction_config.entity_types == ["TEST_ENTITY"]
        assert extraction_config.relationship_types == ["TEST_RELATION"]
        
        assert dgraph_config.alpha_host == "test-host"
        assert dgraph_config.alpha_port == 8888
        assert dgraph_config.use_tls is True
    
    def test_environment_to_configs(self, monkeypatch):
        """Test complete flow from environment to model configs."""
        # Set up environment
        monkeypatch.setenv("LANGEXTRACT_MODEL", "env-model")
        monkeypatch.setenv("DGRAPH_HOST", "env-dgraph")
        monkeypatch.setenv("DGRAPH_PORT", "7777")
        monkeypatch.setenv("DGRAPH_USE_TLS", "true")
        
        # Create app config from environment
        app_config = AppConfig.from_env()
        
        # Create model configs
        extraction_config = app_config.to_extraction_config()
        dgraph_config = app_config.to_dgraph_config()
        
        # Verify environment values were used
        assert extraction_config.model_id == "env-model"
        assert dgraph_config.alpha_host == "env-dgraph"
        assert dgraph_config.alpha_port == 7777
        assert dgraph_config.use_tls is True
    
    def test_config_precedence(self, monkeypatch):
        """Test that explicit parameters override config defaults."""
        # Set environment variables
        monkeypatch.setenv("LANGEXTRACT_MODEL", "env-model")
        monkeypatch.setenv("DGRAPH_HOST", "env-host")
        
        # Create app config from env
        app_config = AppConfig.from_env()
        
        # Override with explicit parameters
        extraction_config = app_config.to_extraction_config(model_id="explicit-model")
        dgraph_config = app_config.to_dgraph_config(host="explicit-host")
        
        # Explicit parameters should take precedence
        assert extraction_config.model_id == "explicit-model"  # Explicit override
        assert dgraph_config.alpha_host == "explicit-host"     # Explicit override


class TestConfigValidation:
    """Test cases for configuration validation."""
    
    def test_app_config_validation_valid_values(self):
        """Test AppConfig validation with valid values."""
        config = AppConfig(
            dgraph_port=8080,
            dgraph_zero_port=5080,
            log_level="INFO"
        )
        
        # Should create successfully
        assert config.dgraph_port == 8080
        assert config.dgraph_zero_port == 5080
        assert config.log_level == "INFO"
    
    def test_app_config_list_defaults(self):
        """Test that list fields have proper defaults."""
        config = AppConfig()
        
        # Lists should not be None and should have expected defaults
        assert isinstance(config.default_entity_types, list)
        assert isinstance(config.default_relationship_types, list)
        assert len(config.default_entity_types) > 0
        assert len(config.default_relationship_types) > 0
        
        # Common entity types should be included
        assert "PERSON" in config.default_entity_types
        assert "ORGANIZATION" in config.default_entity_types
        assert "LOCATION" in config.default_entity_types
    
    def test_config_immutability(self):
        """Test that modifying returned configs doesn't affect original."""
        app_config = AppConfig(default_entity_types=["ORIGINAL"])
        
        # Get extraction config
        extraction_config = app_config.to_extraction_config()
        
        # Modify the returned config
        extraction_config.entity_types.append("MODIFIED")
        
        # Original app config should not be affected
        new_extraction_config = app_config.to_extraction_config()
        assert new_extraction_config.entity_types == ["ORIGINAL"]