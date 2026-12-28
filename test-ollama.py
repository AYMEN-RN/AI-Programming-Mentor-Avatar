#!/usr/bin/env python3
"""Test Ollama connection and model availability."""

import requests
import sys

OLLAMA_HOST = "http://localhost:11434"

def test_ollama():
    """Test Ollama API connection and list models."""
    
    print(f"Testing Ollama at {OLLAMA_HOST}...")
    
    # Test 1: Check if Ollama is running
    try:
        response = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
        response.raise_for_status()
        data = response.json()
        
        print("✅ Ollama is running!")
        print(f"\nAvailable models:")
        
        models = data.get("models", [])
        if not models:
            print("❌ No models found!")
            return False
        
        for model in models:
            name = model.get("name", "unknown")
            size = model.get("size", 0) / (1024**3)  # Convert to GB
            print(f"  - {name} ({size:.2f} GB)")
        
        # Test 2: Try to use llama3.2:1b
        model_name = "llama3.2:1b"
        print(f"\nTesting model: {model_name}")
        
        response = requests.post(
            f"{OLLAMA_HOST}/api/chat",
            json={
                "model": model_name,
                "messages": [
                    {"role": "user", "content": "Say hello"}
                ],
                "stream": False
            },
            timeout=30
        )
        
        if response.status_code == 200:
            print(f"✅ Model {model_name} works!")
            result = response.json()
            answer = result.get("message", {}).get("content", "")
            print(f"Response: {answer[:100]}")
            return True
        else:
            print(f"❌ Model test failed: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to Ollama!")
        print("Make sure Ollama is running: ollama serve")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = test_ollama()
    sys.exit(0 if success else 1)
