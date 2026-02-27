import gspread
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
import os
import json

# OAuth2 setup
def get_credentials():
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets.readonly']
    TOKEN_PATH = 'token.json'
    
    creds = None
    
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

# Function to fetch all rows from a specific worksheet
def fetch_all_rows_from_sheet(sheet_url, worksheet_name):
    creds = get_credentials()
    client = gspread.authorize(creds)
    sheet = client.open_by_url(sheet_url).worksheet(worksheet_name)  # Accessing the specific worksheet
    all_records = sheet.get_all_records()
    return all_records

# Function to read Google Sheet data from a specific worksheet
def sheet_to_inputs(sheet_url, worksheet_name):
    creds = get_credentials()
    client = gspread.authorize(creds)
    sheet = client.open_by_url(sheet_url).worksheet(worksheet_name)  # Accessing the specific worksheet
    all_records = sheet.get_all_records()

    # Assuming you want the last row, like your CSV example
    last_row = all_records[-1]
    
    # Stripping extraneous quotes, like your CSV example
    for key, value in last_row.items():
        last_row[key] = str(value).strip('"')
    
    return last_row

# Example usage:
sheet_url = 'https://docs.google.com/spreadsheets/d/18W7yywtayUD6mwQFweN_vlkjj7Q3EVSazfFCLOc8Um8/edit#gid=1601358942'
worksheet_name = '03_Videos'  # Change this based on the script you are running

all_inputs = fetch_all_rows_from_sheet(sheet_url, worksheet_name)

# Print all inputs
print(all_inputs)
