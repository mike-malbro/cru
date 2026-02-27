#!/usr/bin/env python3
"""
AEMON Google Drive CLI

Command-line interface for managing AEMON files in Google Drive.
Provides commands to list, download, and manage files in the organized folder structure.
"""

import sys
import os
import json
import argparse
from datetime import datetime
from pathlib import Path

# Add the src path for imports
src_path = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(src_path))

from aemon.core.google_drive_manager import GoogleDriveManager
from aemon.core.sheets.google_sheet_updater import get_credentials


class AemonGDriveCLI:
    """Command-line interface for AEMON Google Drive management"""
    
    def __init__(self, account_id: str = "aemon"):
        """Initialize the CLI with account ID"""
        self.account_id = account_id
        self.credentials = None
        self.gdrive_manager = None
        
        # Setup logger
        import logging
        self.logger = logging.getLogger(f"AEMON_GDRIVE_CLI_{account_id.upper()}")
        self.logger.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
    
    def initialize(self):
        """Initialize Google Drive connection"""
        try:
            self.credentials = get_credentials()
            self.gdrive_manager = GoogleDriveManager(self.account_id, self.credentials)
            self.gdrive_manager.initialize_folder_structure()
            self.logger.info(f"✅ Connected to Google Drive for account: {self.account_id}")
            return True
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize Google Drive: {e}")
            return False
    
    def list_files(self, folder_type: str = "all", date: str = None):
        """List files in Google Drive folders"""
        if not self.gdrive_manager:
            self.logger.error("❌ Google Drive not initialized")
            return
        
        try:
            if folder_type == "all":
                folder_types = ["drafts", "final", "source_files", "uploaded"]
            else:
                folder_types = [folder_type]
            
            print(f"\n📁 AEMON Google Drive Files - Account: {self.account_id}")
            print("=" * 60)
            
            for folder in folder_types:
                print(f"\n📂 {folder.upper()} FOLDER:")
                print("-" * 40)
                
                files = self.gdrive_manager.list_files_in_folder(folder, date)
                
                if not files:
                    print("   (No files found)")
                    continue
                
                for file in files:
                    file_size = int(file.get('size', 0)) / (1024 * 1024)  # Convert to MB
                    created = file.get('createdTime', 'Unknown')
                    print(f"   📄 {file['name']}")
                    print(f"      Size: {file_size:.2f} MB")
                    print(f"      Created: {created}")
                    print(f"      ID: {file['id']}")
                    print()
            
        except Exception as e:
            self.logger.error(f"❌ Error listing files: {e}")
    
    def download_file(self, file_id: str, output_path: str = None):
        """Download a file from Google Drive"""
        if not self.gdrive_manager:
            self.logger.error("❌ Google Drive not initialized")
            return False
        
        try:
            # Get file metadata
            file_metadata = self.gdrive_manager.drive_service.files().get(
                fileId=file_id,
                fields='name,size,mimeType'
            ).execute()
            
            file_name = file_metadata.get('name', f'file_{file_id}')
            
            if not output_path:
                output_path = f"./downloads/{file_name}"
            
            # Create output directory if needed
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Download file
            request = self.gdrive_manager.drive_service.files().get_media(fileId=file_id)
            
            with open(output_path, 'wb') as f:
                f.write(request.execute())
            
            file_size = int(file_metadata.get('size', 0)) / (1024 * 1024)
            self.logger.info(f"✅ Downloaded: {file_name} ({file_size:.2f} MB) to {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Error downloading file: {e}")
            return False
    
    def get_storage_info(self):
        """Get storage information for the account"""
        if not self.gdrive_manager:
            self.logger.error("❌ Google Drive not initialized")
            return
        
        try:
            print(f"\n💾 AEMON Google Drive Storage Info - Account: {self.account_id}")
            print("=" * 60)
            
            total_files = 0
            total_size_mb = 0
            
            folder_types = ["drafts", "final", "source_files", "uploaded"]
            
            for folder in folder_types:
                files = self.gdrive_manager.list_files_in_folder(folder)
                folder_files = len(files)
                folder_size = sum(int(f.get('size', 0)) for f in files) / (1024 * 1024)
                
                print(f"📂 {folder.upper()}: {folder_files} files, {folder_size:.2f} MB")
                
                total_files += folder_files
                total_size_mb += folder_size
            
            print(f"\n📊 TOTAL: {total_files} files, {total_size_mb:.2f} MB")
            
        except Exception as e:
            self.logger.error(f"❌ Error getting storage info: {e}")
    
    def clean_old_files(self, days: int = 30, dry_run: bool = True):
        """Clean old files (older than specified days)"""
        if not self.gdrive_manager:
            self.logger.error("❌ Google Drive not initialized")
            return
        
        try:
            from datetime import timedelta
            cutoff_date = datetime.now() - timedelta(days=days)
            
            print(f"\n🧹 Cleaning files older than {days} days (cutoff: {cutoff_date.strftime('%Y-%m-%d')})")
            if dry_run:
                print("🔍 DRY RUN MODE - No files will be deleted")
            print("=" * 60)
            
            folder_types = ["drafts", "final", "source_files", "uploaded"]
            total_deleted = 0
            
            for folder in folder_types:
                files = self.gdrive_manager.list_files_in_folder(folder)
                deleted_count = 0
                
                for file in files:
                    created_time = datetime.fromisoformat(file.get('createdTime', '').replace('Z', '+00:00'))
                    
                    if created_time < cutoff_date:
                        if dry_run:
                            print(f"🗑️  Would delete: {file['name']} (created: {created_time.strftime('%Y-%m-%d')})")
                        else:
                            try:
                                self.gdrive_manager.drive_service.files().delete(fileId=file['id']).execute()
                                print(f"🗑️  Deleted: {file['name']}")
                                deleted_count += 1
                            except Exception as e:
                                print(f"❌ Failed to delete {file['name']}: {e}")
                
                if deleted_count > 0:
                    print(f"📂 {folder.upper()}: {deleted_count} files {'would be' if dry_run else 'were'} deleted")
                    total_deleted += deleted_count
            
            if dry_run:
                print(f"\n🔍 DRY RUN: {total_deleted} files would be deleted")
                print("💡 Run with --no-dry-run to actually delete files")
            else:
                print(f"\n✅ Cleanup complete: {total_deleted} files deleted")
            
        except Exception as e:
            self.logger.error(f"❌ Error cleaning files: {e}")


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(description="AEMON Google Drive Management CLI")
    parser.add_argument("--account", default="aemon", help="Account ID (default: aemon)")
    parser.add_argument("--date", help="Specific date (YYYY-MM-DD) to filter by")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # List command
    list_parser = subparsers.add_parser("list", help="List files in Google Drive")
    list_parser.add_argument("--folder", default="all", 
                           choices=["all", "drafts", "final", "source_files", "uploaded"],
                           help="Folder type to list (default: all)")
    
    # Download command
    download_parser = subparsers.add_parser("download", help="Download a file from Google Drive")
    download_parser.add_argument("file_id", help="Google Drive file ID to download")
    download_parser.add_argument("--output", help="Output path for downloaded file")
    
    # Storage command
    subparsers.add_parser("storage", help="Show storage information")
    
    # Clean command
    clean_parser = subparsers.add_parser("clean", help="Clean old files")
    clean_parser.add_argument("--days", type=int, default=30, help="Delete files older than N days (default: 30)")
    clean_parser.add_argument("--no-dry-run", action="store_true", help="Actually delete files (default is dry run)")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Initialize CLI
    cli = AemonGDriveCLI(args.account)
    
    if not cli.initialize():
        sys.exit(1)
    
    # Execute command
    try:
        if args.command == "list":
            cli.list_files(args.folder, args.date)
        elif args.command == "download":
            cli.download_file(args.file_id, args.output)
        elif args.command == "storage":
            cli.get_storage_info()
        elif args.command == "clean":
            cli.clean_old_files(args.days, not args.no_dry_run)
        else:
            print(f"❌ Unknown command: {args.command}")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n👋 Operation cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()







