#!/bin/bash

# CLI Examples for LangExtract Graph
# 
# This script demonstrates various ways to use the langextract-graph CLI
# Make sure you have:
# 1. Installed the package: uv pip install -e .
# 2. Set up environment variables in .env file  
# 3. Started Dgraph (see docker-compose.yml)

set -e  # Exit on any error

echo "🚀 LangExtract Graph CLI Examples"
echo "=================================="

# Check if package is installed
if ! command -v langextract-graph &> /dev/null; then
    echo "❌ langextract-graph command not found"
    echo "Install with: uv pip install -e ."
    exit 1
fi

# Check if Dgraph is running
if ! curl -s http://localhost:8080/health > /dev/null; then
    echo "⚠️  Dgraph is not running on localhost:8080"
    echo "Start with: docker-compose up -d"
    echo "Continuing with dry-run examples..."
    DRY_RUN="--dry-run"
else
    echo "✅ Dgraph is running"
    DRY_RUN=""
fi

echo ""

# Example 1: Extract from direct text
echo "📝 Example 1: Extract entities from direct text"
echo "-----------------------------------------------"
uv run langextract-graph extract \
    --text "Apple Inc. was founded by Steve Jobs in Cupertino, California. Tim Cook is the current CEO." \
    --entity-types "PERSON,ORGANIZATION,LOCATION" \
    --relationship-types "FOUNDED_BY,LOCATED_IN,CEO_OF" \
    $DRY_RUN

echo ""

# Example 2: Extract from file
echo "📄 Example 2: Extract entities from file"
echo "----------------------------------------"
if [ -f "examples/sample_documents/tech_news.txt" ]; then
    uv run langextract-graph extract \
        --file examples/sample_documents/tech_news.txt \
        --model gemini-2.5-flash \
        --entity-types "PERSON,ORGANIZATION,LOCATION,PRODUCT,EVENT" \
        --relationship-types "WORKS_FOR,LOCATED_IN,DEVELOPS,ANNOUNCES" \
        --output tech_news_results.json \
        $DRY_RUN
    
    if [ -f "tech_news_results.json" ]; then
        echo "✅ Results saved to tech_news_results.json"
        echo "📊 Preview:"
        head -20 tech_news_results.json
    fi
else
    echo "⚠️  Sample file not found, skipping this example"
fi

echo ""

# Example 3: Batch processing
echo "📚 Example 3: Batch process multiple documents"
echo "----------------------------------------------"
if [ -d "examples/sample_documents" ]; then
    uv run langextract-graph batch \
        --directory examples/sample_documents \
        --pattern "*.txt" \
        --model gemini-2.5-flash \
        --entity-types "PERSON,ORGANIZATION,LOCATION,PRODUCT,TECHNOLOGY" \
        --relationship-types "WORKS_FOR,LOCATED_IN,FOUNDED_BY,DEVELOPS,COMPETES_WITH" \
        --output batch_results.json
    
    if [ -f "batch_results.json" ]; then
        echo "✅ Batch results saved to batch_results.json"
    fi
else
    echo "⚠️  Sample documents directory not found"
fi

echo ""

# Skip querying examples if using dry-run
if [ -z "$DRY_RUN" ]; then
    
    # Example 4: Query extracted entities
    echo "🔍 Example 4: Query extracted entities"
    echo "-------------------------------------"
    echo "All entities:"
    uv run langextract-graph query --limit 10
    
    echo ""
    echo "People only:"
    uv run langextract-graph query --entity-type PERSON --limit 5
    
    echo ""
    echo "Organizations only:"
    uv run langextract-graph query --entity-type ORGANIZATION --limit 5
    
    echo ""
    
    # Example 5: Statistics
    echo "📊 Example 5: View extraction statistics"
    echo "---------------------------------------"
    uv run langextract-graph stats
    
else
    echo "ℹ️  Skipping query examples (dry-run mode)"
fi

echo ""

# Example 6: Custom model examples
echo "🤖 Example 6: Different model examples"
echo "-------------------------------------"

echo "Using different models (dry-run to show syntax):"

echo ""
echo "Gemini models:"
echo "uv run langextract-graph extract --text 'Sample text' --model gemini-2.5-flash --dry-run"
echo "uv run langextract-graph extract --text 'Sample text' --model gemini-pro --dry-run"

echo ""
echo "OpenAI models:"
echo "uv run langextract-graph extract --text 'Sample text' --model gpt-4 --dry-run"
echo "uv run langextract-graph extract --text 'Sample text' --model gpt-3.5-turbo --dry-run"

echo ""
echo "Ollama models (local):"
echo "uv run langextract-graph extract --text 'Sample text' --model ollama/llama2 --dry-run"
echo "uv run langextract-graph extract --text 'Sample text' --model ollama/mistral --dry-run"

echo ""

# Example 7: Advanced prompting
echo "💡 Example 7: Custom prompts"
echo "----------------------------"
echo "Financial entities:"
uv run langextract-graph extract \
    --text "Tesla Inc. reported Q3 revenue of \$23.4 billion. CEO Elon Musk announced plans to expand Gigafactory Texas." \
    --prompt "Extract financial entities, companies, people, locations, and financial metrics. Focus on business relationships and financial data." \
    --entity-types "COMPANY,PERSON,LOCATION,FINANCIAL_METRIC,FACILITY" \
    --relationship-types "CEO_OF,REPORTS_REVENUE,EXPANDS_FACILITY,LOCATED_IN" \
    --dry-run

echo ""
echo "Scientific entities:"
uv run langextract-graph extract \
    --text "Dr. Sarah Johnson at Stanford University published research on quantum computing in Nature Physics journal." \
    --prompt "Extract scientific entities including researchers, institutions, publications, and research topics." \
    --entity-types "RESEARCHER,INSTITUTION,PUBLICATION,RESEARCH_TOPIC,JOURNAL" \
    --relationship-types "AFFILIATED_WITH,PUBLISHED_IN,RESEARCHES,AUTHORED" \
    --dry-run

echo ""

# Example 8: Help and configuration
echo "❓ Example 8: Help and configuration"
echo "-----------------------------------"
echo "Main help:"
uv run langextract-graph --help

echo ""
echo "Extract command help:"
uv run langextract-graph extract --help

echo ""
echo "Environment variables used:"
echo "GOOGLE_API_KEY: ${GOOGLE_API_KEY:+SET}"
echo "OPENAI_API_KEY: ${OPENAI_API_KEY:+SET}"
echo "DGRAPH_HOST: ${DGRAPH_HOST:-localhost}"
echo "DGRAPH_PORT: ${DGRAPH_PORT:-9080}"

echo ""
echo "🎉 All examples completed!"
echo ""
echo "💡 Tips:"
echo "  • Set API keys in .env file for cloud models"
echo "  • Use Ollama for local models (no API key needed)"
echo "  • Check Dgraph UI at http://localhost:8000"
echo "  • View results with: uv run langextract-graph query"
echo "  • Use --dry-run to test extraction without storing"

# Cleanup
if [ -f "tech_news_results.json" ]; then
    echo ""
    echo "🧹 Cleaning up result files..."
    rm -f tech_news_results.json batch_results.json
fi