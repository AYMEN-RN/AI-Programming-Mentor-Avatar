#!/bin/bash
# Test Ollama connection from inside the backend container

echo "Testing Ollama connection from inside Docker container..."
echo ""

# Test 1: Can we resolve host.docker.internal?
echo "1. Testing DNS resolution:"
ping -c 1 host.docker.internal 2>/dev/null && echo "✅ host.docker.internal resolves" || echo "❌ Cannot resolve host.docker.internal"
echo ""

# Test 2: Can we reach Ollama API?
echo "2. Testing Ollama API:"
curl -s http://host.docker.internal:11434/api/tags && echo "✅ Ollama API responds" || echo "❌ Ollama API not reachable"
echo ""

# Test 3: List available models
echo "3. Available models:"
curl -s http://host.docker.internal:11434/api/tags | python3 -m json.tool
echo ""

# Test 4: Try to chat with llama3.2:1b
echo "4. Testing chat with llama3.2:1b:"
curl -s -X POST http://host.docker.internal:11434/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "model": "llama3.2:1b",
    "messages": [{"role": "user", "content": "Say hello in one word"}],
    "stream": false
  }' | python3 -m json.tool
