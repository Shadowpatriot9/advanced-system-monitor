# Advanced System Monitor

A comprehensive real-time system monitoring and management application for macOS featuring a modern GUI, network analysis, system performance tracking, and automated update management.

![System Monitor](https://img.shields.io/badge/Platform-macOS-blue)
![Python](https://img.shields.io/badge/Python-3.8%2B-green)
![License](https://img.shields.io/badge/License-MIT-brightgreen)

## 🚀 Features

### 📊 **System Performance Monitoring**
- Real-time CPU, memory, disk, and network usage tracking
- Multi-core CPU monitoring with per-core statistics
- Interactive performance charts and graphs
- System information overview and uptime tracking

### 🌐 **Network Analysis**
- Live network packet capture using tshark integration
- Real-time packet analysis and filtering
- Network interface monitoring
- Connection statistics and protocol analysis

### ⚙️ **Process Management**
- Top processes monitoring with CPU and memory usage
- Real-time process status updates
- Process filtering and search capabilities

### 🔄 **Auto-Update Management**
- macOS system updates integration
- Homebrew package updates
- Mac App Store application updates
- Background update checking with live progress monitoring

### 🎨 **Modern User Interface**
- Dark/light theme support
- Customizable update intervals
- Tabbed interface for organized data viewing
- Real-time status indicators
- Log export capabilities

## 🛠️ Installation

### Prerequisites
- macOS 10.15 (Catalina) or later
- Python 3.8 or higher
- Homebrew (for package management)

### Quick Installation
```bash
# Clone the repository
git clone https://github.com/your-username/advanced-system-monitor.git
cd advanced-system-monitor

# Install dependencies
pip3 install -r requirements.txt

# Install system tools
brew install wireshark mas

# Make scripts executable
chmod +x *.sh

# Launch the application
./launch_system_monitor.sh
```

### Manual Installation
1. **Install Python dependencies:**
   ```bash
   pip3 install customtkinter psutil matplotlib numpy
   ```

2. **Install system tools:**
   ```bash
   brew install wireshark mas
   ```

3. **Set up permissions for network capture:**
   ```bash
   sudo chgrp wheel /opt/homebrew/bin/tshark
   sudo chmod 754 /opt/homebrew/bin/tshark
   ```

## 🎯 Usage

### Launch the Application
```bash
./launch_system_monitor.sh
```

### Basic Operations
1. **Start System Monitoring**: Click "Start Monitoring" to begin real-time system tracking
2. **Network Capture**: Click "Start Capture" to begin packet analysis
3. **Update Management**: Use the "Updates" tab to check for and install system updates
4. **Settings**: Customize intervals, themes, and preferences via the Settings dialog

### Features Overview

#### System Overview Tab
- Real-time system information
- Live performance statistics
- CPU, memory, disk usage indicators

#### Performance Tab
- Interactive CPU and memory usage charts
- Historical performance data
- Configurable chart time windows

#### Network Tab
- Live packet capture display
- Network interface statistics
- Protocol analysis

#### Processes Tab
- Top processes by CPU/memory usage
- Process status monitoring
- Sortable process list

#### Updates Tab
- System update checking
- Automated update execution
- Live update progress monitoring

#### Logs Tab
- Application event logs
- Exportable log data
- Configurable log levels

## 📁 File Structure

```
advanced-system-monitor/
├── system_monitor_gui.py          # Main application
├── network_monitor.py             # Network monitoring component
├── auto_update_macos.sh          # Update automation script
├── launch_system_monitor.sh      # Application launcher
├── system_monitor_settings.json  # Configuration file
├── requirements.txt              # Python dependencies
├── README.md                     # This file
├── TECHNICAL_DOCUMENTATION.md    # Technical architecture docs
└── docs/                         # Additional documentation
    ├── INSTALLATION.md
    ├── TROUBLESHOOTING.md
    └── API_REFERENCE.md
```

## ⚙️ Configuration

The application uses `system_monitor_settings.json` for configuration:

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

### Customizable Settings
- **Update Interval**: System monitoring refresh rate (1-60 seconds)
- **Theme**: Dark or light mode
- **Auto-start**: Automatic monitoring on launch
- **Network Capture**: Enable/disable packet capture features
- **Chart History**: Number of data points to retain in charts

## 🔧 Troubleshooting

### Common Issues

#### Network Capture Not Working
```bash
# Check tshark installation
which tshark

# Verify permissions
ls -la /opt/homebrew/bin/tshark

# Reinstall if needed
brew reinstall wireshark
```

#### Python Dependencies Missing
```bash
# Install all required packages
pip3 install customtkinter psutil matplotlib numpy

# Or use the requirements file
pip3 install -r requirements.txt
```

#### Permission Errors
```bash
# For network capture permissions
sudo usermod -a -G wireshark $USER

# For system monitoring
# Some features may require running with elevated privileges
```

### Performance Optimization
- Increase update intervals for lower system impact
- Disable network capture if not needed
- Limit chart history length for better memory usage

## 🏗️ Architecture

The application follows a modular architecture:

- **SystemMonitorGUI**: Main application controller
- **SystemPerformanceMonitor**: System metrics collection
- **AutoUpdateManager**: Update management and automation
- **TsharkCapture**: Network packet analysis
- **SettingsManager**: Configuration management
- **LogManager**: Centralized logging

For detailed technical information, see [TECHNICAL_DOCUMENTATION.md](TECHNICAL_DOCUMENTATION.md).

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes
4. Add tests if applicable
5. Commit your changes: `git commit -m 'Add feature'`
6. Push to the branch: `git push origin feature-name`
7. Submit a pull request

### Development Setup
```bash
# Clone your fork
git clone https://github.com/your-username/advanced-system-monitor.git

# Create development environment
python3 -m venv venv
source venv/bin/activate

# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
python -m pytest tests/
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **CustomTkinter** - Modern UI framework
- **psutil** - System and process monitoring
- **matplotlib** - Data visualization
- **tshark/Wireshark** - Network packet analysis
- **Homebrew** - Package management integration

## 📊 System Requirements

- **OS**: macOS 10.15+ (Catalina or later)
- **Python**: 3.8 or higher
- **Memory**: 4 GB RAM minimum, 8 GB recommended
- **Storage**: 100 MB available space
- **Network**: Optional (for packet capture features)

## 🔮 Roadmap

- [ ] **Cloud Integration** - Support for cloud-based monitoring
- [ ] **Machine Learning** - Predictive analytics for system performance
- [ ] **Mobile Companion** - iOS/Android companion app
- [ ] **Multi-System Support** - Monitor multiple machines
- [ ] **Custom Alerts** - Configurable system alerts and notifications
- [ ] **Plugin System** - Extensible monitoring modules
- [ ] **REST API** - External integration capabilities

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/your-username/advanced-system-monitor/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-username/advanced-system-monitor/discussions)
- **Email**: support@your-domain.com

---

**Made with ❤️ for macOS system administrators and power users**
