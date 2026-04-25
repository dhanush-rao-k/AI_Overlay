#!/bin/bash

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Check if Ollama is running
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "⚠️  Warning: Ollama doesn't appear to be running"
    echo "Please start Ollama with: ollama serve"
    echo ""
    echo "Press Enter to continue anyway or Ctrl+C to cancel..."
    read
fi

# Run the application
python3 screen_assistant.py
