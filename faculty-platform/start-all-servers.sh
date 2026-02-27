#!/bin/bash
# Faculty Recruitment Portal - Quick Start Script
# This script starts all three required servers for local development

echo "🚀 Faculty Recruitment Portal - Starting All Servers"
echo "=============================================="
echo ""
echo "ℹ️  This will open 3 terminal windows for:"
echo "   1. Database Server (Port 8000)"
echo "   2. Backend API Server (Port 5000)"
echo "   3. Frontend Dev Server (Port 5173)"
echo ""

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "❌ npm is not installed. Please install Node.js first."
    exit 1
fi

# Check if dependencies are installed
if [ ! -d "node_modules" ]; then
    echo "📦 Installing npm dependencies..."
    npm install
fi

# Get the current directory
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Function to open terminal based on OS
open_terminal() {
    local title="$1"
    local command="$2"
    
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        osascript -e "tell app \"Terminal\" to do script \"cd $DIR && $command\""
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        gnome-terminal --title="$title" -- bash -c "cd $DIR && $command; bash"
    elif [[ "$OSTYPE" == "cygwin" ]] || [[ "$OSTYPE" == "msys" ]]; then
        # Windows (Git Bash or WSL)
        start "cmd /k cd $DIR && $command"
    fi
}

# Open three terminals
echo "🔄 Opening terminal windows..."
echo ""

open_terminal "Database Server" "echo '📦 Starting JSON Database Server (Port 8000)...' && npx json-server --watch db.json --port 8000"
sleep 2

open_terminal "Backend Server" "echo '🔧 Starting Backend API Server (Port 5000)...' && node server.js"
sleep 2

open_terminal "Frontend Server" "echo '⚛️  Starting React Frontend Dev Server (Port 5173)...' && npm run dev"

echo ""
echo "✅ All servers are starting!"
echo ""
echo "📍 Access the application at:"
echo "   Frontend: http://localhost:5173"
echo "   Database UI: http://localhost:8000"
echo "   API Server: http://localhost:5000"
echo ""
echo "👤 Default Login Credentials:"
echo "   Admin: admin@univ.edu / admin"
echo "   Faculty: test@univ.edu / 123"
echo ""
echo "ℹ️  Check your terminal windows for server status messages."
echo "Press Ctrl+C in any terminal to stop that server."
