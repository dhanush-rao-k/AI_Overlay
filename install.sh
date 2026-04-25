#!/bin/bash

echo "🤖 Screen Assistant - Installation Script"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python version..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
    echo "✓ Python 3 found: $PYTHON_VERSION"
else
    echo "✗ Python 3 not found. Please install Python 3.8 or higher."
    exit 1
fi

# Check if Ollama is running
echo ""
echo "Checking Ollama..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✓ Ollama is running"
    
    # Check for vision model
    if curl -s http://localhost:11434/api/tags | grep -q "llama3.2-vision"; then
        echo "✓ llama3.2-vision model found"
    else
        echo "⚠ llama3.2-vision model not found"
        echo ""
        echo "Would you like to pull the llama3.2-vision model? (y/n)"
        read -r response
        if [[ "$response" =~ ^[Yy]$ ]]; then
            echo "Pulling llama3.2-vision model..."
            ollama pull llama3.2-vision
        else
            echo "You'll need a vision-capable model to use this tool."
            echo "Run: ollama pull llama3.2-vision"
        fi
    fi
else
    echo "✗ Ollama is not running or not installed"
    echo ""
    echo "Please install Ollama from: https://ollama.ai"
    echo "Then run: ollama serve"
    echo ""
    echo "After Ollama is running, pull a vision model:"
    echo "  ollama pull llama3.2-vision"
    exit 1
fi

# Create virtual environment
echo ""
echo "Setting up virtual environment..."
if [ -d "venv" ]; then
    echo "Virtual environment already exists"
else
    python3 -m venv venv
    echo "✓ Virtual environment created"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install --upgrade pip > /dev/null 2>&1
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✓ Dependencies installed successfully"
else
    echo "✗ Error installing dependencies"
    exit 1
fi

echo ""
echo "=========================================="
echo "✓ Installation complete!"
echo ""
echo "To run the Screen Assistant:"
echo "  1. source venv/bin/activate"
echo "  2. python3 screen_assistant.py"
echo ""
echo "Or use the run script:"
echo "  ./run.sh"
echo ""
echo "Make sure Ollama is running before starting!"
echo "=========================================="
