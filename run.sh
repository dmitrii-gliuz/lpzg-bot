#!/bin/bash

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Change to the script directory
cd "$SCRIPT_DIR" || exit

# Activate the virtual environment
source .venv/bin/activate

# Run the Python script
python -m lpzg

# Deactivate the virtual environment
deactivate
read -rp "Press Enter to exit..."