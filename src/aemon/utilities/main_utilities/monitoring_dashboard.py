#!/usr/bin/env python3
"""
AEMON Monitoring Dashboard

Provides a simple dashboard for monitoring AEMON system health and performance.
Can be run as a standalone script or imported as a module.
"""

import os
import sys
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

# Add the src path for imports
src_path = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(src_path))

from aemon.utilities.main_utilities.aemon_monitor import AemonMonitor
from aemon.utilities.main_utilities.aemon_orchestrator import AemonOrchestrator


class MonitoringDashboard:
    """Simple monitoring dashboard for AEMON"""
    
    def __init__(self, account_id: str = "aemon"):
        """
        Initialize the monitoring dashboard
        
        Args:
            account_id: Account to monitor
        """
        self.account_id = account_id
        self.monitor = AemonMonitor(account_id=account_id)
        self.monitor.start_monitoring(interval_seconds=10)
        
        print(f"🔍 AEMON Monitoring Dashboard initialized for account: {account_id}")
    
    def display_system_health(self):
        """Display current system health"""
        print("\n" + "="*60)
        print("🏥 AEMON SYSTEM HEALTH")
        print("="*60)
        
        health = self.monitor.get_system_health()
        
        # Overall status
        status_emoji = {
            "healthy": "✅",
            "warning": "⚠️",
            "critical": "❌",
            "no_data": "❓"
        }
        
        overall_status = health.get('overall_status', 'unknown')
        print(f"Overall Status: {status_emoji.get(overall_status, '❓')} {overall_status.upper()}")
        print(f"Timestamp: {health.get('timestamp', 'unknown')}")
        
        # System metrics
        if 'system_metrics' in health:
            metrics = health['system_metrics']
            print(f"\n💻 System Metrics:")
            print(f"  Memory Usage: {metrics['memory_percent']:.1f}% ({metrics['available_memory_mb']:.0f}MB available)")
            print(f"  CPU Usage: {metrics['cpu_percent']:.1f}%")
            print(f"  Disk Usage: {metrics['disk_usage_percent']:.1f}%")
            print(f"  Active Processes: {metrics['active_processes']}")
        
        # Issues
        if health.get('issues'):
            print(f"\n⚠️ Issues Detected:")
            for issue in health['issues']:
                print(f"  • {issue}")
        
        # Recommendations
        if health.get('recommendations'):
            print(f"\n💡 Recommendations:")
            for rec in health['recommendations']:
                print(f"  • {rec}")
        
        # Pipeline health
        if health.get('pipeline_health'):
            pipeline = health['pipeline_health']
            print(f"\n🎬 Pipeline Health:")
            print(f"  Status: {pipeline['status']}")
            print(f"  Success Rate (24h): {pipeline['success_rate_24h']:.1%}")
            print(f"  Error Count (24h): {pipeline['error_count_24h']}")
            print(f"  Avg Render Time: {pipeline['average_render_time']:.1f}s")
            
            if pipeline.get('issues'):
                print(f"  Issues: {', '.join(pipeline['issues'])}")
    
    def display_performance_summary(self, hours: int = 24):
        """Display performance summary"""
        print("\n" + "="*60)
        print(f"📊 PERFORMANCE SUMMARY (Last {hours} hours)")
        print("="*60)
        
        summary = self.monitor.get_performance_summary(hours)
        
        if 'message' in summary:
            print(f"ℹ️ {summary['message']}")
            return
        
        print(f"Total Operations: {summary['total_operations']}")
        print(f"Success Rate: {summary['success_rate']:.1%}")
        print(f"Average Duration: {summary['average_duration_seconds']:.1f}s")
        print(f"Max Duration: {summary['max_duration_seconds']:.1f}s")
        print(f"Min Duration: {summary['min_duration_seconds']:.1f}s")
        print(f"Average Memory: {summary['average_memory_mb']:.1f}MB")
        print(f"Max Memory: {summary['max_memory_mb']:.1f}MB")
        
        # Operation breakdown
        if summary.get('operation_breakdown'):
            print(f"\n🔧 Operation Breakdown:")
            for op, count in summary['operation_breakdown'].items():
                print(f"  {op}: {count}")
        
        # Error summary
        if summary.get('error_summary'):
            print(f"\n❌ Error Summary:")
            for op, count in summary['error_summary'].items():
                print(f"  {op}: {count} errors")
    
    def export_report(self, file_path: str = None):
        """Export monitoring report to JSON"""
        if file_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = f"aemon_monitoring_report_{self.account_id}_{timestamp}.json"
        
        # Get all monitoring data
        health = self.monitor.get_system_health()
        performance = self.monitor.get_performance_summary(24)
        
        report = {
            "account_id": self.account_id,
            "generated_at": datetime.now().isoformat(),
            "system_health": health,
            "performance_summary": performance,
            "monitoring_data": self.monitor.export_metrics()
        }
        
        with open(file_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"📊 Monitoring report exported to: {file_path}")
        return file_path
    
    def run_continuous_monitoring(self, interval_seconds: int = 30, duration_minutes: int = 10):
        """Run continuous monitoring for specified duration"""
        print(f"\n🔄 Starting continuous monitoring for {duration_minutes} minutes...")
        print(f"Update interval: {interval_seconds} seconds")
        print("Press Ctrl+C to stop early")
        
        start_time = datetime.now()
        end_time = start_time + timedelta(minutes=duration_minutes)
        
        try:
            while datetime.now() < end_time:
                # Clear screen (works on most terminals)
                os.system('clear' if os.name == 'posix' else 'cls')
                
                print(f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"⏱️  Monitoring for {duration_minutes} minutes (started at {start_time.strftime('%H:%M:%S')})")
                
                self.display_system_health()
                self.display_performance_summary(1)  # Last hour
                
                print(f"\n⏳ Next update in {interval_seconds} seconds...")
                time.sleep(interval_seconds)
                
        except KeyboardInterrupt:
            print("\n\n⏹️ Monitoring stopped by user")
        
        print(f"\n✅ Continuous monitoring completed")
    
    def cleanup(self):
        """Cleanup monitoring resources"""
        self.monitor.stop_monitoring()
        print("🧹 Monitoring dashboard cleaned up")


def main():
    """Main function for standalone dashboard"""
    import argparse
    
    parser = argparse.ArgumentParser(description="AEMON Monitoring Dashboard")
    parser.add_argument("--account", default="aemon", help="Account to monitor")
    parser.add_argument("--continuous", action="store_true", help="Run continuous monitoring")
    parser.add_argument("--duration", type=int, default=10, help="Duration in minutes for continuous monitoring")
    parser.add_argument("--interval", type=int, default=30, help="Update interval in seconds")
    parser.add_argument("--export", help="Export report to specified file")
    
    args = parser.parse_args()
    
    # Create dashboard
    dashboard = MonitoringDashboard(account_id=args.account)
    
    try:
        if args.continuous:
            dashboard.run_continuous_monitoring(
                interval_seconds=args.interval,
                duration_minutes=args.duration
            )
        else:
            # Single report
            dashboard.display_system_health()
            dashboard.display_performance_summary()
            
            if args.export:
                dashboard.export_report(args.export)
    
    finally:
        dashboard.cleanup()


if __name__ == "__main__":
    main()
