# Test Suite Documentation

This directory contains the comprehensive test suite for the langextract-graph project. The tests are organized to ensure high code coverage and reliability across all components.

## Test Structure

```
tests/
├── conftest.py              # Shared fixtures and configuration
├── test_models.py           # Data model tests
├── test_extractor.py        # Entity extractor tests
├── test_dgraph_client.py    # Dgraph client tests
├── test_pipeline.py         # Integration pipeline tests
├── test_cli.py             # CLI interface tests
├── test_config.py          # Configuration management tests
└── README.md               # This file
```

## Test Categories

### Unit Tests
- **Data Models** (`test_models.py`): Test Pydantic models for validation, serialization, and edge cases
- **Entity Extractor** (`test_extractor.py`): Test extraction logic, API integration, and result parsing
- **Dgraph Client** (`test_dgraph_client.py`): Test database operations, schema management, and error handling
- **Configuration** (`test_config.py`): Test configuration management and environment variable handling

### Integration Tests
- **Pipeline** (`test_pipeline.py`): Test end-to-end workflows combining extraction and storage
- **CLI** (`test_cli.py`): Test command-line interface functionality and user interactions

## Test Markers

The test suite uses pytest marks to categorize tests:

- `@pytest.mark.unit`: Unit tests (fast, isolated)
- `@pytest.mark.integration`: Integration tests (slower, may require external dependencies)
- `@pytest.mark.slow`: Long-running tests
- `@pytest.mark.requires_dgraph`: Tests requiring a running Dgraph instance
- `@pytest.mark.requires_api_key`: Tests requiring API keys for external services

## Running Tests

### Basic Test Execution

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run specific test file
uv run pytest tests/test_models.py

# Run specific test
uv run pytest tests/test_models.py::TestEntity::test_entity_creation_minimal
```

### Test Categories

```bash
# Run only unit tests (fast)
uv run pytest -m unit

# Run only integration tests
uv run pytest -m integration

# Skip slow tests
uv run pytest -m "not slow"

# Run tests that don't require external services
uv run pytest -m "not requires_dgraph and not requires_api_key"
```

### Coverage Reports

```bash
# Run tests with coverage
uv run pytest --cov=langextract_graph

# Generate HTML coverage report
uv run pytest --cov=langextract_graph --cov-report=html

# Generate XML coverage report (for CI)
uv run pytest --cov=langextract_graph --cov-report=xml
```

## Test Configuration

### Environment Variables for Tests

Set these environment variables for comprehensive testing:

```bash
# API Keys (for integration tests)
export GOOGLE_API_KEY=your_test_key
export OPENAI_API_KEY=your_test_key

# Test Dgraph instance
export DGRAPH_HOST=localhost
export DGRAPH_PORT=9080

# Test settings
export LOG_LEVEL=DEBUG
```

### Dgraph for Integration Tests

Some integration tests require a running Dgraph instance:

```bash
# Using Docker
docker run -d -p 8080:8080 -p 9080:9080 -p 8000:8000 dgraph/standalone:latest

# Using docker-compose (from examples directory)
cd examples
docker-compose up -d
```

## Test Fixtures

### Key Fixtures (`conftest.py`)

- **`sample_text`**: Sample text for extraction testing
- **`sample_entities`**: Pre-defined entity objects
- **`sample_relationships`**: Pre-defined relationship objects
- **`sample_extracted_data`**: Complete extracted data structure
- **`extraction_config`**: Test extraction configuration
- **`dgraph_config`**: Test Dgraph configuration
- **`mock_langextract_result`**: Mocked langextract API response
- **`mock_dgraph_client`**: Mocked Dgraph client
- **`temp_file_with_content`**: Temporary file creation helper
- **`sample_documents`**: Multiple documents for batch testing

### Fixture Usage Example

```python
def test_my_function(sample_entities, extraction_config):
    # Use pre-configured test data
    result = my_function(sample_entities, extraction_config)
    assert result is not None
```

## Mocking Strategy

The test suite uses extensive mocking to:

1. **Isolate Units**: Test components independently without external dependencies
2. **Control Responses**: Simulate various API responses and error conditions
3. **Speed Up Tests**: Avoid slow network calls and database operations
4. **Test Error Handling**: Simulate failures and edge cases

### Mock Examples

```python
# Mock langextract API
@patch('langextract_graph.extractor.lx.extract')
def test_extraction(mock_extract):
    mock_extract.return_value = mock_result
    # Test logic here

# Mock Dgraph client
@patch('langextract_graph.pipeline.DgraphClient')
def test_pipeline(mock_dgraph_class):
    mock_dgraph = Mock()
    mock_dgraph_class.return_value = mock_dgraph
    # Test logic here
```

## Writing New Tests

### Test Naming Convention

- Test files: `test_<module_name>.py`
- Test classes: `Test<ComponentName>`
- Test methods: `test_<functionality>_<condition>`

Example:
```python
class TestEntityExtractor:
    def test_extract_from_text_success(self):
        # Test successful extraction
        pass
    
    def test_extract_from_text_api_error(self):
        # Test API error handling
        pass
```

### Test Structure Template

```python
def test_function_name():
    """Test description explaining what is being tested."""
    # Arrange
    input_data = create_test_data()
    
    # Act
    result = function_under_test(input_data)
    
    # Assert
    assert result.expected_property == expected_value
    assert len(result.collection) == expected_count
```

### Adding New Fixtures

Add new fixtures to `conftest.py`:

```python
@pytest.fixture
def my_test_data():
    """Description of what this fixture provides."""
    return {
        "key": "value",
        "items": ["item1", "item2"]
    }
```

## Test Quality Guidelines

### Coverage Goals
- **Overall Coverage**: Target >90%
- **Critical Paths**: 100% coverage for core functionality
- **Error Handling**: All exception paths should be tested

### Test Quality Checklist
- ✅ Each test has a clear, descriptive name
- ✅ Tests are independent and can run in any order
- ✅ Mocks are used appropriately to isolate units
- ✅ Edge cases and error conditions are tested
- ✅ Tests are fast and reliable
- ✅ Assertions are specific and meaningful

### Performance Considerations
- Unit tests should complete in <50ms each
- Integration tests should complete in <5 seconds each
- Use mocks to avoid network calls in unit tests
- Clean up resources in fixtures

## Debugging Tests

### Running Failed Tests
```bash
# Re-run only failed tests
uv run pytest --lf

# Run failed tests with detailed output
uv run pytest --lf -vvv

# Stop on first failure
uv run pytest -x
```

### Debug Output
```bash
# Show print statements
uv run pytest -s

# Show local variables on failure
uv run pytest --tb=long

# Show captured logs
uv run pytest --log-cli-level=DEBUG
```

### Using Debugger
```python
def test_something():
    import pdb; pdb.set_trace()  # Add breakpoint
    # Test code here
```

## Continuous Integration

### GitHub Actions

The project includes GitHub Actions workflow for automated testing:

```yaml
# .github/workflows/test.yml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v4
      - name: Install uv
        run: pip install uv
      - name: Install dependencies
        run: uv sync
      - name: Run tests
        run: uv run pytest --cov=langextract_graph --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

### Pre-commit Hooks

Run tests automatically before commits:

```bash
# Install pre-commit
uv run pre-commit install

# Run manually
uv run pre-commit run --all-files
```

## Troubleshooting

### Common Issues

1. **Import Errors**
   ```bash
   # Install package in development mode
   uv pip install -e .
   ```

2. **Mock Not Working**
   ```python
   # Ensure correct import path
   @patch('langextract_graph.module.function')  # Full path
   ```

3. **Fixture Not Found**
   ```python
   # Check fixture is in conftest.py or imported correctly
   # Ensure fixture name matches parameter name
   ```

4. **Dgraph Connection Errors**
   ```bash
   # Check Dgraph is running
   curl http://localhost:8080/health
   
   # Use integration_dgraph_available fixture to skip if needed
   @pytest.mark.skipif(not integration_dgraph_available, reason="Dgraph not available")
   ```

### Getting Help

- Check pytest documentation: https://docs.pytest.org/
- Review existing tests for patterns
- Use `pytest --help` for command-line options
- Enable verbose logging: `--log-cli-level=DEBUG`

## Contributing Tests

When contributing new features:

1. Add comprehensive tests covering new functionality
2. Update existing tests if behavior changes
3. Ensure all tests pass: `uv run pytest`
4. Check coverage: `uv run pytest --cov=langextract_graph`
5. Follow existing patterns and naming conventions
6. Add new fixtures to `conftest.py` if reusable
7. Update this documentation for significant changes

## Test Metrics

Current test suite metrics:
- **Test Files**: 7
- **Test Classes**: ~25
- **Individual Tests**: ~150+
- **Coverage Target**: >90%
- **Execution Time**: <30 seconds (unit tests), <2 minutes (all tests)

The test suite is designed to be comprehensive, maintainable, and fast, ensuring the reliability and quality of the langextract-graph project.