#!/bin/bash
# GridCrash Budget App - Start Script

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "⚡ Starting GridCrash..."

# Backend
cd "$SCRIPT_DIR/backend"
if [ ! -d "venv" ]; then
  echo "📦 Creating Python venv..."
  python3 -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt
else
  source venv/bin/activate
fi

echo "🚀 Starting backend on http://localhost:8000"
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

# Frontend
cd "$SCRIPT_DIR/frontend"
echo "🎨 Starting frontend on http://localhost:5173"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅ GridCrash is running!"
echo "   App:    http://localhost:5173"
echo "   API:    http://localhost:8000"
echo "   Docs:   http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
