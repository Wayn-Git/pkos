#!/bin/bash
echo "Starting PKOS Backend..."
.venv/bin/uvicorn backend.main:app --reload --port 8000 &
BACKEND_PID=$!

echo "Starting PKOS Frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!

function cleanup {
  echo "Shutting down PKOS..."
  kill $BACKEND_PID
  kill $FRONTEND_PID
  exit
}

trap cleanup EXIT

echo "PKOS is running."
echo "Frontend: http://localhost:5173"
echo "Backend:  http://localhost:8000"
echo "Press Ctrl+C to stop both."

wait
