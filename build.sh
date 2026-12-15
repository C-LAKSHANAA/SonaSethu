#!/bin/bash
set -e

echo "Building SonaSetu Ledger Service..."

# Install dependencies
pip install --no-cache-dir -r requirements.txt

# No need to install finegold again - requirements.txt handles it

echo "Build complete!"
