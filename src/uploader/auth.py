import os
import pickle
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = [
    'https://www.googleapis.com/auth/youtube',
    'https://www.googleapis.com/auth/youtube.upload',
    'https://www.googleapis.com/auth/youtube.force-ssl',
    'https://www.googleapis.com/auth/yt-analytics.readonly',
    'https://www.googleapis.com/auth/youtube.readonly'
]

def get_youtube_client(creds_path, token_path):
    creds = None
    # El token_path persistirá las credenciales una vez obtenidas
    if os.path.exists(token_path):
        with open(token_path, 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(creds_path):
                raise FileNotFoundError(f"No se encontró el archivo de credenciales en {creds_path}")
                
            flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
            # Para Docker/Headless sin navegador, usamos run_local_server con open_browser=False
            # Esto imprimirá una URL en la consola para que el usuario la pegue.
            creds = flow.run_local_server(port=0, open_browser=False)
        
        with open(token_path, 'wb') as token:
            pickle.dump(creds, token)
            
    return build('youtube', 'v3', credentials=creds)
