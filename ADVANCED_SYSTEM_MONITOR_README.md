# 🖥️ Advanced System Monitor

A comprehensive system monitoring and management tool with modern UI design. This application combines system performance monitoring, network analysis, and auto-update functionality into one powerful, beautiful interface.

## 🌟 Features

### 🖥️ System Performance Dashboard
- **Real-time CPU monitoring** with per-core breakdown and frequency tracking
- **Memory usage tracking** including RAM and swap usage
- **Disk usage monitoring** for all mounted drives with I/O statistics
- **Network activity tracking** with per-interface breakdown
- **Live performance charts** with customizable history length
- **Process monitoring** showing top CPU and memory consumers

### 🌐 Network Monitoring & Analysis
- **WiFi connection monitoring** with signal strength tracking  
- **Network device discovery** showing connected devices
- **Packet capture integration** using tshark for deep analysis
- **Protocol analysis** with traffic breakdown
- **Connection status tracking** with automatic disconnection detection
- **Network performance metrics** and trending

### 🔄 Integrated Auto-Update System
- **System update checking** for macOS, Homebrew, and Mac App Store
- **One-click update execution** with real-time progress tracking
- **Update scheduling** and automatic checking
- **Modular update types** - run specific updaters only
- **Update history** and detailed logging
- **Safe update execution** with timeout and cancellation support

### 🎨 Modern User Interface
- **Dark/Light theme support** with automatic system detection
- **Responsive design** optimized for different screen sizes
- **Beautiful modern styling** using CustomTkinter
- **Tabbed interface** for organized feature access
- **Real-time status indicators** and progress bars
- **Professional color schemes** and typography

### ⚙️ Settings & Configuration
- **Customizable update intervals** for monitoring
- **Theme selection** (dark/light modes)
- **Auto-start monitoring** options
- **Network capture settings** and interface selection
- **Notification preferences** and sound alerts
- **Export format preferences** (JSON, CSV, etc.)
- **Settings persistence** with automatic save/load

### 📋 Comprehensive Logging
- **Multi-level logging** (INFO, WARNING, ERROR, DEBUG)
- **Real-time log display** in the GUI
- **Log export functionality** to various formats
- **Activity tracking** for all system operations
- **Error reporting** with detailed stack traces
- **Log file management** with automatic rotation

## 🚀 Installation & Setup

### Prerequisites
- **macOS** (tested on macOS 11+)
- **Python 3.8+** with pip
- **Homebrew** (optional, for Wireshark/tshark)
- **Admin privileges** (for some monitoring features)

### Quick Install
```bash
cd /Users/s9lt1/desktop
./launch_system_monitor.sh
```

The launcher will automatically:
- Check and install required Python packages
- Verify tshark availability
- Set up logging directories
- Launch the application

### Manual Installation
```bash
# Install Python dependencies
pip3 install customtkinter psutil matplotlib

# Optional: Install Wireshark for packet capture
brew install wireshark wireshark-chmodbpf

# Launch the application
python3 system_monitor_gui.py
```

## 📖 Usage Guide

### 🎯 Getting Started

1. **Launch the Application**
   ```bash
   ./launch_system_monitor.sh
   ```

2. **Start System Monitoring**
   - Click "Start Monitoring" to begin real-time system tracking
   - View live statistics in the Overview tab
   - Monitor performance trends in the Performance tab

3. **Enable Network Capture** (Optional)
   - Click "Start Capture" to begin packet analysis
   - View captured packets in the Network tab
   - Use filters to focus on specific traffic

4. **Check for Updates**
   - Click "Check Updates" to scan for available updates
   - Review available updates in the Updates tab
   - Click "Run Updates" to execute system updates

### 🏷️ Tab Overview

#### 📊 Overview Tab
- **System Information**: Hardware specs, OS version, uptime
- **Live Statistics**: Real-time CPU, Memory, Disk, Network usage
- **Quick Status Cards**: At-a-glance system health metrics

#### ⚡ Performance Tab
- **CPU Usage Charts**: Real-time and historical CPU usage
- **Memory Usage Charts**: RAM and swap usage over time
- **Performance Metrics**: Detailed system performance data

#### 🌐 Network Tab
- **Network Status**: Connection info, signal strength, device list
- **Packet Capture**: Live packet stream with protocol analysis
- **Network Statistics**: Bandwidth usage and connection metrics

#### ⚙️ Processes Tab
- **Top Processes**: CPU and memory usage by process
- **Process Details**: PID, name, status, resource usage
- **Real-time Updates**: Live process monitoring

#### 🔄 Updates Tab
- **Update Checking**: Scan for macOS, Homebrew, App Store updates
- **Update Execution**: Run updates with real-time progress
- **Update History**: Log of completed update operations

#### 📋 Logs Tab
- **Application Logs**: Real-time application activity
- **Log Management**: Clear, export, and filter log entries
- **Error Tracking**: Detailed error reporting and debugging

### ⚙️ Settings Configuration

Access settings via the "Settings" button:

- **Update Interval**: How often to refresh monitoring data (1-60 seconds)
- **Theme**: Dark or Light mode selection
- **Auto-start Monitoring**: Begin monitoring on application startup  
- **Network Capture**: Enable/disable packet capture features
- **Auto-update Check**: Automatically check for updates on startup
- **Notification Sound**: Audio alerts for important events

### 📊 Monitoring Features

#### System Performance
- **CPU Monitoring**: Overall and per-core usage, frequency scaling
- **Memory Tracking**: Physical RAM, swap usage, memory pressure
- **Disk Usage**: Free space, I/O rates, partition monitoring
- **Network Activity**: Bandwidth usage, packet rates, interface stats

#### Process Analysis  
- **Top Processes**: Sorted by CPU or memory usage
- **Process Details**: Full process information and status
- **Resource Tracking**: Historical resource usage per process

#### Network Analysis
- **WiFi Monitoring**: Signal strength, connection quality, SSID info
- **Device Discovery**: Connected devices on local network
- **Packet Capture**: Live packet inspection with tshark
- **Protocol Analysis**: Traffic breakdown by protocol type

### 🔄 Auto-Update Integration

The application integrates with your existing auto-update script:

#### Supported Update Types
- **macOS System Updates**: Official Apple system updates
- **Homebrew Packages**: Formula and cask updates  
- **Mac App Store Apps**: App Store application updates
- **Node.js Packages**: Global npm package updates
- **Python Packages**: pip package updates
- **Ruby Gems**: System gem updates

#### Update Management
- **Update Checking**: Quick scan for available updates
- **Selective Updates**: Choose which update types to run
- **Progress Monitoring**: Real-time update progress and output
- **Update Logging**: Detailed logs of all update activities
- **Safe Execution**: Timeout protection and cancellation support

### 📋 Logging & Export

#### Log Management
- **Real-time Logging**: Live log display in the application
- **Log Levels**: INFO, WARNING, ERROR, DEBUG message types
- **Log Export**: Export logs to text files for analysis
- **Log Clearing**: Clear log displays while preserving files

#### Export Options
- **System Reports**: Export system performance summaries
- **Network Data**: Export packet captures and network stats
- **Update Reports**: Export update histories and results
- **Settings Backup**: Export/import application settings

## 🛠️ Advanced Configuration

### Custom Settings File
Settings are stored in: `/Users/s9lt1/desktop/system_monitor_settings.json`

```json
{
  "update_interval": 5,
  "theme": "dark",
  "auto_start_monitoring": true,
  "show_network_capture": true,
  "log_level": "INFO",
  "chart_history_length": 100,
  "auto_update_check": true
}
```

### Network Capture Filters
Use tshark-compatible filters for packet capture:

- **Traffic Type**: `tcp`, `udp`, `icmp`, `http`, `dns`
- **Host Filtering**: `host 192.168.1.1`, `src host 10.0.0.1`
- **Port Filtering**: `port 80`, `port 443 or port 80`
- **Combined Filters**: `tcp and port 443`, `not broadcast`

### Custom Update Scripts
Integrate custom update commands by modifying the auto-update script or creating custom update functions.

## 🚨 Troubleshooting

### Common Issues

#### "Permission denied" for packet capture
- **Solution**: Install ChmodBPF: `brew install --cask wireshark-chmodbpf`
- **Alternative**: Run with admin privileges (will prompt for password)

#### High CPU usage during monitoring
- **Solution**: Increase update interval in Settings (5+ seconds recommended)
- **Alternative**: Disable unused monitoring features

#### Network capture not working  
- **Check**: Ensure tshark is installed: `tshark --version`
- **Check**: Verify network interface name (usually "en0" for WiFi)
- **Solution**: Try different interface or run with admin privileges

#### Auto-update script not found
- **Check**: Ensure script exists at `/Users/s9lt1/desktop/auto_update_macos.sh`
- **Solution**: Update script path in settings or copy script to correct location

#### GUI not responding
- **Solution**: Check terminal for error messages
- **Alternative**: Restart application, check Python dependencies

### Debug Mode
Enable debug logging by modifying the log level in settings:
```json
{"log_level": "DEBUG"}
```

### Performance Optimization
- **Increase update intervals** for better performance on older systems
- **Disable network capture** if not needed to reduce resource usage  
- **Limit chart history length** to reduce memory usage
- **Close unused tabs** to optimize rendering

## 🔧 Development & Customization

### Code Structure
```
system_monitor_gui.py          # Main application
├── SystemPerformanceMonitor   # Performance monitoring class
├── AutoUpdateManager          # Update management class  
├── TsharkCapture             # Network capture class
├── SettingsManager           # Settings management class
├── LogManager                # Logging management class
└── SystemMonitorGUI          # Main GUI class
```

### Adding Custom Monitoring
1. Extend `SystemPerformanceMonitor` class
2. Add new monitoring methods
3. Create GUI components for display
4. Update periodic refresh cycle

### Custom Themes
Modify the `colors` dictionary in `setup_theme()`:
```python
self.colors = {
    'primary': '#your_color',
    'secondary': '#your_color',
    # ... add more colors
}
```

### Plugin Development
The modular design allows for easy plugin development:
- Create new monitoring classes
- Add to the main GUI initialization
- Integrate with existing logging and settings systems

## 📜 License & Credits

### Components Used
- **CustomTkinter**: Modern GUI framework
- **psutil**: System and process monitoring  
- **matplotlib**: Performance charting
- **tshark**: Network packet analysis
- **Your existing network_monitor.py**: WiFi monitoring integration
- **Your existing auto_update_macos.sh**: System update automation

### File Locations
- **Main Application**: `/Users/s9lt1/desktop/system_monitor_gui.py`
- **Launcher Script**: `/Users/s9lt1/desktop/launch_system_monitor.sh`
- **Settings File**: `/Users/s9lt1/desktop/system_monitor_settings.json`
- **Log File**: `/Users/s9lt1/desktop/system_monitor.log`
- **Network Monitor Integration**: Uses existing `/Users/s9lt1/desktop/network_monitor.py`
- **Auto-Update Integration**: Uses existing `/Users/s9lt1/desktop/auto_update_macos.sh`

## 🎉 Quick Start Checklist

1. ✅ Run `./launch_system_monitor.sh`
2. ✅ Click "Start Monitoring" 
3. ✅ Explore the different tabs
4. ✅ Configure Settings to your preference
5. ✅ Optional: Enable network capture
6. ✅ Optional: Check for system updates
7. ✅ Export logs or system reports as needed

**Enjoy your comprehensive system monitoring experience!** 🚀

---

*This tool integrates seamlessly with your existing network monitoring and auto-update scripts while providing a beautiful, modern interface for complete system management.*
