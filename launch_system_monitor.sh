#!/bin/bash

# Advanced System Monitor GUI Launcher
# This script launches the comprehensive system monitoring tool

echo "🚀 Starting Advanced System Monitor GUI..."

# Check Python version
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 not found. Please install Python 3."
    exit 1
fi

# Check and install required Python packages
echo "🔍 Checking Python dependencies..."
required_packages=("customtkinter" "psutil" "matplotlib")

for package in "${required_packages[@]}"; do
    if ! python3 -c "import $package" &> /dev/null; then
        echo "📦 Installing $package..."
        python3 -m pip install "$package"
    fi
done

# Check if tshark is available (optional)
if command -v tshark &> /dev/null; then
    echo "✅ tshark found - network capture available"
else
    echo "⚠️  tshark not found - network capture disabled"
    echo "   To enable: brew install wireshark"
fi

# Check for auto-update script
if [[ -f "/Users/s9lt1/desktop/auto_update_macos.sh" ]]; then
    echo "✅ Auto-update script found"
else
    echo "⚠️  Auto-update script not found at /Users/s9lt1/desktop/auto_update_macos.sh"
fi

echo ""
echo "🎯 Launching Advanced System Monitor..."
echo "   Features available:"
echo "   • System Performance Monitoring"
echo "   • Real-time CPU, Memory, Disk tracking"
echo "   • Process monitoring"
echo "   • Network monitoring (if tshark available)"
echo "   • Auto-update integration"
echo "   • Settings management"
echo "   • Log export capabilities"
echo ""

# Change to desktop directory
cd /Users/s9lt1/desktop

# Launch the GUI
python3 system_monitor_gui.py

echo "👋 Advanced System Monitor closed."
