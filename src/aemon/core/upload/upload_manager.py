"""
Upload management for AEMON.
"""

from typing import Dict, Any
import sys
import os
from pathlib import Path

# Add the src directory to the path for absolute imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))

from aemon.utilities.main_utilities.aemon_logger import AemonLogger


class UploadManager:
    """
    Manages video uploads to YouTube.
    """
    
    def __init__(self, config: Dict[str, Any], account_id: str = None):
        """
        Initialize the Upload Manager.
        
        Args:
            config: Configuration dictionary
            account_id: Account identifier for account-specific credentials
        """
        self.account_id = account_id
        self.logger = AemonLogger(account_id=account_id)
        self.config = config
        
        # Set up account-specific credential paths
        if account_id:
            from aemon.core.account_manager import AccountManager
            account_manager = AccountManager()
            account_paths = account_manager.get_account_paths(account_id)
            self.client_secrets_path = account_paths['client_secrets']
            self.token_path = account_paths['token_file']
        else:
            # Legacy mode - use default paths
            self.client_secrets_path = Path("config/client_secrets.json")
            self.token_path = Path("config/token.json")
    
    def upload(self, video_path: str, content: Dict[str, Any]) -> bool:
        """
        Upload video to YouTube.
        
        Args:
            video_path: Path to the video file
            content: Video content (title, description, etc.)
            
        Returns:
            True if upload successful
        """
        try:
            self.logger.logger.info("🚀 Uploading video to YouTube")
            
            from aemon.core.upload.upload_video import upload_video
            from aemon.utilities.video_data import video_data
            
            # Create video data object
            video_info = video_data(
                content.get("end_frame", 240),
                content.get("desired_duration", 60),
                video_path,
                content["title"],
                content["description"],
                content["keywords"]
            )
            
            # Upload the video
            upload_video(video_info)
            
            self.logger.logger.info("✅ Video uploaded successfully")
            return True
            
        except Exception as e:
            self.logger.logger.error(f"Failed to upload video: {e}", exc_info=True)
            return False

