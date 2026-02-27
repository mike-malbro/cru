#!/usr/bin/env python3
"""
AEMON MONITOR - Advanced Monitoring System

Provides comprehensive monitoring for the AEMON pipeline including:
- Performance metrics (render times, memory usage, frame rates)
- Error tracking and categorization
- Account-specific metrics
- Pipeline health monitoring
- Resource usage tracking
"""

import os
import sys
import time
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
import threading
import queue

# Try to import psutil, handle gracefully if not available
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    print("⚠️ psutil not available - monitoring will be limited")

# Add the src path for imports
src_path = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(src_path))

from aemon.utilities.main_utilities.aemon_logger import AemonLogger


@dataclass
class PerformanceMetrics:
    """Performance metrics for a single operation"""
    operation_name: str
    start_time: datetime
    end_time: datetime
    duration_seconds: float
    memory_usage_mb: float
    cpu_percent: float
    frame_count: int = 0
    render_time_seconds: float = 0.0
    success: bool = True
    error_message: str = ""


@dataclass
class SystemMetrics:
    """System-wide metrics"""
    timestamp: datetime
    total_memory_mb: float
    available_memory_mb: float
    memory_percent: float
    cpu_percent: float
    disk_usage_percent: float
    active_processes: int
    account_id: str


@dataclass
class PipelineHealth:
    """Pipeline health status"""
    account_id: str
    timestamp: datetime
    status: str  # healthy, warning, critical
    active_modules: List[str]
    last_successful_run: Optional[datetime]
    error_count_24h: int
    success_rate_24h: float
    average_render_time: float
    issues: List[str]


class AemonMonitor:
    """Advanced monitoring system for AEMON"""
    
    def __init__(self, account_id: str = None, log_dir: str = None):
        """
        Initialize the monitoring system
        
        Args:
            account_id: Account identifier for monitoring context
            log_dir: Directory for monitoring logs
        """
        self.account_id = account_id or "default"
        self.logger = AemonLogger(log_dir=log_dir, account_id=account_id).get_logger()
        
        # Metrics storage
        self.performance_metrics: deque = deque(maxlen=1000)  # Keep last 1000 operations
        self.system_metrics: deque = deque(maxlen=1000)
        self.pipeline_health: Dict[str, PipelineHealth] = {}
        
        # Real-time monitoring
        self.monitoring_active = False
        self.monitor_thread = None
        self.metrics_queue = queue.Queue()
        
        # Error tracking
        self.error_counts = defaultdict(int)
        self.error_categories = defaultdict(list)
        
        # Performance tracking
        self.operation_times = defaultdict(list)
        self.render_times = []
        
        self.logger.info(f"🔍 AEMON Monitor initialized for account: {self.account_id}")
    
    def start_monitoring(self, interval_seconds: int = 30):
        """Start real-time system monitoring"""
        if self.monitoring_active:
            self.logger.warning("Monitoring already active")
            return
        
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(
            target=self._monitor_loop,
            args=(interval_seconds,),
            daemon=True
        )
        self.monitor_thread.start()
        self.logger.info(f"🔍 Started real-time monitoring (interval: {interval_seconds}s)")
    
    def stop_monitoring(self):
        """Stop real-time monitoring"""
        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        self.logger.info("🔍 Stopped real-time monitoring")
    
    def _monitor_loop(self, interval_seconds: int):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                # Collect system metrics
                metrics = self._collect_system_metrics()
                self.system_metrics.append(metrics)
                
                # Update pipeline health
                self._update_pipeline_health()
                
                # Log metrics if significant changes
                self._log_significant_changes(metrics)
                
                time.sleep(interval_seconds)
                
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                time.sleep(interval_seconds)
    
    def _collect_system_metrics(self) -> SystemMetrics:
        """Collect current system metrics"""
        try:
            if not PSUTIL_AVAILABLE:
                return SystemMetrics(
                    timestamp=datetime.now(),
                    total_memory_mb=0,
                    available_memory_mb=0,
                    memory_percent=0,
                    cpu_percent=0,
                    disk_total_gb=0,
                    disk_free_gb=0,
                    disk_percent=0,
                    active_processes=0
                )
            
            # Memory metrics
            memory = psutil.virtual_memory()
            
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Disk usage
            disk_usage = psutil.disk_usage('/')
            
            # Process count
            active_processes = len(psutil.pids())
            
            return SystemMetrics(
                timestamp=datetime.now(),
                total_memory_mb=memory.total / (1024 * 1024),
                available_memory_mb=memory.available / (1024 * 1024),
                memory_percent=memory.percent,
                cpu_percent=cpu_percent,
                disk_usage_percent=disk_usage.percent,
                active_processes=active_processes,
                account_id=self.account_id
            )
            
        except Exception as e:
            self.logger.error(f"Error collecting system metrics: {e}")
            return SystemMetrics(
                timestamp=datetime.now(),
                total_memory_mb=0,
                available_memory_mb=0,
                memory_percent=0,
                cpu_percent=0,
                disk_usage_percent=0,
                active_processes=0,
                account_id=self.account_id
            )
    
    def _update_pipeline_health(self):
        """Update pipeline health status"""
        try:
            # Calculate success rate from recent metrics
            recent_metrics = [m for m in self.performance_metrics 
                           if m.start_time > datetime.now() - timedelta(hours=24)]
            
            if recent_metrics:
                success_count = sum(1 for m in recent_metrics if m.success)
                success_rate = success_count / len(recent_metrics)
                avg_render_time = sum(m.render_time_seconds for m in recent_metrics) / len(recent_metrics)
            else:
                success_rate = 1.0
                avg_render_time = 0.0
            
            # Determine health status
            if success_rate >= 0.95 and avg_render_time < 300:  # 5 minutes
                status = "healthy"
            elif success_rate >= 0.8:
                status = "warning"
            else:
                status = "critical"
            
            # Count recent errors
            error_count = sum(1 for m in recent_metrics if not m.success)
            
            # Find last successful run
            successful_runs = [m for m in recent_metrics if m.success]
            last_success = max(successful_runs, key=lambda x: x.end_time).end_time if successful_runs else None
            
            # Identify issues
            issues = []
            if success_rate < 0.95:
                issues.append(f"Low success rate: {success_rate:.1%}")
            if avg_render_time > 300:
                issues.append(f"Slow render times: {avg_render_time:.1f}s average")
            if error_count > 5:
                issues.append(f"High error count: {error_count} errors in 24h")
            
            self.pipeline_health[self.account_id] = PipelineHealth(
                account_id=self.account_id,
                timestamp=datetime.now(),
                status=status,
                active_modules=[],  # Will be populated by orchestrator
                last_successful_run=last_success,
                error_count_24h=error_count,
                success_rate_24h=success_rate,
                average_render_time=avg_render_time,
                issues=issues
            )
            
        except Exception as e:
            self.logger.error(f"Error updating pipeline health: {e}")
    
    def _log_significant_changes(self, metrics: SystemMetrics):
        """Log significant changes in system metrics"""
        if len(self.system_metrics) < 2:
            return
        
        prev_metrics = self.system_metrics[-2]
        
        # Check for significant memory changes
        memory_change = abs(metrics.memory_percent - prev_metrics.memory_percent)
        if memory_change > 10:  # 10% change
            self.logger.warning(f"Significant memory change: {prev_metrics.memory_percent:.1f}% -> {metrics.memory_percent:.1f}%")
        
        # Check for high CPU usage
        if metrics.cpu_percent > 80:
            self.logger.warning(f"High CPU usage: {metrics.cpu_percent:.1f}%")
        
        # Check for high memory usage
        if metrics.memory_percent > 90:
            self.logger.warning(f"High memory usage: {metrics.memory_percent:.1f}%")
    
    def track_operation(self, operation_name: str, start_time: datetime = None):
        """Start tracking an operation"""
        if start_time is None:
            start_time = datetime.now()
        
        return OperationTracker(self, operation_name, start_time)
    
    def record_operation(self, metrics: PerformanceMetrics):
        """Record completed operation metrics"""
        self.performance_metrics.append(metrics)
        
        # Update operation times
        self.operation_times[metrics.operation_name].append(metrics.duration_seconds)
        
        # Update render times if applicable
        if metrics.render_time_seconds > 0:
            self.render_times.append(metrics.render_time_seconds)
        
        # Track errors
        if not metrics.success:
            self.error_counts[metrics.operation_name] += 1
            self.error_categories[metrics.operation_name].append(metrics.error_message)
        
        # Log significant operations
        if metrics.duration_seconds > 60:  # Operations over 1 minute
            self.logger.info(f"Long operation: {metrics.operation_name} took {metrics.duration_seconds:.1f}s")
        
        if not metrics.success:
            self.logger.error(f"Operation failed: {metrics.operation_name} - {metrics.error_message}")
    
    def get_performance_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get performance summary for the last N hours"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_metrics = [m for m in self.performance_metrics if m.start_time > cutoff_time]
        
        if not recent_metrics:
            return {"message": "No recent metrics available"}
        
        # Calculate statistics
        total_operations = len(recent_metrics)
        successful_operations = sum(1 for m in recent_metrics if m.success)
        success_rate = successful_operations / total_operations
        
        avg_duration = sum(m.duration_seconds for m in recent_metrics) / total_operations
        max_duration = max(m.duration_seconds for m in recent_metrics)
        min_duration = min(m.duration_seconds for m in recent_metrics)
        
        avg_memory = sum(m.memory_usage_mb for m in recent_metrics) / total_operations
        max_memory = max(m.memory_usage_mb for m in recent_metrics)
        
        # Operation breakdown
        operation_counts = defaultdict(int)
        for m in recent_metrics:
            operation_counts[m.operation_name] += 1
        
        return {
            "time_period_hours": hours,
            "total_operations": total_operations,
            "success_rate": success_rate,
            "average_duration_seconds": avg_duration,
            "max_duration_seconds": max_duration,
            "min_duration_seconds": min_duration,
            "average_memory_mb": avg_memory,
            "max_memory_mb": max_memory,
            "operation_breakdown": dict(operation_counts),
            "error_summary": dict(self.error_counts),
            "pipeline_health": asdict(self.pipeline_health.get(self.account_id)) if self.account_id in self.pipeline_health else None
        }
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get current system health status"""
        if not self.system_metrics:
            return {"status": "no_data", "message": "No system metrics available"}
        
        latest_metrics = self.system_metrics[-1]
        health_status = self.pipeline_health.get(self.account_id)
        
        # Determine overall health
        health_issues = []
        if latest_metrics.memory_percent > 90:
            health_issues.append("High memory usage")
        if latest_metrics.cpu_percent > 80:
            health_issues.append("High CPU usage")
        if latest_metrics.disk_usage_percent > 90:
            health_issues.append("High disk usage")
        
        if health_status and health_status.status == "critical":
            health_issues.append("Pipeline critical issues")
        
        overall_status = "healthy" if not health_issues else "warning" if len(health_issues) < 3 else "critical"
        
        return {
            "overall_status": overall_status,
            "timestamp": latest_metrics.timestamp.isoformat(),
            "system_metrics": asdict(latest_metrics),
            "pipeline_health": asdict(health_status) if health_status else None,
            "issues": health_issues,
            "recommendations": self._get_health_recommendations(health_issues)
        }
    
    def _get_health_recommendations(self, issues: List[str]) -> List[str]:
        """Get health recommendations based on current issues"""
        recommendations = []
        
        for issue in issues:
            if "High memory usage" in issue:
                recommendations.append("Consider closing unnecessary applications or increasing available memory")
            elif "High CPU usage" in issue:
                recommendations.append("Check for CPU-intensive processes and consider reducing concurrent operations")
            elif "High disk usage" in issue:
                recommendations.append("Clean up temporary files and consider archiving old outputs")
            elif "Pipeline critical issues" in issue:
                recommendations.append("Review recent error logs and check pipeline configuration")
        
        return recommendations
    
    def export_metrics(self, file_path: str = None) -> str:
        """Export metrics to JSON file"""
        if file_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_path = f"aemon_metrics_{self.account_id}_{timestamp}.json"
        
        export_data = {
            "account_id": self.account_id,
            "export_timestamp": datetime.now().isoformat(),
            "performance_metrics": [asdict(m) for m in self.performance_metrics],
            "system_metrics": [asdict(m) for m in self.system_metrics],
            "pipeline_health": {k: asdict(v) for k, v in self.pipeline_health.items()},
            "error_counts": dict(self.error_counts),
            "operation_times": {k: v for k, v in self.operation_times.items()},
            "render_times": self.render_times
        }
        
        with open(file_path, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)
        
        self.logger.info(f"📊 Exported metrics to: {file_path}")
        return file_path


class OperationTracker:
    """Context manager for tracking individual operations"""
    
    def __init__(self, monitor: AemonMonitor, operation_name: str, start_time: datetime):
        self.monitor = monitor
        self.operation_name = operation_name
        self.start_time = start_time
        self.end_time = None
        self.success = True
        self.error_message = ""
        self.frame_count = 0
        self.render_time_seconds = 0.0
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = datetime.now()
        
        # Calculate metrics
        duration = (self.end_time - self.start_time).total_seconds()
        
        # Get current memory usage
        try:
            if PSUTIL_AVAILABLE:
                process = psutil.Process()
                memory_mb = process.memory_info().rss / (1024 * 1024)
                cpu_percent = process.cpu_percent()
            else:
                memory_mb = 0
                cpu_percent = 0
        except:
            memory_mb = 0
            cpu_percent = 0
        
        # Determine success
        if exc_type is not None:
            self.success = False
            self.error_message = str(exc_val)
        
        # Create metrics object
        metrics = PerformanceMetrics(
            operation_name=self.operation_name,
            start_time=self.start_time,
            end_time=self.end_time,
            duration_seconds=duration,
            memory_usage_mb=memory_mb,
            cpu_percent=cpu_percent,
            frame_count=self.frame_count,
            render_time_seconds=self.render_time_seconds,
            success=self.success,
            error_message=self.error_message
        )
        
        # Record metrics
        self.monitor.record_operation(metrics)
    
    def set_frame_count(self, count: int):
        """Set the number of frames processed"""
        self.frame_count = count
    
    def set_render_time(self, seconds: float):
        """Set the render time in seconds"""
        self.render_time_seconds = seconds
