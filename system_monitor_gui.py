#!/usr/bin/env python3
"""
Advanced System Monitor GUI
A comprehensive system monitoring and management tool with modern UI design.
Integrates network monitoring, system performance, and auto-update functionality.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import customtkinter as ctk
import threading
import queue
import subprocess
import time
import json
import os
import datetime
import sys
import psutil
import platform
from pathlib import Path
import logging
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np
from collections import deque, defaultdict
import re

# Import components
sys.path.append('/Users/s9lt1/desktop')
from network_monitor import NetworkMonitor

# Set customtkinter appearance
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

# Modern icon set
ICONS = {
    'monitor': '🖥',
    'network': '🌐',
    'process': '⚙',
    'update': '🔄',
    'log': '📊',
    'settings': '⚙',
    'overview': '📈',
    'performance': '⚡',
    'start': '▶',
    'stop': '⏸',
    'export': '📤',
    'import': '📥',
    'cpu': '🧠',
    'memory': '💾',
    'disk': '💿',
    'active': '🟢',
    'inactive': '⭕',
    'success': '✅',
    'warning': '⚠',
    'error': '❌',
    'info': 'ℹ'
}

class SystemPerformanceMonitor:
    """System performance monitoring class"""
    
    def __init__(self):
        self.cpu_history = deque(maxlen=100)
        self.memory_history = deque(maxlen=100)
        self.disk_history = deque(maxlen=100)
        self.network_history = deque(maxlen=100)
        self.temperature_history = deque(maxlen=100)
        self.process_data = []
        
    def get_system_info(self):
        """Get basic system information"""
        try:
            return {
                'os': platform.system(),
                'os_version': platform.mac_ver()[0] if platform.system() == 'Darwin' else platform.version(),
                'architecture': platform.machine(),
                'hostname': platform.node(),
                'python_version': platform.python_version(),
                'cpu_cores': psutil.cpu_count(logical=False),
                'cpu_threads': psutil.cpu_count(logical=True),
                'total_memory': psutil.virtual_memory().total,
                'boot_time': psutil.boot_time()
            }
        except Exception as e:
            print(f"Error getting system info: {e}")
            return {}
    
    def get_cpu_usage(self):
        """Get CPU usage information"""
        try:
            # Use non-blocking CPU percent for better responsiveness
            cpu_percent = psutil.cpu_percent(interval=0.1, percpu=False)
            cpu_per_core = psutil.cpu_percent(interval=None, percpu=True)
            cpu_freq = psutil.cpu_freq()
            
            return {
                'overall': cpu_percent,
                'per_core': cpu_per_core,
                'frequency': cpu_freq.current if cpu_freq else 0,
                'frequency_max': cpu_freq.max if cpu_freq else 0
            }
        except Exception as e:
            print(f"Error getting CPU info: {e}")
            return {'overall': 0, 'per_core': [], 'frequency': 0}
    
    def get_memory_usage(self):
        """Get memory usage information"""
        try:
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            return {
                'total': memory.total,
                'available': memory.available,
                'used': memory.used,
                'percent': memory.percent,
                'swap_total': swap.total,
                'swap_used': swap.used,
                'swap_percent': swap.percent
            }
        except Exception as e:
            print(f"Error getting memory info: {e}")
            return {}
    
    def get_disk_usage(self):
        """Get disk usage information"""
        try:
            disk_info = []
            partitions = psutil.disk_partitions()
            
            for partition in partitions:
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    disk_info.append({
                        'device': partition.device,
                        'mountpoint': partition.mountpoint,
                        'fstype': partition.fstype,
                        'total': usage.total,
                        'used': usage.used,
                        'free': usage.free,
                        'percent': (usage.used / usage.total * 100) if usage.total > 0 else 0
                    })
                except (PermissionError, OSError):
                    continue
            
            # Get disk I/O stats
            disk_io = psutil.disk_io_counters()
            
            return {
                'partitions': disk_info,
                'io': {
                    'read_bytes': disk_io.read_bytes if disk_io else 0,
                    'write_bytes': disk_io.write_bytes if disk_io else 0,
                    'read_count': disk_io.read_count if disk_io else 0,
                    'write_count': disk_io.write_count if disk_io else 0
                }
            }
        except Exception as e:
            print(f"Error getting disk info: {e}")
            return {'partitions': [], 'io': {}}
    
    def get_network_usage(self):
        """Get network usage information"""
        try:
            net_io = psutil.net_io_counters()
            interfaces = psutil.net_io_counters(pernic=True)
            
            return {
                'total': {
                    'bytes_sent': net_io.bytes_sent if net_io else 0,
                    'bytes_recv': net_io.bytes_recv if net_io else 0,
                    'packets_sent': net_io.packets_sent if net_io else 0,
                    'packets_recv': net_io.packets_recv if net_io else 0
                },
                'interfaces': {name: {
                    'bytes_sent': stats.bytes_sent,
                    'bytes_recv': stats.bytes_recv,
                    'packets_sent': stats.packets_sent,
                    'packets_recv': stats.packets_recv
                } for name, stats in interfaces.items()}
            }
        except Exception as e:
            print(f"Error getting network info: {e}")
            return {}
    
    def get_running_processes(self, limit=20):
        """Get top running processes"""
        try:
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'memory_info', 'status']):
                try:
                    proc_info = proc.info
                    # Ensure cpu_percent is a valid number
                    if proc_info['cpu_percent'] is None:
                        proc_info['cpu_percent'] = 0.0
                    processes.append(proc_info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Sort by CPU usage with safe comparison
            processes.sort(key=lambda x: float(x.get('cpu_percent', 0) or 0), reverse=True)
            return processes[:limit]
            
        except Exception as e:
            print(f"Error getting processes: {e}")
            return []
    
    def get_temperature(self):
        """Get system temperature (macOS specific)"""
        try:
            # For macOS, try using powermetrics or other tools
            result = subprocess.run(['sudo', 'powermetrics', '-n', '1', '--samplers', 'smc'], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                # Parse temperature from output
                lines = result.stdout.split('\n')
                temp_data = {}
                for line in lines:
                    if 'CPU die temperature' in line:
                        temp = re.search(r'(\d+\.?\d*)\s*C', line)
                        if temp:
                            temp_data['cpu'] = float(temp.group(1))
                return temp_data
            
        except Exception as e:
            pass
            
        return {}


class AutoUpdateManager:
    """Auto-update functionality manager"""
    
    def __init__(self):
        self.script_path = "/Users/s9lt1/desktop/auto_update_macos.sh"
        self.is_running = False
        self.current_process = None
        self.log_callback = None
        
    def set_log_callback(self, callback):
        """Set callback for log messages"""
        self.log_callback = callback
        
    def log_message(self, message):
        """Log a message"""
        if self.log_callback:
            self.log_callback(message)
    
    def check_updates_available(self):
        """Check if updates are available"""
        try:
            updates = {}
            
            # Check macOS updates
            result = subprocess.run(['softwareupdate', '-l'], 
                                  capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                if "No new software available" not in result.stdout:
                    updates['macos'] = True
                else:
                    updates['macos'] = False
            
            # Check Homebrew updates
            if os.path.exists('/opt/homebrew/bin/brew') or os.path.exists('/usr/local/bin/brew'):
                result = subprocess.run(['brew', 'outdated'], 
                                      capture_output=True, text=True, timeout=30)
                if result.returncode == 0:
                    outdated_packages = len(result.stdout.strip().split('\n')) if result.stdout.strip() else 0
                    updates['homebrew'] = outdated_packages > 0
                    updates['homebrew_count'] = outdated_packages
            
            # Check Mac App Store updates
            try:
                result = subprocess.run(['mas', 'outdated'], 
                                      capture_output=True, text=True, timeout=30)
                if result.returncode == 0:
                    outdated_apps = len(result.stdout.strip().split('\n')) if result.stdout.strip() else 0
                    updates['mas'] = outdated_apps > 0
                    updates['mas_count'] = outdated_apps
            except FileNotFoundError:
                updates['mas'] = False
                
            return updates
            
        except Exception as e:
            self.log_message(f"Error checking updates: {e}")
            return {}
    
    def run_updates(self, update_types=None, callback=None):
        """Run auto-update script with specific update types"""
        if self.is_running:
            return False
            
        try:
            self.is_running = True
            
            # Build command
            cmd = ['bash', self.script_path]
            if update_types:
                cmd.extend(update_types)
            
            # Start process
            self.current_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            # Monitor output in thread
            def monitor_output():
                try:
                    while self.current_process and self.current_process.poll() is None:
                        line = self.current_process.stdout.readline()
                        if line:
                            if callback:
                                callback(line.strip())
                            self.log_message(line.strip())
                    
                    # Get final output
                    if self.current_process:
                        remaining_output = self.current_process.stdout.read()
                        if remaining_output:
                            for line in remaining_output.split('\n'):
                                if line.strip():
                                    if callback:
                                        callback(line.strip())
                                    self.log_message(line.strip())
                                    
                except Exception as e:
                    self.log_message(f"Error monitoring output: {e}")
                finally:
                    self.is_running = False
                    self.current_process = None
            
            thread = threading.Thread(target=monitor_output, daemon=True)
            thread.start()
            
            return True
            
        except Exception as e:
            self.is_running = False
            self.log_message(f"Error running updates: {e}")
            return False
    
    def stop_updates(self):
        """Stop running updates"""
        if self.current_process:
            try:
                self.current_process.terminate()
                self.current_process.wait(timeout=5)
            except:
                self.current_process.kill()
            finally:
                self.current_process = None
                self.is_running = False


class TsharkCapture:
    """Tshark packet capture integration"""
    
    def __init__(self):
        self.process = None
        self.capturing = False
        self.packets = deque(maxlen=1000)
        self.stats = defaultdict(int)
        
    def start_capture(self, interface="en0", filters="", callback=None):
        """Start packet capture"""
        if self.capturing:
            return False
            
        try:
            cmd = [
                "tshark", "-i", interface, "-c", "100",  # Limit packets
                "-T", "fields", "-e", "frame.time", "-e", "ip.src", 
                "-e", "ip.dst", "-e", "frame.protocols", "-e", "frame.len"
            ]
            
            if filters:
                cmd.append(filters)
                
            self.process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, bufsize=1
            )
            
            self.capturing = True
            
            def read_packets():
                while self.capturing and self.process:
                    try:
                        line = self.process.stdout.readline()
                        if not line:
                            break
                            
                        parts = line.strip().split('\t')
                        if len(parts) >= 5:
                            packet_info = {
                                'timestamp': parts[0],
                                'src_ip': parts[1],
                                'dst_ip': parts[2],
                                'protocols': parts[3],
                                'length': parts[4]
                            }
                            
                            self.packets.append(packet_info)
                            self.stats['total_packets'] += 1
                            
                            if callback:
                                callback(packet_info)
                                
                    except Exception as e:
                        print(f"Error reading packet: {e}")
                        break
                        
                self.capturing = False
                        
            thread = threading.Thread(target=read_packets, daemon=True)
            thread.start()
            
            return True
            
        except Exception as e:
            print(f"Error starting capture: {e}")
            return False
    
    def stop_capture(self):
        """Stop packet capture"""
        self.capturing = False
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except:
                self.process.kill()
            finally:
                self.process = None


class SettingsManager:
    """Settings management class"""
    
    def __init__(self, settings_file="/Users/s9lt1/desktop/system_monitor_settings.json"):
        self.settings_file = settings_file
        self.default_settings = {
            'update_interval': 5,
            'max_cpu_cores': 8,
            'temperature_unit': 'celsius',
            'auto_start_monitoring': True,
            'show_network_capture': True,
            'log_level': 'INFO',
            'theme': 'dark',
            'chart_history_length': 100,
            'auto_update_check': True,
            'notification_sound': True,
            'export_format': 'json'
        }
        self.settings = self.load_settings()
        
    def load_settings(self):
        """Load settings from file"""
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r') as f:
                    loaded_settings = json.load(f)
                    # Merge with defaults
                    settings = self.default_settings.copy()
                    settings.update(loaded_settings)
                    return settings
        except Exception as e:
            print(f"Error loading settings: {e}")
            
        return self.default_settings.copy()
    
    def save_settings(self):
        """Save settings to file"""
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings, f, indent=2)
        except Exception as e:
            print(f"Error saving settings: {e}")
    
    def get(self, key):
        """Get setting value"""
        return self.settings.get(key, self.default_settings.get(key))
    
    def set(self, key, value):
        """Set setting value"""
        self.settings[key] = value
        self.save_settings()


class LogManager:
    """Log management class"""
    
    def __init__(self, log_file="/Users/s9lt1/desktop/system_monitor.log"):
        self.log_file = log_file
        self.setup_logging()
        self.log_callbacks = []
        
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('SystemMonitor')
    
    def add_callback(self, callback):
        """Add callback for log messages"""
        self.log_callbacks.append(callback)
    
    def log(self, level, message):
        """Log message with specified level"""
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_msg = f"[{timestamp}] {level}: {message}"
        
        # Log to file
        if level == 'INFO':
            self.logger.info(message)
        elif level == 'WARNING':
            self.logger.warning(message)
        elif level == 'ERROR':
            self.logger.error(message)
        elif level == 'DEBUG':
            self.logger.debug(message)
        
        # Call callbacks
        for callback in self.log_callbacks:
            callback(log_msg)
    
    def info(self, message):
        self.log('INFO', message)
    
    def warning(self, message):
        self.log('WARNING', message)
    
    def error(self, message):
        self.log('ERROR', message)
    
    def debug(self, message):
        self.log('DEBUG', message)
    
    def export_logs(self, export_file):
        """Export logs to file"""
        try:
            with open(self.log_file, 'r') as source:
                with open(export_file, 'w') as dest:
                    dest.write(source.read())
            return True
        except Exception as e:
            self.error(f"Failed to export logs: {e}")
            return False


class SystemMonitorGUI:
    """Main GUI application"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Advanced System Monitor")
        self.root.geometry("1600x1000")
        
        # Initialize components
        self.settings = SettingsManager()
        self.log_manager = LogManager()
        self.performance_monitor = SystemPerformanceMonitor()
        self.network_monitor = NetworkMonitor()
        self.auto_updater = AutoUpdateManager()
        self.tshark_capture = TsharkCapture()
        
        # State variables
        self.monitoring_active = False
        self.capture_active = False
        self.update_active = False
        
        # Data queues
        self.status_queue = queue.Queue()
        self.log_queue = queue.Queue()
        
        # Setup callbacks
        self.log_manager.add_callback(self.queue_log_message)
        self.auto_updater.set_log_callback(self.queue_log_message)
        
        # Create GUI
        self.setup_theme()
        self.create_widgets()
        
        # Start periodic updates
        self.start_periodic_updates()
        
    def setup_theme(self):
        """Setup modern theme"""
        # Set color theme
        if self.settings.get('theme') == 'dark':
            ctk.set_appearance_mode("dark")
        else:
            ctk.set_appearance_mode("light")
            
        # Configure colors
        self.colors = {
            'primary': '#1f538d',
            'secondary': '#14375e', 
            'success': '#198754',
            'warning': '#ffc107',
            'danger': '#dc3545',
            'info': '#0dcaf0',
            'light': '#f8f9fa',
            'dark': '#212529',
            'bg_dark': '#1a1a1a',
            'bg_light': '#2d2d2d',
            'text_primary': '#ffffff',
            'text_secondary': '#b0b0b0'
        }
    
    def create_widgets(self):
        """Create the main GUI widgets"""
        # Main container
        self.main_frame = ctk.CTkFrame(self.root)
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Create header
        self.create_header()
        
        # Create main content area
        self.create_main_content()
        
        # Create status bar
        self.create_status_bar()
    
    def create_header(self):
        """Create header with controls"""
        header_frame = ctk.CTkFrame(self.main_frame)
        header_frame.pack(fill="x", pady=(0, 10))
        
        # Title
        title_label = ctk.CTkLabel(
            header_frame, 
            text="🖥️ Advanced System Monitor", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(side="left", padx=20, pady=15)
        
        # Control buttons
        button_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        button_frame.pack(side="right", padx=20, pady=10)
        
        self.monitor_btn = ctk.CTkButton(
            button_frame, 
            text="Start Monitoring",
            command=self.toggle_monitoring,
            width=140
        )
        self.monitor_btn.pack(side="left", padx=5)
        
        self.capture_btn = ctk.CTkButton(
            button_frame,
            text="Start Capture", 
            command=self.toggle_capture,
            width=140
        )
        self.capture_btn.pack(side="left", padx=5)
        
        self.update_btn = ctk.CTkButton(
            button_frame,
            text="Check Updates",
            command=self.check_updates,
            width=140
        )
        self.update_btn.pack(side="left", padx=5)
        
        self.settings_btn = ctk.CTkButton(
            button_frame,
            text="Settings",
            command=self.show_settings,
            width=100
        )
        self.settings_btn.pack(side="left", padx=5)
    
    def create_main_content(self):
        """Create main content area with tabs"""
        # Create notebook for tabs
        self.tabview = ctk.CTkTabview(self.main_frame, width=1560, height=700)
        self.tabview.pack(fill="both", expand=True)
        
        # Create tabs
        self.create_overview_tab()
        self.create_performance_tab()
        self.create_network_tab()
        self.create_processes_tab()
        self.create_updates_tab()
        self.create_logs_tab()
    
    def create_overview_tab(self):
        """Create system overview tab"""
        overview_tab = self.tabview.add("📊 Overview")
        
        # System info frame
        info_frame = ctk.CTkFrame(overview_tab)
        info_frame.pack(fill="x", pady=(0, 10))
        
        info_label = ctk.CTkLabel(info_frame, text="System Information", font=ctk.CTkFont(size=18, weight="bold"))
        info_label.pack(pady=10)
        
        # Create system info display
        self.system_info_text = ctk.CTkTextbox(info_frame, height=120)
        self.system_info_text.pack(fill="x", padx=20, pady=(0, 20))
        
        # Quick stats frame
        stats_frame = ctk.CTkFrame(overview_tab)
        stats_frame.pack(fill="both", expand=True)
        
        stats_label = ctk.CTkLabel(stats_frame, text="Live Statistics", font=ctk.CTkFont(size=18, weight="bold"))
        stats_label.pack(pady=10)
        
        # Create stats grid
        self.create_stats_grid(stats_frame)
    
    def create_stats_grid(self, parent):
        """Create statistics grid"""
        grid_frame = ctk.CTkFrame(parent)
        grid_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # CPU Usage
        self.cpu_frame = ctk.CTkFrame(grid_frame)
        self.cpu_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        cpu_label = ctk.CTkLabel(self.cpu_frame, text="CPU Usage", font=ctk.CTkFont(size=14, weight="bold"))
        cpu_label.pack(pady=5)
        
        self.cpu_progress = ctk.CTkProgressBar(self.cpu_frame)
        self.cpu_progress.pack(pady=5)
        
        self.cpu_label = ctk.CTkLabel(self.cpu_frame, text="0%")
        self.cpu_label.pack()
        
        # Memory Usage
        self.memory_frame = ctk.CTkFrame(grid_frame)
        self.memory_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        
        memory_label = ctk.CTkLabel(self.memory_frame, text="Memory Usage", font=ctk.CTkFont(size=14, weight="bold"))
        memory_label.pack(pady=5)
        
        self.memory_progress = ctk.CTkProgressBar(self.memory_frame)
        self.memory_progress.pack(pady=5)
        
        self.memory_label = ctk.CTkLabel(self.memory_frame, text="0%")
        self.memory_label.pack()
        
        # Disk Usage
        self.disk_frame = ctk.CTkFrame(grid_frame)
        self.disk_frame.grid(row=0, column=2, padx=10, pady=10, sticky="nsew")
        
        disk_label = ctk.CTkLabel(self.disk_frame, text="Disk Usage", font=ctk.CTkFont(size=14, weight="bold"))
        disk_label.pack(pady=5)
        
        self.disk_progress = ctk.CTkProgressBar(self.disk_frame)
        self.disk_progress.pack(pady=5)
        
        self.disk_label = ctk.CTkLabel(self.disk_frame, text="0%")
        self.disk_label.pack()
        
        # Network Activity
        self.network_frame = ctk.CTkFrame(grid_frame)
        self.network_frame.grid(row=0, column=3, padx=10, pady=10, sticky="nsew")
        
        network_label = ctk.CTkLabel(self.network_frame, text="Network", font=ctk.CTkFont(size=14, weight="bold"))
        network_label.pack(pady=5)
        
        self.network_label = ctk.CTkLabel(self.network_frame, text="0 KB/s")
        self.network_label.pack(pady=10)
        
        # Configure grid weights
        for i in range(4):
            grid_frame.grid_columnconfigure(i, weight=1)
    
    def create_performance_tab(self):
        """Create performance monitoring tab"""
        perf_tab = self.tabview.add("⚡ Performance")
        
        # Charts frame
        charts_frame = ctk.CTkFrame(perf_tab)
        charts_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Create performance charts
        self.create_performance_charts(charts_frame)
    
    def create_performance_charts(self, parent):
        """Create performance charts"""
        # CPU chart
        cpu_chart_frame = ctk.CTkFrame(parent)
        cpu_chart_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        cpu_label = ctk.CTkLabel(cpu_chart_frame, text="CPU Usage Over Time", font=ctk.CTkFont(size=16, weight="bold"))
        cpu_label.pack(pady=5)
        
        # Create matplotlib figure for CPU
        self.cpu_fig = Figure(figsize=(12, 3), facecolor='#2b2b2b')
        self.cpu_ax = self.cpu_fig.add_subplot(111, facecolor='#1e1e1e')
        self.cpu_ax.set_ylabel('CPU %', color='white')
        self.cpu_ax.tick_params(colors='white')
        self.cpu_line, = self.cpu_ax.plot([], [], color='#00ff41', linewidth=2)
        
        self.cpu_canvas = FigureCanvasTkAgg(self.cpu_fig, cpu_chart_frame)
        self.cpu_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Memory chart
        memory_chart_frame = ctk.CTkFrame(parent)
        memory_chart_frame.pack(fill="both", expand=True)
        
        memory_label = ctk.CTkLabel(memory_chart_frame, text="Memory Usage Over Time", font=ctk.CTkFont(size=16, weight="bold"))
        memory_label.pack(pady=5)
        
        # Create matplotlib figure for Memory
        self.memory_fig = Figure(figsize=(12, 3), facecolor='#2b2b2b')
        self.memory_ax = self.memory_fig.add_subplot(111, facecolor='#1e1e1e')
        self.memory_ax.set_ylabel('Memory %', color='white')
        self.memory_ax.tick_params(colors='white')
        self.memory_line, = self.memory_ax.plot([], [], color='#ff6b00', linewidth=2)
        
        self.memory_canvas = FigureCanvasTkAgg(self.memory_fig, memory_chart_frame)
        self.memory_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))
    
    def create_network_tab(self):
        """Create network monitoring tab"""
        network_tab = self.tabview.add("🌐 Network")
        
        # Network status frame
        status_frame = ctk.CTkFrame(network_tab)
        status_frame.pack(fill="x", pady=(0, 10))
        
        status_label = ctk.CTkLabel(status_frame, text="Network Status", font=ctk.CTkFont(size=18, weight="bold"))
        status_label.pack(pady=10)
        
        self.network_status_text = ctk.CTkTextbox(status_frame, height=200)
        self.network_status_text.pack(fill="x", padx=20, pady=(0, 20))
        
        # Packet capture frame
        capture_frame = ctk.CTkFrame(network_tab)
        capture_frame.pack(fill="both", expand=True)
        
        capture_label = ctk.CTkLabel(capture_frame, text="Recent Packets", font=ctk.CTkFont(size=18, weight="bold"))
        capture_label.pack(pady=10)
        
        # Packet display
        self.packet_text = ctk.CTkTextbox(capture_frame)
        self.packet_text.pack(fill="both", expand=True, padx=20, pady=(0, 20))
    
    def create_processes_tab(self):
        """Create processes monitoring tab"""
        processes_tab = self.tabview.add("⚙️ Processes")
        
        # Processes frame
        proc_frame = ctk.CTkFrame(processes_tab)
        proc_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        proc_label = ctk.CTkLabel(proc_frame, text="Top Processes", font=ctk.CTkFont(size=18, weight="bold"))
        proc_label.pack(pady=10)
        
        # Process list
        self.process_text = ctk.CTkTextbox(proc_frame)
        self.process_text.pack(fill="both", expand=True, padx=20, pady=(0, 20))
    
    def create_updates_tab(self):
        """Create system updates tab"""
        updates_tab = self.tabview.add("🔄 Updates")
        
        # Update controls frame
        controls_frame = ctk.CTkFrame(updates_tab)
        controls_frame.pack(fill="x", pady=(0, 10))
        
        controls_label = ctk.CTkLabel(controls_frame, text="System Updates", font=ctk.CTkFont(size=18, weight="bold"))
        controls_label.pack(pady=10)
        
        # Update buttons
        button_frame = ctk.CTkFrame(controls_frame, fg_color="transparent")
        button_frame.pack(pady=10)
        
        self.check_updates_btn = ctk.CTkButton(
            button_frame,
            text="Check Updates",
            command=self.check_updates,
            width=140
        )
        self.check_updates_btn.pack(side="left", padx=5)
        
        self.run_updates_btn = ctk.CTkButton(
            button_frame,
            text="Run Updates",
            command=self.run_updates,
            width=140
        )
        self.run_updates_btn.pack(side="left", padx=5)
        
        self.stop_updates_btn = ctk.CTkButton(
            button_frame,
            text="Stop Updates",
            command=self.stop_updates,
            width=140,
            state="disabled"
        )
        self.stop_updates_btn.pack(side="left", padx=5)
        
        # Update output frame
        output_frame = ctk.CTkFrame(updates_tab)
        output_frame.pack(fill="both", expand=True)
        
        output_label = ctk.CTkLabel(output_frame, text="Update Output", font=ctk.CTkFont(size=16, weight="bold"))
        output_label.pack(pady=10)
        
        self.update_output_text = ctk.CTkTextbox(output_frame)
        self.update_output_text.pack(fill="both", expand=True, padx=20, pady=(0, 20))
    
    def create_logs_tab(self):
        """Create logs tab"""
        logs_tab = self.tabview.add("📋 Logs")
        
        # Log controls
        controls_frame = ctk.CTkFrame(logs_tab)
        controls_frame.pack(fill="x", pady=(0, 10))
        
        controls_label = ctk.CTkLabel(controls_frame, text="Application Logs", font=ctk.CTkFont(size=18, weight="bold"))
        controls_label.pack(pady=10)
        
        # Log buttons
        button_frame = ctk.CTkFrame(controls_frame, fg_color="transparent")
        button_frame.pack(pady=10)
        
        self.clear_logs_btn = ctk.CTkButton(
            button_frame,
            text="Clear Logs",
            command=self.clear_logs,
            width=120
        )
        self.clear_logs_btn.pack(side="left", padx=5)
        
        self.export_logs_btn = ctk.CTkButton(
            button_frame,
            text="Export Logs",
            command=self.export_logs,
            width=120
        )
        self.export_logs_btn.pack(side="left", padx=5)
        
        # Log display
        log_frame = ctk.CTkFrame(logs_tab)
        log_frame.pack(fill="both", expand=True)
        
        self.log_text = ctk.CTkTextbox(log_frame)
        self.log_text.pack(fill="both", expand=True, padx=20, pady=20)
    
    def create_status_bar(self):
        """Create status bar"""
        self.status_frame = ctk.CTkFrame(self.main_frame, height=30)
        self.status_frame.pack(fill="x", pady=(10, 0))
        
        self.status_label = ctk.CTkLabel(self.status_frame, text="Ready")
        self.status_label.pack(side="left", padx=10)
        
        # Connection indicators
        indicator_frame = ctk.CTkFrame(self.status_frame, fg_color="transparent")
        indicator_frame.pack(side="right", padx=10)
        
        self.monitor_indicator = ctk.CTkLabel(indicator_frame, text="⭕ Monitor", text_color="gray")
        self.monitor_indicator.pack(side="right", padx=5)
        
        self.capture_indicator = ctk.CTkLabel(indicator_frame, text="⭕ Capture", text_color="gray")
        self.capture_indicator.pack(side="right", padx=5)
    
    def show_settings(self):
        """Show settings dialog"""
        settings_window = ctk.CTkToplevel(self.root)
        settings_window.title("Settings")
        settings_window.geometry("500x600")
        
        # Settings title
        title_label = ctk.CTkLabel(settings_window, text="Settings", font=ctk.CTkFont(size=20, weight="bold"))
        title_label.pack(pady=20)
        
        # Settings frame
        settings_frame = ctk.CTkScrollableFrame(settings_window)
        settings_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Update interval
        interval_label = ctk.CTkLabel(settings_frame, text="Update Interval (seconds):")
        interval_label.pack(anchor="w", pady=(10, 0))
        
        interval_var = tk.StringVar(value=str(self.settings.get('update_interval')))
        interval_entry = ctk.CTkEntry(settings_frame, textvariable=interval_var)
        interval_entry.pack(fill="x", pady=(0, 10))
        
        # Theme selection
        theme_label = ctk.CTkLabel(settings_frame, text="Theme:")
        theme_label.pack(anchor="w", pady=(10, 0))
        
        theme_var = tk.StringVar(value=self.settings.get('theme'))
        theme_combo = ctk.CTkComboBox(settings_frame, values=["dark", "light"], variable=theme_var)
        theme_combo.pack(fill="x", pady=(0, 10))
        
        # Auto-start monitoring
        autostart_var = tk.BooleanVar(value=self.settings.get('auto_start_monitoring'))
        autostart_check = ctk.CTkCheckBox(settings_frame, text="Auto-start monitoring", variable=autostart_var)
        autostart_check.pack(anchor="w", pady=5)
        
        # Show network capture
        capture_var = tk.BooleanVar(value=self.settings.get('show_network_capture'))
        capture_check = ctk.CTkCheckBox(settings_frame, text="Show network capture", variable=capture_var)
        capture_check.pack(anchor="w", pady=5)
        
        # Auto update check
        auto_update_var = tk.BooleanVar(value=self.settings.get('auto_update_check'))
        auto_update_check = ctk.CTkCheckBox(settings_frame, text="Auto-check for updates", variable=auto_update_var)
        auto_update_check.pack(anchor="w", pady=5)
        
        # Buttons
        button_frame = ctk.CTkFrame(settings_window)
        button_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        def save_settings():
            try:
                self.settings.set('update_interval', int(interval_var.get()))
                self.settings.set('theme', theme_var.get())
                self.settings.set('auto_start_monitoring', autostart_var.get())
                self.settings.set('show_network_capture', capture_var.get())
                self.settings.set('auto_update_check', auto_update_var.get())
                
                self.log_manager.info("Settings saved successfully")
                settings_window.destroy()
                
                # Apply theme change
                if theme_var.get() != ctk.get_appearance_mode().lower():
                    ctk.set_appearance_mode(theme_var.get())
                    
            except Exception as e:
                self.log_manager.error(f"Error saving settings: {e}")
        
        save_btn = ctk.CTkButton(button_frame, text="Save", command=save_settings)
        save_btn.pack(side="right", padx=5)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Cancel", command=settings_window.destroy)
        cancel_btn.pack(side="right")
    
    def queue_log_message(self, message):
        """Queue log message for GUI display"""
        self.log_queue.put(message)
    
    def toggle_monitoring(self):
        """Toggle system monitoring"""
        if not self.monitoring_active:
            self.start_monitoring()
        else:
            self.stop_monitoring()
    
    def start_monitoring(self):
        """Start system monitoring"""
        self.monitoring_active = True
        self.monitor_btn.configure(text="Stop Monitoring")
        self.monitor_indicator.configure(text="🟢 Monitor", text_color="green")
        self.status_label.configure(text="System monitoring active")
        self.log_manager.info("System monitoring started")
    
    def stop_monitoring(self):
        """Stop system monitoring"""
        self.monitoring_active = False
        self.monitor_btn.configure(text="Start Monitoring")
        self.monitor_indicator.configure(text="⭕ Monitor", text_color="gray")
        self.status_label.configure(text="System monitoring stopped")
        self.log_manager.info("System monitoring stopped")
    
    def toggle_capture(self):
        """Toggle network capture"""
        if not self.capture_active:
            self.start_capture()
        else:
            self.stop_capture()
    
    def start_capture(self):
        """Start network capture"""
        if self.tshark_capture.start_capture("en0", "", self.packet_callback):
            self.capture_active = True
            self.capture_btn.configure(text="Stop Capture")
            self.capture_indicator.configure(text="🟢 Capture", text_color="green")
            self.status_label.configure(text="Network capture active")
            self.log_manager.info("Network capture started")
        else:
            self.log_manager.error("Failed to start network capture")
    
    def stop_capture(self):
        """Stop network capture"""
        self.tshark_capture.stop_capture()
        self.capture_active = False
        self.capture_btn.configure(text="Start Capture")
        self.capture_indicator.configure(text="⭕ Capture", text_color="gray")
        self.status_label.configure(text="Network capture stopped")
        self.log_manager.info("Network capture stopped")
    
    def packet_callback(self, packet):
        """Callback for received packets"""
        packet_info = f"[{packet.get('timestamp', 'Unknown')}] {packet.get('src_ip', 'Unknown')} -> {packet.get('dst_ip', 'Unknown')} ({packet.get('protocols', 'Unknown')})\n"
        
        # Add to GUI queue for display
        self.root.after_idle(lambda: self.update_packet_display(packet_info))
    
    def update_packet_display(self, packet_info):
        """Update packet display in GUI"""
        self.packet_text.insert("end", packet_info)
        self.packet_text.see("end")
        
        # Limit displayed packets
        lines = self.packet_text.get("1.0", "end").split('\n')
        if len(lines) > 100:
            self.packet_text.delete("1.0", f"{len(lines)-100}.0")
    
    def check_updates(self):
        """Check for available updates"""
        self.log_manager.info("Checking for updates...")
        self.update_output_text.insert("end", "Checking for updates...\n")
        
        def check_thread():
            updates = self.auto_updater.check_updates_available()
            
            self.root.after_idle(lambda: self.display_update_results(updates))
        
        threading.Thread(target=check_thread, daemon=True).start()
    
    def display_update_results(self, updates):
        """Display update check results"""
        if updates:
            self.update_output_text.insert("end", "\n=== Available Updates ===\n")
            
            if updates.get('macos'):
                self.update_output_text.insert("end", "✅ macOS updates available\n")
            
            if updates.get('homebrew'):
                count = updates.get('homebrew_count', 0)
                self.update_output_text.insert("end", f"✅ Homebrew: {count} packages to update\n")
            
            if updates.get('mas'):
                count = updates.get('mas_count', 0)
                self.update_output_text.insert("end", f"✅ Mac App Store: {count} apps to update\n")
            
            if not any(updates.values()):
                self.update_output_text.insert("end", "✅ All systems are up to date\n")
                
        else:
            self.update_output_text.insert("end", "❌ Error checking for updates\n")
        
        self.update_output_text.see("end")
    
    def run_updates(self):
        """Run system updates"""
        if self.update_active:
            return
            
        self.update_active = True
        self.run_updates_btn.configure(state="disabled")
        self.stop_updates_btn.configure(state="normal")
        self.update_output_text.insert("end", "\n=== Starting Updates ===\n")
        
        def update_callback(line):
            self.root.after_idle(lambda: self.update_output_text.insert("end", f"{line}\n") or self.update_output_text.see("end"))
        
        success = self.auto_updater.run_updates(callback=update_callback)
        
        if not success:
            self.update_output_text.insert("end", "❌ Failed to start updates\n")
            self.update_active = False
            self.run_updates_btn.configure(state="normal")
            self.stop_updates_btn.configure(state="disabled")
    
    def stop_updates(self):
        """Stop running updates"""
        self.auto_updater.stop_updates()
        self.update_active = False
        self.run_updates_btn.configure(state="normal")
        self.stop_updates_btn.configure(state="disabled")
        self.update_output_text.insert("end", "\n=== Updates Stopped ===\n")
        self.update_output_text.see("end")
    
    def clear_logs(self):
        """Clear log display"""
        self.log_text.delete("1.0", "end")
        self.log_manager.info("Log display cleared")
    
    def export_logs(self):
        """Export logs to file"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".log",
                filetypes=[("Log files", "*.log"), ("Text files", "*.txt"), ("All files", "*.*")]
            )
            
            if filename:
                if self.log_manager.export_logs(filename):
                    self.log_manager.info(f"Logs exported to {filename}")
                else:
                    self.log_manager.error("Failed to export logs")
        except Exception as e:
            self.log_manager.error(f"Error exporting logs: {e}")
    
    def start_periodic_updates(self):
        """Start periodic GUI updates"""
        def update_loop():
            if self.monitoring_active:
                self.update_system_stats()
                self.update_performance_charts()
                self.update_network_status()
                self.update_processes()
            
            self.update_system_info()
            self.process_log_queue()
            
            # Schedule next update
            interval = self.settings.get('update_interval') * 1000
            self.root.after(interval, update_loop)
        
        # Start initial update
        self.root.after(1000, update_loop)
    
    def update_system_info(self):
        """Update system information display"""
        try:
            info = self.performance_monitor.get_system_info()
            
            info_text = f"""System: {info.get('os', 'Unknown')} {info.get('os_version', '')}
Hostname: {info.get('hostname', 'Unknown')}
Architecture: {info.get('architecture', 'Unknown')}
CPU Cores: {info.get('cpu_cores', 'Unknown')} cores, {info.get('cpu_threads', 'Unknown')} threads
Memory: {info.get('total_memory', 0) // (1024**3):.1f} GB
Python: {info.get('python_version', 'Unknown')}
Uptime: {datetime.timedelta(seconds=int(time.time() - info.get('boot_time', time.time())))}"""
            
            self.system_info_text.delete("1.0", "end")
            self.system_info_text.insert("1.0", info_text)
            
        except Exception as e:
            self.log_manager.error(f"Error updating system info: {e}")
    
    def update_system_stats(self):
        """Update system statistics"""
        try:
            # CPU usage
            cpu_data = self.performance_monitor.get_cpu_usage()
            cpu_percent = cpu_data.get('overall', 0)
            self.cpu_progress.set(cpu_percent / 100)
            self.cpu_label.configure(text=f"{cpu_percent:.1f}%")
            
            # Memory usage
            memory_data = self.performance_monitor.get_memory_usage()
            memory_percent = memory_data.get('percent', 0)
            self.memory_progress.set(memory_percent / 100)
            self.memory_label.configure(text=f"{memory_percent:.1f}%")
            
            # Disk usage
            disk_data = self.performance_monitor.get_disk_usage()
            if disk_data.get('partitions'):
                main_disk = disk_data['partitions'][0]
                disk_percent = main_disk.get('percent', 0)
                self.disk_progress.set(disk_percent / 100)
                self.disk_label.configure(text=f"{disk_percent:.1f}%")
            
            # Network usage
            network_data = self.performance_monitor.get_network_usage()
            if network_data.get('total'):
                bytes_recv = network_data['total'].get('bytes_recv', 0)
                self.network_label.configure(text=f"{bytes_recv // 1024} KB/s")
                
            # Store history
            self.performance_monitor.cpu_history.append(cpu_percent)
            self.performance_monitor.memory_history.append(memory_percent)
            
        except Exception as e:
            self.log_manager.error(f"Error updating system stats: {e}")
    
    def update_performance_charts(self):
        """Update performance charts"""
        try:
            # Update CPU chart
            if len(self.performance_monitor.cpu_history) > 1:
                x_data = list(range(len(self.performance_monitor.cpu_history)))
                y_data = list(self.performance_monitor.cpu_history)
                
                self.cpu_line.set_data(x_data, y_data)
                self.cpu_ax.relim()
                self.cpu_ax.autoscale_view()
                self.cpu_canvas.draw_idle()
            
            # Update Memory chart
            if len(self.performance_monitor.memory_history) > 1:
                x_data = list(range(len(self.performance_monitor.memory_history)))
                y_data = list(self.performance_monitor.memory_history)
                
                self.memory_line.set_data(x_data, y_data)
                self.memory_ax.relim()
                self.memory_ax.autoscale_view()
                self.memory_canvas.draw_idle()
                
        except Exception as e:
            self.log_manager.error(f"Error updating charts: {e}")
    
    def update_network_status(self):
        """Update network status display"""
        try:
            # Get network monitor data if available
            network_info = {}  # Placeholder - integrate with your network monitor
            
            status_text = f"""Network Status - {datetime.datetime.now().strftime('%H:%M:%S')}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Connection: {'Active' if self.capture_active else 'Inactive'}
Packets Captured: {len(self.tshark_capture.packets)}
Total Packets: {self.tshark_capture.stats.get('total_packets', 0)}
"""
            
            self.network_status_text.delete("1.0", "end")
            self.network_status_text.insert("1.0", status_text)
            
        except Exception as e:
            self.log_manager.error(f"Error updating network status: {e}")
    
    def update_processes(self):
        """Update process list"""
        try:
            processes = self.performance_monitor.get_running_processes(20)
            
            process_text = f"Top Processes - {datetime.datetime.now().strftime('%H:%M:%S')}\n"
            process_text += "━" * 80 + "\n"
            process_text += f"{'PID':<8} {'Name':<20} {'CPU%':<8} {'Memory%':<10} {'Status':<10}\n"
            process_text += "─" * 80 + "\n"
            
            for proc in processes:
                process_text += f"{proc.get('pid', 0):<8} {proc.get('name', 'Unknown')[:19]:<20} {proc.get('cpu_percent', 0):<8.1f} {proc.get('memory_percent', 0):<10.1f} {proc.get('status', 'Unknown'):<10}\n"
            
            self.process_text.delete("1.0", "end")
            self.process_text.insert("1.0", process_text)
            
        except Exception as e:
            self.log_manager.error(f"Error updating processes: {e}")
    
    def process_log_queue(self):
        """Process queued log messages"""
        while not self.log_queue.empty():
            try:
                message = self.log_queue.get_nowait()
                self.log_text.insert("end", f"{message}\n")
                self.log_text.see("end")
            except queue.Empty:
                break
    
    def on_closing(self):
        """Handle application closing"""
        if self.monitoring_active:
            self.stop_monitoring()
        if self.capture_active:
            self.stop_capture()
        if self.update_active:
            self.stop_updates()
        
        self.log_manager.info("Application closing")
        self.root.quit()
        self.root.destroy()


def main():
    """Main function to start the GUI"""
    # Install customtkinter if not available
    try:
        import customtkinter as ctk
    except ImportError:
        print("Installing customtkinter...")
        subprocess.run([sys.executable, "-m", "pip", "install", "customtkinter"])
        import customtkinter as ctk
    
    try:
        import psutil
    except ImportError:
        print("Installing psutil...")
        subprocess.run([sys.executable, "-m", "pip", "install", "psutil"])
        import psutil
    
    root = ctk.CTk()
    app = SystemMonitorGUI(root)
    
    # Handle window closing
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    
    # Start the GUI
    root.mainloop()


if __name__ == "__main__":
    main()
