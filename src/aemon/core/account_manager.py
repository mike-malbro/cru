"""
Account Management System for Multi-Account AEMON Architecture

Handles loading, validation, and path resolution for multiple YouTube accounts.
Supports backward compatibility with existing single-account setup.
"""

import os
import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

from ..utils.logging import setup_logger


class AccountManager:
    """
    Manages multiple AEMON accounts with isolated configurations.
    
    Each account has its own:
    - Video queue database
    - YouTube credentials (client_secrets.json, token files)
    - Output directory
    - Log directory
    """
    
    def __init__(self, accounts_file: str = "accounts.json"):
        """
        Initialize the Account Manager.
        
        Args:
            accounts_file: Path to accounts configuration file
        """
        self.logger = setup_logger(__name__)
        self.accounts_file = Path(accounts_file)
        self.accounts = self._load_accounts()
        self.project_root = Path.cwd()
        
        self.logger.info(f"AccountManager initialized with {len(self.accounts)} accounts")
    
    def _load_accounts(self) -> Dict[str, Dict[str, Any]]:
        """
        Load account configurations from accounts.json.
        
        Returns:
            Dictionary of account configurations
        """
        if not self.accounts_file.exists():
            self.logger.warning(f"Accounts file not found: {self.accounts_file}")
            return self._create_default_accounts()
        
        try:
            with open(self.accounts_file, 'r') as f:
                data = json.load(f)
                accounts = data.get('accounts', {})
                self.logger.info(f"Loaded {len(accounts)} accounts from {self.accounts_file}")
                return accounts
        except Exception as e:
            self.logger.error(f"Failed to load accounts: {e}")
            return self._create_default_accounts()
    
    def _create_default_accounts(self) -> Dict[str, Dict[str, Any]]:
        """
        Create default account configuration if accounts.json doesn't exist.
        
        Returns:
            Default account configuration with aemon as primary
        """
        default_accounts = {
            "aemon": {
                "name": "AEMON Main",
                "display_name": "aemon",
                "google_project": "aemon-main-project",
                "output_dir": "outputs/aemon",
                "log_dir": "logs/aemon",
                "config_dir": "config/accounts/aemon",
                "video_queue_db": "config/accounts/aemon/video_queue.db",
                "enabled": True,
                "is_primary": True
            }
        }
        
        # Create accounts.json with default configuration
        accounts_data = {"accounts": default_accounts}
        try:
            with open(self.accounts_file, 'w') as f:
                json.dump(accounts_data, f, indent=2)
            self.logger.info(f"Created default accounts.json with aemon account")
        except Exception as e:
            self.logger.error(f"Failed to create default accounts.json: {e}")
        
        return default_accounts
    
    def get_account(self, account_id: str) -> Optional[Dict[str, Any]]:
        """
        Get account configuration by ID.
        
        Args:
            account_id: Account identifier (e.g., 'aemon', 'cru')
            
        Returns:
            Account configuration dictionary or None if not found
        """
        account = self.accounts.get(account_id)
        if account and account.get('enabled', True):
            return account
        return None
    
    def list_accounts(self) -> List[str]:
        """
        List all enabled account IDs.
        
        Returns:
            List of enabled account IDs
        """
        return [
            account_id for account_id, config in self.accounts.items()
            if config.get('enabled', True)
        ]
    
    def get_primary_account(self) -> Optional[str]:
        """
        Get the primary account ID (aemon).
        
        Returns:
            Primary account ID or None
        """
        for account_id, config in self.accounts.items():
            if config.get('is_primary', False):
                return account_id
        return "aemon"  # Fallback to aemon
    
    def validate_account(self, account_id: str) -> bool:
        """
        Validate that an account is properly configured.
        
        Args:
            account_id: Account identifier to validate
            
        Returns:
            True if account is valid and properly configured
        """
        account = self.get_account(account_id)
        if not account:
            self.logger.error(f"Account not found or disabled: {account_id}")
            return False
        
        # Check required directories exist
        required_dirs = ['output_dir', 'log_dir', 'config_dir']
        for dir_key in required_dirs:
            dir_path = self.project_root / account[dir_key]
            if not dir_path.exists():
                self.logger.warning(f"Account {account_id} missing directory: {dir_path}")
                try:
                    dir_path.mkdir(parents=True, exist_ok=True)
                    self.logger.info(f"Created directory: {dir_path}")
                except Exception as e:
                    self.logger.error(f"Failed to create directory {dir_path}: {e}")
                    return False
        
        # Check video queue database
        db_path = self.project_root / account['video_queue_db']
        if not db_path.exists():
            self.logger.warning(f"Account {account_id} missing video queue database: {db_path}")
            try:
                self._create_video_queue_db(db_path)
                self.logger.info(f"Created video queue database: {db_path}")
            except Exception as e:
                self.logger.error(f"Failed to create video queue database {db_path}: {e}")
                return False
        
        self.logger.info(f"Account {account_id} validation successful")
        return True
    
    def _create_video_queue_db(self, db_path: Path) -> None:
        """
        Create a new video queue database for an account.
        
        Args:
            db_path: Path to the database file
        """
        # Ensure parent directory exists
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create database with standard schema
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Create video queue table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS video_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT UNIQUE NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                config_data TEXT,
                output_path TEXT,
                error_message TEXT
            )
        ''')
        
        # Create index for faster queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_video_queue_status 
            ON video_queue(status)
        ''')
        
        conn.commit()
        conn.close()
    
    def get_account_paths(self, account_id: str) -> Dict[str, Path]:
        """
        Get all account-specific paths.
        
        Args:
            account_id: Account identifier
            
        Returns:
            Dictionary of path types to Path objects
        """
        account = self.get_account(account_id)
        if not account:
            raise ValueError(f"Account not found: {account_id}")
        
        return {
            'output_dir': self.project_root / account['output_dir'],
            'log_dir': self.project_root / account['log_dir'],
            'config_dir': self.project_root / account['config_dir'],
            'video_queue_db': self.project_root / account['video_queue_db'],
            'client_secrets': self.project_root / account['config_dir'] / 'client_secrets.json',
            'token_file': self.project_root / account['config_dir'] / 'token.json',
            'model_inputs': self.project_root / account['config_dir'] / 'model_inputs.json'
        }
    
    def get_legacy_paths(self) -> Dict[str, Path]:
        """
        Get legacy paths for backward compatibility.
        
        Returns:
            Dictionary of legacy paths
        """
        return {
            'output_dir': self.project_root / 'outputs',
            'log_dir': self.project_root / 'logs',
            'config_dir': self.project_root / 'config',
            'video_queue_db': self.project_root / 'config' / 'video_queue.db',
            'client_secrets': self.project_root / 'config' / 'client_secrets.json',
            'token_file': self.project_root / 'config' / 'token.json',
            'model_inputs': self.project_root / 'model_inputs.json'
        }
    
    def migrate_legacy_data(self, account_id: str = "aemon") -> bool:
        """
        Migrate legacy data to account-specific structure.
        
        Args:
            account_id: Target account for migration
            
        Returns:
            True if migration successful
        """
        try:
            account_paths = self.get_account_paths(account_id)
            legacy_paths = self.get_legacy_paths()
            
            # Migrate video queue database
            if legacy_paths['video_queue_db'].exists() and not account_paths['video_queue_db'].exists():
                self.logger.info(f"Migrating video queue database to {account_paths['video_queue_db']}")
                import shutil
                shutil.copy2(legacy_paths['video_queue_db'], account_paths['video_queue_db'])
            
            # Migrate credentials
            for cred_file in ['client_secrets', 'token_file']:
                legacy_file = legacy_paths[cred_file]
                account_file = account_paths[cred_file]
                
                if legacy_file.exists() and not account_file.exists():
                    self.logger.info(f"Migrating {cred_file} to {account_file}")
                    shutil.copy2(legacy_file, account_file)
            
            self.logger.info(f"Successfully migrated legacy data to account {account_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to migrate legacy data: {e}")
            return False
    
    def create_account(self, account_id: str, config: Dict[str, Any]) -> bool:
        """
        Create a new account with the given configuration.
        
        Args:
            account_id: New account identifier
            config: Account configuration
            
        Returns:
            True if account created successfully
        """
        try:
            # Add to accounts dictionary
            self.accounts[account_id] = config
            
            # Save to accounts.json
            accounts_data = {"accounts": self.accounts}
            with open(self.accounts_file, 'w') as f:
                json.dump(accounts_data, f, indent=2)
            
            # Create account directories and database
            self.validate_account(account_id)
            
            self.logger.info(f"Successfully created account: {account_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to create account {account_id}: {e}")
            return False





