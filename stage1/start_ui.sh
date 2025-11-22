#!/bin/bash
# Simple script to start the web UI

echo "Starting Text-to-Image Web UI..."
echo ""
echo "The UI will open automatically in your browser."
echo "If not, visit: http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop the server."
echo ""

streamlit run app.py
