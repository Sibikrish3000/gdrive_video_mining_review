import os
import shutil
import threading
from flask import Flask, render_template, request, redirect, url_for, send_from_directory
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

# --- DOCKER-AWARE CONFIGURATION ---
# Load environment variables from the .env file passed by Docker Compose
load_dotenv()

# Define paths that will be used inside the container
# These paths correspond to the volumes mounted in docker-compose.yml
CONFIG_DIR = "config"
TOKEN_FILE = os.path.join(CONFIG_DIR, "token.json")
CREDENTIALS_FILE = "credentials.json" # Assumes it's at the root
TEMP_CACHE_DIR = "temp_video_cache"
SCOPES = ['https://www.googleapis.com/auth/drive']
PENDING_FOLDER_ID = os.getenv("PENDING_REVIEW_FOLDER_ID")
APPROVED_FOLDER_ID = os.getenv("FINAL_APPROVED_FOLDER_ID")

app = Flask(__name__)
app.secret_key = 'super-secret-key-change-me'

# --- GOOGLE DRIVE AUTHENTICATION ---
def get_drive_service():
    # Ensure the config directory exists inside the container
    os.makedirs(CONFIG_DIR, exist_ok=True)
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # We need to map credentials.json into the container for this to work
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
    return build('drive', 'v3', credentials=creds)

# --- BACKGROUND CACHING FUNCTION ---
def cache_video_in_background(file_id, file_name):
    """Downloads a video file from Drive to the local cache in a separate thread."""
    service = get_drive_service()
    local_dir = os.path.join(TEMP_CACHE_DIR, file_id)
    os.makedirs(local_dir, exist_ok=True)
    local_path = os.path.join(local_dir, "video.mp4")

    if os.path.exists(local_path):
        print(f"[Pre-cache] Skipping {file_name}, already cached.")
        return

    print(f"[Pre-cache] Starting background download for next video: {file_name}")
    try:
        request_file = service.files().get_media(fileId=file_id)
        with open(local_path, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request_file)
            done = False
            while not done:
                status, done = downloader.next_chunk()
        print(f"[Pre-cache] SUCCESS: Finished caching {file_name}")
    except Exception as e:
        print(f"[Pre-cache] ERROR: Failed to cache {file_name}. Reason: {e}")

# --- FLASK ROUTES ---
@app.route('/')
def index():
    service = get_drive_service()
    
    # --- PAGINATION LOGIC TO FETCH ALL VIDEOS ---
    all_videos = []
    page_token = None
    query = f"'{PENDING_FOLDER_ID}' in parents and trashed=false"
    
    while True:
        # Request a page of results. Max pageSize is 1000.
        # We must include 'nextPageToken' in the fields to know if there are more pages.
        results = service.files().list(
            q=query,
            pageSize=1000, 
            fields="nextPageToken, files(id, name)",
            pageToken=page_token
        ).execute()
        
        items = results.get('files', [])
        all_videos.extend(items)
        
        page_token = results.get('nextPageToken', None)
        # If there's no nextPageToken, we've fetched all the results.
        if page_token is None:
            break
            
    print(f"Found a total of {len(all_videos)} videos in the review folder.")
    # --- END OF PAGINATION LOGIC ---

    current_video = None
    if all_videos:
        current_video_data = all_videos[0]
        next_video_data = all_videos[1] if len(all_videos) > 1 else None

        current_video_dir = os.path.join(TEMP_CACHE_DIR, current_video_data['id'])
        current_video_path = os.path.join(current_video_dir, "video.mp4")
        
        if not os.path.exists(current_video_path):
            print(f"Video '{current_video_data['name']}' not in cache. Downloading now...")
            os.makedirs(current_video_dir, exist_ok=True)
            try:
                request_file = service.files().get_media(fileId=current_video_data['id'])
                with open(current_video_path, "wb") as fh:
                    downloader = MediaIoBaseDownload(fh, request_file)
                    done = False
                    while not done: status, done = downloader.next_chunk()
                print("  - Download complete.")
                current_video = current_video_data
            except Exception as e:
                print(f"  - ERROR: Failed to download current video. Reason: {e}")
                current_video = None
        else:
            print(f"Found pre-cached video: {current_video_data['name']}")
            current_video = current_video_data

        if next_video_data:
            threading.Thread(target=cache_video_in_background, 
                             args=(next_video_data['id'], next_video_data['name'])).start()

    return render_template('index.html', 
                           video=current_video, 
                           total_videos=len(all_videos), # Use the full list for the count
                           current_video_index=1 if current_video else 0)

@app.route('/local_video/<file_id>')
def serve_local_video(file_id):
    """Serves the video from our verified local cache."""
    local_dir = os.path.join(TEMP_CACHE_DIR, file_id)
    return send_from_directory(local_dir, "video.mp4")

@app.route('/action/<action_type>/<file_id>', methods=['POST'])
def handle_action(action_type, file_id):
    """Handles Approve/Delete and cleans up the cache for the processed video."""
    service = get_drive_service()
    if action_type == 'approve':
        file = service.files().get(fileId=file_id, fields='parents').execute()
        previous_parents = ",".join(file.get('parents'))
        service.files().update(fileId=file_id, addParents=APPROVED_FOLDER_ID, removeParents=previous_parents).execute()
        print(f"Approved (Moved) video: {file_id}")
    elif action_type == 'delete':
        service.files().delete(fileId=file_id).execute()
        print(f"Deleted video: {file_id}")
    
    # Clean up the local cache for the video we just actioned
    cached_dir = os.path.join(TEMP_CACHE_DIR, file_id)
    if os.path.exists(cached_dir):
        shutil.rmtree(cached_dir)
        print(f"Cleaned up cache for {file_id}")
        
    return redirect(url_for('index'))


if __name__ == '__main__':
    # This block now starts the production-ready Waitress server
    from waitress import serve
    
    # Clean up the entire cache from any previous sessions on startup
    if os.path.exists(TEMP_CACHE_DIR):
        shutil.rmtree(TEMP_CACHE_DIR)
    os.makedirs(TEMP_CACHE_DIR)
    
    print("Starting Production Server with Waitress...")
    print("Go to http://127.0.0.1:5000 in your browser.")
    
    # This command tells Waitress to serve your Flask app
    serve(app, host='127.0.0.1', port=5000)