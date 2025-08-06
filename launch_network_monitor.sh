#!/bin/bash

# Advanced Network Monitor GUI Launcher
# This script launches the network monitoring GUI with tshark integration

echo "🚀 Starting Advanced Network Monitor GUI..."

# Check if tshark is available
if ! command -v tshark &> /dev/null; then
    echo "❌ Error: tshark not found. Please install Wireshark first:"
    echo "   brew install wireshark"
    exit 1
fi

# Check Python dependencies
echo "🔍 Checking Python dependencies..."
python3 -c "import tkinter, matplotlib; print('✅ Dependencies OK')" || {
    echo "❌ Missing Python dependencies. Installing matplotlib..."
    pip3 install matplotlib
}

# Check permissions (may need sudo for packet capture)
echo "⚠️  Note: Packet capture may require administrator privileges."
echo "   You may be prompted for your password when starting packet capture."
echo ""

# Change to desktop directory
cd /Users/s9lt1/desktop

# Launch the GUI
echo "🎯 Launching Network Monitor GUI..."
python3 network_monitor_gui.py

echo "👋 Network Monitor GUI closed."
