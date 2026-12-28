#!/bin/bash

# Setup script for AI Programming Mentor
set -e

echo "🚀 Setting up AI Programming Mentor..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create necessary directories
echo "📁 Creating necessary directories..."
mkdir -p ml_defect_detector/models
mkdir -p rag_module/vectorstore
mkdir -p rag_module/data/processed

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "✅ .env file created. Please update it with your settings."
fi

echo "✅ Setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Run 'docker-compose up -d ollama' to start Ollama"
echo "2. Run 'docker exec -it ai-mentor-ollama ollama pull llama3.2:latest' to download the LLM model"
echo "3. Prepare RAG data (see instructions in README)"
echo "4. Run 'docker-compose up --build' to start all services"
