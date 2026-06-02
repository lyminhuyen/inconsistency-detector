#!/bin/bash

# Setup script for master_nctq — Quantitative Inconsistency Detection

echo "Setting up master_nctq environment..."
echo "======================================"

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
else
    echo "Virtual environment already exists"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source .venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "Setup complete!"
echo "======================================"
echo "To activate the environment, run:"
echo "  source .venv/bin/activate"
echo ""
echo "To run main pipeline:"
echo "  python main.py"
echo ""
echo "To deactivate when done:"
echo "  deactivate"
