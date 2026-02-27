"""
Audio selector module for fetching audio tracks from mikes_audio Google Sheet.

This module maintains mikes_audio Google Sheet as the single source of truth
for audio tracks and their start points. gspread is optional; if not installed
(e.g. in Blender's Python), fetch_audio_library() returns [].
"""

from typing import List, Dict, Any


# Google Sheet configuration
SHEET_URL = 'https://docs.google.com/spreadsheets/d/18W7yywtayUD6mwQFweN_vlkjj7Q3EVSazfFCLOc8Um8/edit#gid=1601358942'
WORKSHEET_NAME = 'mikes_audio'

# Column positions (0-indexed) based on sheet structure
FILE_PATH_COL = 4  # Column E (Mikes_Audio) - the full filename that matches local files
START_POINT_COL = 6  # Column G (Start Point)
END_POINT_COL = 7  # Column H (End Point)
DESCRIPTION_COL = 8  # Column I (Description)


def fetch_audio_library() -> List[Dict[str, Any]]:
    """
    Fetch all audio tracks from mikes_audio Google Sheet.
    
    Returns:
        List of dictionaries, each containing:
        - filename: str - The audio file name
        - start_point: float - Start point in seconds
        - end_point: str - End point (optional)
        - description: str - Description of the track
        
    Returns [] if gspread or Google credentials are not available.
    """
    try:
        import gspread
        from aemon.core.sheets.inputs_multi import get_credentials
    except ImportError:
        return []
    try:
        creds = get_credentials()
        client = gspread.authorize(creds)
        sheet = client.open_by_url(SHEET_URL).worksheet(WORKSHEET_NAME)
        
        # Get all values as raw list (handles duplicate headers)
        all_values = sheet.get_all_values()
        
        if len(all_values) < 2:
            print(f"⚠️ mikes_audio sheet has no data rows")
            return []
        
        # Skip header row (index 0) and process data rows
        audio_tracks = []
        
        for row_idx, row in enumerate(all_values[1:], 1):
            # Extract fields from row
            if len(row) > FILE_PATH_COL:
                file_path = row[FILE_PATH_COL].strip()
                
                # Skip empty rows
                if not file_path:
                    continue
                
                # Extract start point
                start_point_str = ""
                if len(row) > START_POINT_COL:
                    start_point_str = row[START_POINT_COL].strip()
                
                try:
                    start_point = float(start_point_str) if start_point_str else 0.0
                except (ValueError, TypeError):
                    start_point = 0.0
                
                # Extract end point
                end_point = ""
                if len(row) > END_POINT_COL:
                    end_point = row[END_POINT_COL].strip()
                
                # Extract description
                description = ""
                if len(row) > DESCRIPTION_COL:
                    description = row[DESCRIPTION_COL].strip()
                
                audio_tracks.append({
                    'filename': file_path,
                    'start_point': start_point,
                    'end_point': end_point,
                    'description': description or file_path,  # Fallback to filename
                })
        
        print(f"📊 Fetched {len(audio_tracks)} audio tracks from mikes_audio sheet")
        return audio_tracks
        
    except Exception as e:
        print(f"❌ Error fetching audio library from mikes_audio sheet: {e}")
        import traceback
        traceback.print_exc()
        return []

