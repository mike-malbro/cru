"""
Google Sheets integration for AEMON.
"""

import os
from typing import Dict, List, Optional, Any
from datetime import datetime

from ..utils.logging import setup_logger


class SheetsManager:
    """
    Manages Google Sheets integration for AEMON.
    
    Handles authentication, data fetching, and status updates.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the Sheets Manager.
        
        Args:
            config: Configuration dictionary
        """
        self.logger = setup_logger(__name__)
        self.config = config
        self.sheets_url = config.get("sheets_url")
        self.worksheet_name = config.get("worksheet_name")
        
        # Import Google Sheets dependencies
        try:
            from .sheets.inputs_multi import fetch_all_rows_from_sheet
            from .sheets.google_sheet_updater import get_credentials, create_new_folder, update_status
            
            self._fetch_all_rows = fetch_all_rows_from_sheet
            self._get_credentials = get_credentials
            self._create_new_folder = create_new_folder
            self._update_status = update_status
            
        except ImportError as e:
            self.logger.error(f"Failed to import Google Sheets dependencies: {e}")
            raise
    
    def get_pending_inputs(self) -> List[Dict[str, Any]]:
        """
        Fetch pending inputs from Google Sheets.
        
        Returns:
            List of pending input dictionaries
        """
        try:
            self.logger.info(f"Fetching inputs from worksheet: {self.worksheet_name}")
            
            # Fetch all inputs
            all_inputs = self._fetch_all_rows(self.sheets_url, self.worksheet_name)
            
            if not all_inputs:
                self.logger.warning("No inputs found in Google Sheet")
                return []
            
            # Filter for pending inputs
            pending_inputs = [
                input_row for input_row in all_inputs 
                if input_row.get("Status") != "Completed"
            ]
            
            self.logger.info(f"Found {len(pending_inputs)} pending inputs")
            return pending_inputs
            
        except Exception as e:
            self.logger.error(f"Failed to fetch inputs: {e}", exc_info=True)
            return []
    
    def create_run_folder(self) -> Optional[str]:
        """
        Create a new folder for this run.
        
        Returns:
            Folder ID if successful, None otherwise
        """
        try:
            credentials = self._get_credentials()
            run_folder_name = f"aemon_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            folder_id = self._create_new_folder(credentials, None, run_folder_name)
            
            self.logger.info(f"Created run folder: {run_folder_name}")
            return folder_id
            
        except Exception as e:
            self.logger.error(f"Failed to create run folder: {e}", exc_info=True)
            return None
    
    def create_input_folder(self, parent_folder_id: str) -> Optional[str]:
        """
        Create a folder for a specific input.
        
        Args:
            parent_folder_id: Parent folder ID
            
        Returns:
            Folder ID if successful, None otherwise
        """
        try:
            credentials = self._get_credentials()
            input_folder_name = f"input_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            folder_id = self._create_new_folder(credentials, parent_folder_id, input_folder_name)
            
            self.logger.info(f"Created input folder: {input_folder_name}")
            return folder_id
            
        except Exception as e:
            self.logger.error(f"Failed to create input folder: {e}", exc_info=True)
            return None
    
    def update_status(self, video_id: str, status: str, error_message: Optional[str] = None) -> bool:
        """
        Update the status of a video in Google Sheets.
        
        Args:
            video_id: Video identifier
            status: New status (Completed, Error, Processing)
            error_message: Optional error message
            
        Returns:
            True if update successful
        """
        try:
            self._update_status(
                self.sheets_url, 
                self.worksheet_name, 
                video_id, 
                status=status
            )
            
            self.logger.info(f"Updated status for {video_id} to {status}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update status for {video_id}: {e}", exc_info=True)
            return False
