import gspread
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
import os
import json
from datetime import datetime

def get_credentials():
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive.file']
    TOKEN_PATH = 'token_write.json'
    
    creds = None  # Initializing creds to None
    
    # Check if token file exists and load it
    if os.path.exists(TOKEN_PATH):
        with open(TOKEN_PATH, 'r') as token_file:
            creds_data = json.load(token_file)
            creds = Credentials.from_authorized_user_info(creds_data, SCOPES)
            
            # If credentials are expired but refresh token is available, refresh the credentials
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
    
    # If no token file or creds are invalid, go through the OAuth flow
    if not creds or not creds.valid:
        client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "")
        client_secret = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "")
        if not client_id or not client_secret:
            raise ValueError(
                "Google OAuth credentials required. Set GOOGLE_OAUTH_CLIENT_ID and "
                "GOOGLE_OAUTH_CLIENT_SECRET, or use a client_secrets.json file."
            )
        flow = InstalledAppFlow.from_client_config({
            "installed": {
                "client_id": client_id,
                "project_id": os.environ.get("GOOGLE_OAUTH_PROJECT_ID", "desktop-read-spreadsheet"),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "client_secret": client_secret,
                "redirect_uris": ["http://localhost"]
            }
        }, SCOPES)

        creds = flow.run_local_server(port=0)
        
        # Save the credentials for the next run
        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())
    
    return creds

def fetch_last_row_from_sheet(sheet_url):
    creds = get_credentials()
    client = gspread.authorize(creds)
    
    sheet = client.open_by_url(sheet_url).worksheet('Master')
    all_records = sheet.get_all_records()

    # Get the last row
    last_row = all_records[-1]
    
    # Stripping extraneous quotes
    for key, value in last_row.items():
        last_row[key] = str(value).strip('"')
    
    return last_row

def update_status(sheet_url, worksheet_name, video_number, status="Completed"):
    creds = get_credentials()
    client = gspread.authorize(creds)
    
    sheet = client.open_by_url(sheet_url).worksheet(worksheet_name)  # Use worksheet_name instead of hardcoded 'master'
    
    # Find the row based on the "Video#-"
    cell = sheet.find(video_number)
    status_col = sheet.find("Status").col
    datetime_uploaded_col = sheet.find("Datetime uploaded").col
    
    # Update the "Status" column
    sheet.update_cell(cell.row, status_col, status)
    
    # Update the "Datetime uploaded" column
    current_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    sheet.update_cell(cell.row, datetime_uploaded_col, current_datetime)


from googleapiclient.http import MediaFileUpload
from googleapiclient.discovery import build


def create_new_folder(credentials, parent_folder_id, folder_name):
    drive_service = build('drive', 'v3', credentials=credentials)
    file_metadata = {
        'name': folder_name,
        'mimeType': 'application/vnd.google-apps.folder',
        'parents': [parent_folder_id] if parent_folder_id else []
    }
    folder = drive_service.files().create(body=file_metadata, fields='id').execute()
    return folder.get('id')

def upload_file_to_drive(credentials, file_path, folder_id, mime_type='application/octet-stream'):
    drive_service = build('drive', 'v3', credentials=credentials)
    file_metadata = {
        'name': os.path.basename(file_path),
        'parents': [folder_id]
    }
    media = MediaFileUpload(file_path, mimetype=mime_type)
    file = drive_service.files().create(body=file_metadata, media_body=media, fields='id').execute()
    return file.get('id')
