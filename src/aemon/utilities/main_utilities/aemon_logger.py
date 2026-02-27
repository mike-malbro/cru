#!/usr/bin/env python3
"""
AEMON LOGGER - Centralized Logging System

Provides comprehensive logging functionality for the AEMON pipeline.
Handles file logging, console output, and Google Drive integration.
"""

import os
import logging
from datetime import datetime
from pathlib import Path

class AemonLogger:
    """Centralized logging system for AEMON"""
    
    def __init__(self, log_dir: str = None, account_id: str = None):
        """
        Initialize the logger with file and console handlers
        
        Args:
            log_dir: Account-specific log directory. If None, uses legacy 'logs' directory
            account_id: Account identifier for log naming and context
        """
        self.account_id = account_id
        self.logger = None
        self._setup_logger(log_dir)
    
    def _setup_logger(self, log_dir: str = None):
        """Setup the logger with file and console handlers"""
        # Create logs directory if it doesn't exist
        if log_dir:
            logs_dir = Path(log_dir)
        else:
            logs_dir = Path("logs")  # Legacy mode
        
        logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Create logger with account context
        logger_name = f"AEMON_ORCHESTRATOR_{self.account_id.upper()}" if self.account_id else "AEMON_ORCHESTRATOR"
        self.logger = logging.getLogger(logger_name)
        self.logger.setLevel(logging.INFO)
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Create formatter with account context
        account_prefix = f"[{self.account_id}] " if self.account_id else ""
        formatter = logging.Formatter(
            f'{account_prefix}%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # File handler with account-specific naming
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if self.account_id:
            log_file = logs_dir / f"aemon_{self.account_id}_{timestamp}.log"
        else:
            log_file = logs_dir / f"aemon_{timestamp}.log"
        
        file_handler = logging.FileHandler(log_file, mode='w')
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        
        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        # Log initialization
        account_context = f" (Account: {self.account_id})" if self.account_id else " (Legacy mode)"
        self.logger.info(f"🔧 AEMON Logger initialized{account_context}")
        self.logger.info(f"📁 Log file: {log_file}")
    
    def get_logger(self):
        """Get the configured logger"""
        return self.logger
    
    def log_module_start(self, module_id, module_name):
        """Log the start of a module"""
        self.logger.info(f"🚀 Starting module {module_id}: {module_name}")
    
    def log_module_complete(self, module_id, module_name):
        """Log the completion of a module"""
        self.logger.info(f"✅ Completed module {module_id}: {module_name}")
    
    def log_module_error(self, module_id, module_name, error):
        """Log an error in a module"""
        self.logger.error(f"❌ Error in module {module_id}: {module_name} - {error}")
    
    def log_pipeline_step(self, step_number, step_name, description=""):
        """Log a pipeline step"""
        self.logger.info(f"Step {step_number}: {step_name}")
        if description:
            self.logger.info(f"   {description}")
    
    def log_configuration(self, config_name, config_data):
        """Log configuration details"""
        self.logger.info(f"📋 Configuration: {config_name}")
        for key, value in config_data.items():
            if key != "name":  # Avoid logging the name twice
                self.logger.info(f"   {key}: {value}")
    
    def log_render_progress(self, frame, total_frames):
        """Log rendering progress"""
        progress = (frame / total_frames) * 100
        self.logger.info(f"🎬 Rendering: {frame}/{total_frames} ({progress:.1f}%)")
    
    def log_file_operation(self, operation, file_path, success=True):
        """Log file operations"""
        status = "✅" if success else "❌"
        self.logger.info(f"{status} {operation}: {file_path}")
    
    def log_google_drive_operation(self, operation, folder_name, success=True):
        """Log Google Drive operations"""
        status = "✅" if success else "❌"
        self.logger.info(f"{status} Google Drive {operation}: {folder_name}")
    
    def log_youtube_upload(self, video_title, success=True):
        """Log YouTube upload operations"""
        status = "✅" if success else "❌"
        self.logger.info(f"{status} YouTube upload: {video_title}")
    
    def log_error_with_traceback(self, error, context=""):
        """Log error with full traceback"""
        self.logger.error(f"❌ Error: {error}")
        if context:
            self.logger.error(f"   Context: {context}")
        import traceback
        self.logger.error(f"   Traceback: {traceback.format_exc()}")
    
    def log_success(self, message):
        """Log a success message"""
        self.logger.info(f"✅ {message}")
    
    def log_warning(self, message):
        """Log a warning message"""
        self.logger.warning(f"⚠️ {message}")
    
    def log_error(self, message):
        """Log an error message"""
        self.logger.error(f"❌ {message}")
    
    def log_info(self, message):
        """Log an info message"""
        self.logger.info(f"ℹ️ {message}")
    
    def log_debug(self, message):
        """Log a debug message"""
        self.logger.debug(f"🔍 {message}")

