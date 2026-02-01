#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored messages
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

print_info "Starting Learn.AI Backend..."
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    print_error "Python3 is not installed. Please install Python3 first."
    exit 1
fi

# Backend setup
print_info "Setting up backend..."
cd "$SCRIPT_DIR/backend"

# Check if virtual environment exists, create if not
if [ ! -d "venv" ]; then
    print_warning "Virtual environment not found. Creating one..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Check if requirements are installed
if ! python3 -c "import fastapi" &> /dev/null; then
    print_warning "Installing Python dependencies..."
    pip install -q --upgrade pip
    pip install -q -r requirements.txt
else
    print_info "Python dependencies already installed"
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_warning ".env file not found in backend directory. Please create one with required API keys."
fi

# Start backend server
print_info "Starting backend server on http://localhost:8000"
echo "=========================================="
echo ""

# Ensure backend is on PYTHONPATH so uvicorn reload subprocess finds modules
export PYTHONPATH="$SCRIPT_DIR/backend:$PYTHONPATH"

# Run uvicorn
python3 -m uvicorn main:app --reload --port 8000 --reload-dir "$SCRIPT_DIR/backend"
