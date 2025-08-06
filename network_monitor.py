#!/usr/bin/env python3
"""
Network Monitor Script
Monitors WiFi connectivity and logs network diagnostics for troubleshooting disconnection issues.
"""

import subprocess
import time
import json
import os
import datetime
import signal
import sys
from pathlib import Path
import logging
from typing import Dict, List, Optional, Tuple

class NetworkMonitor:
    def __init__(self, log_file: str = "network_monitor.log", check_interval: int = 30):
        self.log_file = log_file
        self.check_interval = check_interval
        self.running = True
        
        # Create log directory structure
        self.setup_log_directories()
        self.setup_logging()
        
        # Signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def setup_log_directories(self):
        """Create organized log directory structure"""
        # Create main log directory on desktop
        desktop_path = Path.home() / "Desktop"
        self.log_base_dir = desktop_path / "NetworkMonitor_Logs"
        self.log_base_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        self.technical_logs_dir = self.log_base_dir / "Technical_Logs"
        self.summary_logs_dir = self.log_base_dir / "Summary_Logs"
        self.json_logs_dir = self.log_base_dir / "JSON_Data"
        
        self.technical_logs_dir.mkdir(exist_ok=True)
        self.summary_logs_dir.mkdir(exist_ok=True)
        self.json_logs_dir.mkdir(exist_ok=True)
        
        # Create today's date subdirectories
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        self.today_technical_dir = self.technical_logs_dir / today
        self.today_summary_dir = self.summary_logs_dir / today
        self.today_json_dir = self.json_logs_dir / today
        
        self.today_technical_dir.mkdir(exist_ok=True)
        self.today_summary_dir.mkdir(exist_ok=True)
        self.today_json_dir.mkdir(exist_ok=True)
    
    def setup_logging(self):
        """Setup logging configuration"""
        # Create timestamp for log files
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Technical log file (detailed)
        self.technical_log_file = self.today_technical_dir / f"technical_{timestamp}.log"
        
        # Summary log file (high-level)
        self.summary_log_file = self.today_summary_dir / f"summary_{timestamp}.log"
        
        # Setup technical logger (detailed)
        technical_logger = logging.getLogger('technical')
        technical_logger.setLevel(logging.INFO)
        technical_handler = logging.FileHandler(self.technical_log_file)
        technical_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        technical_logger.addHandler(technical_handler)
        self.technical_logger = technical_logger
        
        # Setup summary logger (high-level)
        summary_logger = logging.getLogger('summary')
        summary_logger.setLevel(logging.INFO)
        summary_handler = logging.FileHandler(self.summary_log_file)
        summary_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
        summary_logger.addHandler(summary_handler)
        self.summary_logger = summary_logger
        
        # Setup console logger
        console_logger = logging.getLogger('console')
        console_logger.setLevel(logging.INFO)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        console_logger.addHandler(console_handler)
        self.console_logger = console_logger
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        self.console_logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
    
    def run_command(self, command: List[str], timeout: int = 10) -> Tuple[bool, str]:
        """Run a shell command and return success status and output"""
        try:
            result = subprocess.run(
                command, 
                capture_output=True, 
                text=True, 
                timeout=timeout
            )
            return result.returncode == 0, result.stdout.strip()
        except subprocess.TimeoutExpired:
            return False, "Command timed out"
        except Exception as e:
            return False, str(e)
    
    def get_wifi_info(self) -> Dict:
        """Get current WiFi information"""
        wifi_info = {
            "ssid": None,
            "signal_strength": None,
            "channel": None,
            "security": None,
            "ip_address": None,
            "router_ip": None
        }
        
        # Get WiFi SSID and signal strength (macOS)
        # Try system_profiler first (most reliable) - use longer timeout
        success, output = self.run_command(["system_profiler", "SPAirPortDataType"], timeout=30)
        if success:
            lines = output.split('\n')
            for i, line in enumerate(lines):
                if 'Current Network Information:' in line:
                    # Look for the next line that contains a network name
                    for j in range(i+1, min(i+10, len(lines))):
                        if ':' in lines[j] and not any(x in lines[j] for x in ['PHY Mode', 'Channel', 'Country Code', 'Network Type', 'Security', 'Signal / Noise', 'Transmit Rate', 'MCS Index']):
                            try:
                                ssid = lines[j].strip().rstrip(':')
                                wifi_info["ssid"] = ssid
                                break
                            except:
                                pass
                    break
        
        # Fallback to networksetup if system_profiler fails
        if not wifi_info["ssid"]:
            success, output = self.run_command(["networksetup", "-getairportnetwork", "en0"])
            if success and "Current Wi-Fi Network:" in output:
                try:
                    ssid = output.split("Current Wi-Fi Network:")[1].strip()
                    wifi_info["ssid"] = ssid
                except:
                    pass
        
        # Get signal strength and channel from system_profiler
        if not wifi_info.get("signal_strength") or not wifi_info.get("channel"):
            success, output = self.run_command(["system_profiler", "SPAirPortDataType"], timeout=30)
            if success:
                lines = output.split('\n')
                for i, line in enumerate(lines):
                    if 'Current Network Information:' in line:
                        # Look for signal strength and channel in the next few lines
                        for j in range(i+1, min(i+15, len(lines))):
                            if 'Signal / Noise:' in lines[j]:
                                try:
                                    signal_part = lines[j].split('Signal / Noise:')[1].strip()
                                    rssi = int(signal_part.split('dBm')[0].strip())
                                    wifi_info["signal_strength"] = rssi
                                except:
                                    pass
                            elif 'Channel:' in lines[j]:
                                try:
                                    channel_part = lines[j].split('Channel:')[1].strip()
                                    channel = channel_part.split('(')[0].strip()
                                    wifi_info["channel"] = channel
                                except:
                                    pass
                        break
        
        # Fallback to airport command if system_profiler didn't work
        if not wifi_info.get("signal_strength") or not wifi_info.get("channel"):
            try:
                success, output = self.run_command(["/System/Library/PrivateFrameworks/Apple80211.framework/Versions/Current/Resources/airport", "-I"])
                if success:
                    for line in output.split('\n'):
                        if 'agrCtlRSSI:' in line:
                            try:
                                rssi = int(line.split(':')[1].strip())
                                wifi_info["signal_strength"] = rssi
                            except:
                                pass
                        elif 'channel:' in line:
                            try:
                                channel = line.split(':')[1].strip()
                                wifi_info["channel"] = channel
                            except:
                                pass
            except:
                pass
        
        # Get IP address
        success, output = self.run_command(["ifconfig", "en0"])
        if success:
            for line in output.split('\n'):
                if 'inet ' in line and not '127.0.0.1' in line:
                    try:
                        ip = line.split('inet ')[1].split(' ')[0]
                        wifi_info["ip_address"] = ip
                    except:
                        pass
        
        # Get router IP (gateway)
        success, output = self.run_command(["netstat", "-nr", "-f", "inet"])
        if success:
            for line in output.split('\n'):
                if 'default' in line and 'en0' in line:
                    try:
                        gateway = line.split()[1]
                        wifi_info["router_ip"] = gateway
                    except:
                        pass
        
        return wifi_info
    
    def get_connected_devices(self) -> List[Dict]:
        """Get list of devices connected to the network"""
        devices = []
        
        # Get ARP table to see connected devices
        success, output = self.run_command(["arp", "-a"])
        if success:
            for line in output.split('\n'):
                if 'en0' in line and 'incomplete' not in line:
                    try:
                        parts = line.split()
                        if len(parts) >= 2:
                            ip = parts[1].strip('()')
                            mac = parts[3] if len(parts) > 3 else "Unknown"
                            devices.append({
                                "ip": ip,
                                "mac": mac,
                                "interface": "en0"
                            })
                    except:
                        continue
        
        return devices
    
    def ping_test(self, host: str = "8.8.8.8", count: int = 3) -> Dict:
        """Perform ping test to check connectivity"""
        ping_result = {
            "host": host,
            "success": False,
            "packets_sent": 0,
            "packets_received": 0,
            "packet_loss": 100.0,
            "avg_rtt": None,
            "min_rtt": None,
            "max_rtt": None
        }
        
        success, output = self.run_command(["ping", "-c", str(count), host])
        if success:
            ping_result["success"] = True
            
            # Parse ping output
            lines = output.split('\n')
            for line in lines:
                if 'packets transmitted' in line:
                    try:
                        parts = line.split(',')
                        ping_result["packets_sent"] = int(parts[0].split()[0])
                        ping_result["packets_received"] = int(parts[1].split()[0])
                        loss_str = parts[2].split()[0]
                        ping_result["packet_loss"] = float(loss_str.replace('%', ''))
                    except:
                        pass
                elif 'round-trip min/avg/max' in line:
                    try:
                        rtt_part = line.split('=')[1].strip()
                        rtt_values = rtt_part.split('/')
                        ping_result["min_rtt"] = float(rtt_values[0])
                        ping_result["avg_rtt"] = float(rtt_values[1])
                        ping_result["max_rtt"] = float(rtt_values[2])
                    except:
                        pass
        
        return ping_result
    
    def check_dns_resolution(self) -> Dict:
        """Check DNS resolution"""
        dns_result = {
            "success": False,
            "resolved_ips": [],
            "response_time": None
        }
        
        start_time = time.time()
        success, output = self.run_command(["nslookup", "google.com"])
        end_time = time.time()
        
        if success:
            dns_result["success"] = True
            dns_result["response_time"] = end_time - start_time
            
            # Extract IP addresses
            for line in output.split('\n'):
                if 'Address:' in line and not '127.0.0.1' in line:
                    try:
                        ip = line.split('Address:')[1].strip()
                        dns_result["resolved_ips"].append(ip)
                    except:
                        pass
        
        return dns_result
    
    def check_system_resources(self) -> Dict:
        """Check system resources that might affect network performance"""
        resources = {
            "cpu_usage": None,
            "memory_usage": None,
            "disk_usage": None,
            "network_interfaces": []
        }
        
        # Get CPU usage
        success, output = self.run_command(["top", "-l", "1", "-n", "0"])
        if success:
            for line in output.split('\n'):
                if 'CPU usage:' in line:
                    try:
                        cpu_part = line.split('CPU usage:')[1].split('%')[0]
                        resources["cpu_usage"] = float(cpu_part.strip())
                    except:
                        pass
        
        # Get memory usage
        success, output = self.run_command(["vm_stat"])
        if success:
            # Parse vm_stat output (simplified)
            total_memory = 0
            free_memory = 0
            for line in output.split('\n'):
                if 'Pages free:' in line:
                    try:
                        free_memory = int(line.split(':')[1].strip()) * 4096  # 4KB pages
                    except:
                        pass
                elif 'Pages active:' in line:
                    try:
                        active_memory = int(line.split(':')[1].strip()) * 4096
                        total_memory += active_memory
                    except:
                        pass
            
            if total_memory > 0:
                resources["memory_usage"] = ((total_memory - free_memory) / total_memory) * 100
        
        # Get disk usage
        success, output = self.run_command(["df", "/"])
        if success:
            lines = output.split('\n')
            if len(lines) > 1:
                try:
                    parts = lines[1].split()
                    if len(parts) >= 5:
                        usage_percent = parts[4].replace('%', '')
                        resources["disk_usage"] = float(usage_percent)
                except:
                    pass
        
        return resources
    
    def detect_disconnection(self, wifi_info: Dict, ping_result: Dict) -> bool:
        """Detect if there's a disconnection issue"""
        # Check if we have an IP address (most important)
        if not wifi_info.get("ip_address"):
            return True
        
        # Check ping results
        if not ping_result.get("success") or ping_result.get("packet_loss", 100) > 50:
            return True
        
        # Check signal strength (RSSI < -70 is poor)
        rssi = wifi_info.get("signal_strength")
        if rssi and rssi < -70:
            return True
        
        # Check if WiFi is connected (less critical if we have IP)
        if not wifi_info.get("ssid"):
            # Only flag as disconnection if we also have ping issues
            if not ping_result.get("success") or ping_result.get("packet_loss", 100) > 20:
                return True
        
        return False
    
    def log_network_status(self, status_data: Dict):
        """Log network status to file"""
        timestamp = datetime.datetime.now().isoformat()
        status_data["timestamp"] = timestamp
        
        # Save to JSON file for analysis
        date_str = datetime.datetime.now().strftime("%Y-%m-%d")
        json_file = self.today_json_dir / f"network_status_{date_str}.json"
        
        # Load existing data or create new
        if json_file.exists():
            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)
            except:
                data = []
        else:
            data = []
        
        data.append(status_data)
        
        # Keep only last 1000 entries to prevent file from growing too large
        if len(data) > 1000:
            data = data[-1000:]
        
        with open(json_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def run_monitoring_cycle(self):
        """Run one complete monitoring cycle"""
        self.technical_logger.info("=== STARTING NETWORK MONITORING CYCLE ===")
        self.technical_logger.info("Collecting WiFi information...")
        
        # Collect all network data
        wifi_info = self.get_wifi_info()
        self.technical_logger.info(f"WiFi Info: {json.dumps(wifi_info, indent=2)}")
        
        self.technical_logger.info("Collecting connected devices...")
        connected_devices = self.get_connected_devices()
        self.technical_logger.info(f"Connected Devices: {json.dumps(connected_devices, indent=2)}")
        
        self.technical_logger.info("Performing ping test...")
        ping_result = self.ping_test()
        self.technical_logger.info(f"Ping Test: {json.dumps(ping_result, indent=2)}")
        
        self.technical_logger.info("Checking DNS resolution...")
        dns_result = self.check_dns_resolution()
        self.technical_logger.info(f"DNS Test: {json.dumps(dns_result, indent=2)}")
        
        self.technical_logger.info("Checking system resources...")
        system_resources = self.check_system_resources()
        self.technical_logger.info(f"System Resources: {json.dumps(system_resources, indent=2)}")
        
        # Compile status data
        status_data = {
            "wifi_info": wifi_info,
            "connected_devices": connected_devices,
            "ping_test": ping_result,
            "dns_test": dns_result,
            "system_resources": system_resources
        }
        
        # Detect disconnection
        is_disconnected = self.detect_disconnection(wifi_info, ping_result)
        status_data["disconnection_detected"] = is_disconnected
        
        self.technical_logger.info(f"Disconnection Detected: {is_disconnected}")
        
        # Log the status
        self.log_network_status(status_data)
        
        # Log summary (high-level)
        if is_disconnected:
            summary_msg = f"⚠️ DISCONNECTION - SSID: {wifi_info.get('ssid', 'Unknown')} | IP: {wifi_info.get('ip_address', 'None')} | Signal: {wifi_info.get('signal_strength', 'Unknown')} dBm | Ping Loss: {ping_result.get('packet_loss', 100)}%"
            self.summary_logger.warning(summary_msg)
            self.console_logger.warning("⚠️  NETWORK DISCONNECTION DETECTED!")
            self.console_logger.warning(f"SSID: {wifi_info.get('ssid', 'Unknown')}")
            self.console_logger.warning(f"IP: {wifi_info.get('ip_address', 'None')}")
            self.console_logger.warning(f"Signal: {wifi_info.get('signal_strength', 'Unknown')} dBm")
            self.console_logger.warning(f"Ping: {ping_result.get('packet_loss', 100)}% packet loss")
        else:
            summary_msg = f"✅ STABLE - SSID: {wifi_info.get('ssid', 'Unknown')} | Signal: {wifi_info.get('signal_strength', 'Unknown')} dBm | Devices: {len(connected_devices)} | Ping: {ping_result.get('avg_rtt', 'Unknown')}ms"
            self.summary_logger.info(summary_msg)
            self.console_logger.info("✅ Network connection stable")
            self.console_logger.info(f"SSID: {wifi_info.get('ssid', 'Unknown')}")
            self.console_logger.info(f"Signal: {wifi_info.get('signal_strength', 'Unknown')} dBm")
            self.console_logger.info(f"Connected devices: {len(connected_devices)}")
        
        self.technical_logger.info("=== MONITORING CYCLE COMPLETE ===")
        return status_data
    
    def start_monitoring(self):
        """Start continuous monitoring"""
        self.console_logger.info(f"Starting network monitor (checking every {self.check_interval} seconds)")
        self.console_logger.info(f"Log directory: {self.log_base_dir}")
        self.console_logger.info("Press Ctrl+C to stop monitoring")
        
        # Log startup information
        self.technical_logger.info("=== NETWORK MONITOR STARTED ===")
        self.technical_logger.info(f"Check interval: {self.check_interval} seconds")
        self.technical_logger.info(f"Technical logs: {self.today_technical_dir}")
        self.technical_logger.info(f"Summary logs: {self.today_summary_dir}")
        self.technical_logger.info(f"JSON data: {self.today_json_dir}")
        
        self.summary_logger.info("=== NETWORK MONITOR STARTED ===")
        
        cycle_count = 0
        
        while self.running:
            try:
                cycle_count += 1
                self.technical_logger.info(f"=== Monitoring Cycle #{cycle_count} ===")
                self.console_logger.info(f"=== Monitoring Cycle #{cycle_count} ===")
                
                status = self.run_monitoring_cycle()
                
                if not self.running:
                    break
                
                time.sleep(self.check_interval)
                
            except KeyboardInterrupt:
                self.console_logger.info("Monitoring stopped by user")
                self.technical_logger.info("Monitoring stopped by user")
                break
            except Exception as e:
                error_msg = f"Error in monitoring cycle: {e}"
                self.console_logger.error(error_msg)
                self.technical_logger.error(error_msg)
                time.sleep(5)  # Wait a bit before retrying
        
        self.console_logger.info("Network monitoring stopped")
        self.technical_logger.info("=== NETWORK MONITOR STOPPED ===")
        self.summary_logger.info("=== NETWORK MONITOR STOPPED ===")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Network Monitor for WiFi Troubleshooting")
    parser.add_argument("--interval", "-i", type=int, default=30, 
                       help="Check interval in seconds (default: 30)")
    parser.add_argument("--log-file", "-l", default="network_monitor.log",
                       help="Log file path (default: network_monitor.log)")
    
    args = parser.parse_args()
    
    monitor = NetworkMonitor(
        log_file=args.log_file,
        check_interval=args.interval
    )
    
    monitor.start_monitoring()

if __name__ == "__main__":
    main() 