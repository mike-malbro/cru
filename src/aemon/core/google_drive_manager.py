#!/usr/bin/env python3
"""
AEMON Google Drive Manager

Manages organized Google Drive storage for AEMON outputs.
Creates structured folders by account and date, uploads files with metadata.
"""

import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError


class GoogleDriveManager:
    """
    Manages organized Google Drive storage for AEMON outputs.
    
    Creates folder structure:
    AEMON_Outputs/
    ├── {account_id}/
    │   ├── {date}/
    │   │   ├── drafts/
    │   │   ├── final/
    │   │   ├── source_files/
    │   │   └── uploaded/
    """
    
    def __init__(self, account_id: str, credentials, root_folder_name: str = "AEMON_Outputs"):
        """
        Initialize Google Drive Manager.
        
        Args:
            account_id: Account identifier (e.g., 'aemon', 'cru')
            credentials: Google API credentials
            root_folder_name: Name of the root folder in Google Drive
        """
        self.account_id = account_id
        self.credentials = credentials
        self.root_folder_name = root_folder_name
        self.drive_service = build('drive', 'v3', credentials=credentials)
        
        # Folder IDs cache
        self.root_folder_id = None
        self.account_folder_id = None
        self.current_date_folder_id = None
        
        # Setup logger
        self.logger = logging.getLogger(f"AEMON_GDRIVE_{account_id.upper()}")
        self.logger.setLevel(logging.INFO)
        
        self.logger.info(f"🔗 Google Drive Manager initialized for account: {account_id}")
    
    def initialize_folder_structure(self) -> bool:
        """
        Create root and account folders if they don't exist.
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Create or find root folder
            self.root_folder_id = self._get_or_create_folder(
                name=self.root_folder_name,
                parent_id=None,
                description="AEMON Outputs - Main storage folder"
            )
            
            # Create or find account folder
            self.account_folder_id = self._get_or_create_folder(
                name=self.account_id,
                parent_id=self.root_folder_id,
                description=f"AEMON outputs for account: {self.account_id}"
            )
            
            self.logger.info(f"✅ Folder structure initialized for account: {self.account_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize folder structure: {e}")
            return False
    
    def get_or_create_date_folder(self, date: str = None) -> Optional[str]:
        """
        Get or create folder for specific date.
        
        Args:
            date: Date string in YYYY-MM-DD format. If None, uses today.
            
        Returns:
            str: Folder ID if successful, None otherwise
        """
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        
        try:
            # Create date folder under account folder
            date_folder_id = self._get_or_create_folder(
                name=date,
                parent_id=self.account_folder_id,
                description=f"AEMON outputs for {self.account_id} on {date}"
            )
            
            self.current_date_folder_id = date_folder_id
            self.logger.info(f"📅 Date folder ready: {date} (ID: {date_folder_id})")
            return date_folder_id
            
        except Exception as e:
            self.logger.error(f"❌ Failed to create date folder for {date}: {e}")
            return None
    
    def upload_draft(self, file_path: str, metadata: dict) -> Optional[str]:
        """
        Upload draft render to drafts/ folder.
        
        Args:
            file_path: Path to the draft file
            metadata: Metadata dictionary
            
        Returns:
            str: File ID if successful, None otherwise
        """
        return self._upload_to_subfolder(
            file_path=file_path,
            metadata=metadata,
            subfolder="drafts",
            file_type="draft"
        )
    
    def upload_final(self, file_path: str, metadata: dict) -> Optional[str]:
        """
        Upload final render to final/ folder.
        
        Args:
            file_path: Path to the final file
            metadata: Metadata dictionary
            
        Returns:
            str: File ID if successful, None otherwise
        """
        return self._upload_to_subfolder(
            file_path=file_path,
            metadata=metadata,
            subfolder="final",
            file_type="final"
        )
    
    def upload_source_files(self, blend_path: str, glb_path: str = None, metadata: dict = None) -> Dict[str, str]:
        """
        Upload .blend and .glb files to source_files/ folder.
        
        Args:
            blend_path: Path to .blend file
            glb_path: Path to .glb file (optional)
            metadata: Metadata dictionary
            
        Returns:
            dict: Dictionary with file IDs {blend_id: str, glb_id: str}
        """
        results = {"blend_id": None, "glb_id": None}
        
        # Upload .blend file
        if os.path.exists(blend_path):
            blend_metadata = metadata.copy() if metadata else {}
            blend_metadata.update({
                "file_type": "source_blend",
                "description": "Blender source file"
            })
            
            results["blend_id"] = self._upload_to_subfolder(
                file_path=blend_path,
                metadata=blend_metadata,
                subfolder="source_files",
                file_type="source_blend"
            )
        
        # Upload .glb file if exists
        if glb_path and os.path.exists(glb_path):
            glb_metadata = metadata.copy() if metadata else {}
            glb_metadata.update({
                "file_type": "source_glb",
                "description": "GLB export file"
            })
            
            results["glb_id"] = self._upload_to_subfolder(
                file_path=glb_path,
                metadata=glb_metadata,
                subfolder="source_files",
                file_type="source_glb"
            )
        
        return results
    
    def upload_to_uploaded(self, file_path: str, youtube_url: str, metadata: dict) -> Optional[str]:
        """
        Upload final video and metadata to uploaded/ folder.
        
        Args:
            file_path: Path to the uploaded video file
            youtube_url: YouTube URL of the uploaded video
            metadata: Metadata dictionary
            
        Returns:
            str: File ID if successful, None otherwise
        """
        # Update metadata with YouTube info
        metadata.update({
            "youtube_url": youtube_url,
            "upload_status": "success",
            "file_type": "uploaded_video"
        })
        
        # Upload the video file
        video_file_id = self._upload_to_subfolder(
            file_path=file_path,
            metadata=metadata,
            subfolder="uploaded",
            file_type="uploaded_video"
        )
        
        # Create YouTube link file
        if video_file_id:
            self._create_youtube_link_file(youtube_url, metadata)
        
        return video_file_id
    
    def list_files_in_folder(self, folder_type: str, date: str = None) -> List[Dict[str, Any]]:
        """
        List files in specific folder (drafts, final, source_files, uploaded).
        
        Args:
            folder_type: Type of folder to list
            date: Date string in YYYY-MM-DD format. If None, uses today.
            
        Returns:
            List[Dict]: List of file information dictionaries
        """
        try:
            # Get date folder
            if not date:
                date = datetime.now().strftime("%Y-%m-%d")
            
            date_folder_id = self.get_or_create_date_folder(date)
            if not date_folder_id:
                return []
            
            # Get subfolder
            subfolder_id = self._get_or_create_folder(
                name=folder_type,
                parent_id=date_folder_id,
                description=f"{folder_type} files for {self.account_id} on {date}"
            )
            
            # List files in subfolder
            results = self.drive_service.files().list(
                q=f"'{subfolder_id}' in parents and trashed=false",
                fields="files(id,name,size,createdTime,modifiedTime,mimeType)"
            ).execute()
            
            files = results.get('files', [])
            self.logger.info(f"📁 Found {len(files)} files in {folder_type}/ folder")
            
            return files
            
        except Exception as e:
            self.logger.error(f"❌ Failed to list files in {folder_type}: {e}")
            return []
    
    def _get_or_create_folder(self, name: str, parent_id: str = None, description: str = "") -> str:
        """
        Get existing folder or create new one.
        
        Args:
            name: Folder name
            parent_id: Parent folder ID (None for root)
            description: Folder description
            
        Returns:
            str: Folder ID
        """
        try:
            # Search for existing folder
            query = f"name='{name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
            if parent_id:
                query += f" and '{parent_id}' in parents"
            
            results = self.drive_service.files().list(
                q=query,
                fields="files(id,name)"
            ).execute()
            
            files = results.get('files', [])
            if files:
                folder_id = files[0]['id']
                self.logger.debug(f"📁 Found existing folder: {name} (ID: {folder_id})")
                return folder_id
            
            # Create new folder
            file_metadata = {
                'name': name,
                'mimeType': 'application/vnd.google-apps.folder',
                'description': description
            }
            
            if parent_id:
                file_metadata['parents'] = [parent_id]
            
            folder = self.drive_service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()
            
            folder_id = folder.get('id')
            self.logger.info(f"📁 Created new folder: {name} (ID: {folder_id})")
            return folder_id
            
        except Exception as e:
            self.logger.error(f"❌ Failed to get/create folder '{name}': {e}")
            raise
    
    def _upload_to_subfolder(self, file_path: str, metadata: dict, subfolder: str, file_type: str) -> Optional[str]:
        """
        Upload file to specific subfolder with metadata.
        
        Args:
            file_path: Path to file to upload
            metadata: Metadata dictionary
            subfolder: Subfolder name (drafts, final, source_files, uploaded)
            file_type: Type of file being uploaded
            
        Returns:
            str: File ID if successful, None otherwise
        """
        try:
            if not os.path.exists(file_path):
                self.logger.error(f"❌ File not found: {file_path}")
                return None
            
            # Get or create date folder
            date_folder_id = self.get_or_create_date_folder()
            if not date_folder_id:
                return None
            
            # Get or create subfolder
            subfolder_id = self._get_or_create_folder(
                name=subfolder,
                parent_id=date_folder_id,
                description=f"{subfolder} files for {self.account_id}"
            )
            
            # Prepare file metadata
            file_metadata = {
                'name': os.path.basename(file_path),
                'parents': [subfolder_id],
                'description': f"{file_type} file for AEMON {self.account_id}"
            }
            
            # Upload file
            media = MediaFileUpload(file_path, resumable=True)
            file = self.drive_service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            file_id = file.get('id')
            
            # Upload metadata file
            self._upload_metadata_file(file_id, metadata, subfolder_id)
            
            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            self.logger.info(f"✅ Uploaded {file_type} to {subfolder}/: {os.path.basename(file_path)} ({file_size_mb:.2f}MB)")
            
            return file_id
            
        except Exception as e:
            self.logger.error(f"❌ Failed to upload {file_type} to {subfolder}: {e}")
            return None
    
    def _upload_metadata_file(self, file_id: str, metadata: dict, folder_id: str) -> Optional[str]:
        """
        Upload metadata JSON file alongside the main file.
        
        Args:
            file_id: ID of the main file
            metadata: Metadata dictionary
            folder_id: Folder ID to upload metadata to
            
        Returns:
            str: Metadata file ID if successful, None otherwise
        """
        try:
            # Add file ID to metadata
            metadata.update({
                "gdrive_file_id": file_id,
                "gdrive_folder_id": folder_id,
                "upload_timestamp": datetime.now().isoformat()
            })
            
            # Create temporary metadata file
            metadata_file = f"metadata_{file_id}.json"
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            # Upload metadata file
            file_metadata = {
                'name': metadata_file,
                'parents': [folder_id],
                'description': f"Metadata for file {file_id}"
            }
            
            media = MediaFileUpload(metadata_file, mimetype='application/json')
            metadata_file_obj = self.drive_service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            metadata_file_id = metadata_file_obj.get('id')
            
            # Clean up temporary file
            os.remove(metadata_file)
            
            self.logger.debug(f"📄 Uploaded metadata file: {metadata_file}")
            return metadata_file_id
            
        except Exception as e:
            self.logger.error(f"❌ Failed to upload metadata file: {e}")
            return None
    
    def _create_youtube_link_file(self, youtube_url: str, metadata: dict) -> Optional[str]:
        """
        Create a text file with YouTube link in uploaded folder.
        
        Args:
            youtube_url: YouTube URL
            metadata: Metadata dictionary
            
        Returns:
            str: Link file ID if successful, None otherwise
        """
        try:
            # Get uploaded folder
            date_folder_id = self.get_or_create_date_folder()
            if not date_folder_id:
                return None
            
            uploaded_folder_id = self._get_or_create_folder(
                name="uploaded",
                parent_id=date_folder_id,
                description="Uploaded videos for AEMON"
            )
            
            # Create YouTube link content
            link_content = f"""YouTube Upload Information
========================

Video URL: {youtube_url}
Upload Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Account: {self.account_id}
Animation: {metadata.get('animation_name', 'Unknown')}

Metadata:
{json.dumps(metadata, indent=2)}
"""
            
            # Create temporary link file
            link_file = f"youtube_link_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with open(link_file, 'w') as f:
                f.write(link_content)
            
            # Upload link file
            file_metadata = {
                'name': link_file,
                'parents': [uploaded_folder_id],
                'description': f"YouTube link for {self.account_id}"
            }
            
            media = MediaFileUpload(link_file, mimetype='text/plain')
            link_file_obj = self.drive_service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            link_file_id = link_file_obj.get('id')
            
            # Clean up temporary file
            os.remove(link_file)
            
            self.logger.info(f"🔗 Created YouTube link file: {youtube_url}")
            return link_file_id
            
        except Exception as e:
            self.logger.error(f"❌ Failed to create YouTube link file: {e}")
            return None







