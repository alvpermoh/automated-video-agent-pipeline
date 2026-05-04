# YouTube Uploader Daemon Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a background service that automatically uploads approved videos to YouTube Shorts with AI-optimized metadata.

**Architecture:** Event-driven daemon using `watchdog` to monitor the `data/output/aprobados` folder. Uses Gemini 1.5 Pro for metadata and YouTube Data API v3 for publishing.

**Tech Stack:** Python 3.11, `google-api-python-client`, `google-auth-oauthlib`, `watchdog`, `google-generativeai`, `python-dotenv`.

---

### Task 1: Project Scaffolding and Docker Configuration

**Files:**
- Create: `src/uploader/Dockerfile`
- Create: `src/uploader/.env.example`

- [ ] **Step 1: Create the Dockerfile**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libc6-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements from root
COPY requirements-common.txt .
RUN pip install --no-cache-dir -r requirements-common.txt

# Copy source code
COPY src/uploader/ /app/src/uploader/
# We expect data and claves to be mounted as volumes

ENV PYTHONPATH=/app
CMD ["python", "src/uploader/bot.py"]
```

- [ ] **Step 2: Create .env.example**
```env
GOOGLE_API_KEY=your_gemini_api_key
YOUTUBE_PRIVACY_STATUS=public
```

- [ ] **Step 3: Commit scaffolding**
```bash
git add src/uploader/Dockerfile src/uploader/.env.example
git commit -m "chore(uploader): add Dockerfile and env example"
```

---

### Task 2: YouTube Authentication Module

**Files:**
- Create: `src/uploader/auth.py`

- [ ] **Step 1: Implement auth logic**
```python
import os
import pickle
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/youtube.upload']

def get_youtube_client(creds_path, token_path):
    creds = None
    if os.path.exists(token_path):
        with open(token_path, 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
            # In Docker/Headless, we use console flow
            creds = flow.run_local_server(port=0, open_browser=False)
        
        with open(token_path, 'wb') as token:
            pickle.dump(creds, token)
            
    return build('youtube', 'v3', credentials=creds)
```

- [ ] **Step 2: Commit auth module**
```bash
git add src/uploader/auth.py
git commit -m "feat(uploader): add YouTube authentication module"
```

---

### Task 3: Metadata Generation with Gemini

**Files:**
- Create: `src/uploader/metadata.py`

- [ ] **Step 1: Implement metadata generator**
```python
import os
import json
import google.generativeai as genai

def generate_metadata(job_id, jobs_dir):
    job_path = os.path.join(jobs_dir, f"{job_id}.json")
    if not os.path.exists(job_path):
        return {"title": "Consultas Cuánticas #Shorts", "description": "Futurología y ciencia ficción.", "tags": ["ciencia", "futuro"]}

    with open(job_path, 'r', encoding='utf-8') as f:
        job_data = json.load(f)
    
    topic = job_data.get('topic', 'Desconocido')
    
    genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
    model = genai.GenerativeModel('gemini-1.5-pro')
    
    prompt = f"""
    Genera metadatos optimizados para un YouTube Short sobre el tema: "{topic}".
    Responde ÚNICAMENTE en formato JSON con las llaves: "title", "description", "tags".
    - El título debe ser impactante, menos de 60 caracteres y terminar en #Shorts.
    - La descripción debe ser un resumen cautivador.
    - Los tags deben ser una lista de strings.
    """
    
    response = model.generate_content(prompt)
    try:
        # Simple JSON extraction
        text = response.text.strip()
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        return json.loads(text)
    except:
        return {
            "title": f"{topic} | Consultas Cuánticas #Shorts",
            "description": f"Explorando {topic} desde una perspectiva cuántica.",
            "tags": ["futurologia", "shorts", "cienciaficcion"]
        }
```

- [ ] **Step 2: Commit metadata module**
```bash
git add src/uploader/metadata.py
git commit -m "feat(uploader): add Gemini metadata generator"
```

---

### Task 4: Main Uploader Bot

**Files:**
- Create: `src/uploader/bot.py`

- [ ] **Step 1: Implement the watchdog and upload loop**
```python
import os
import time
import shutil
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from src.uploader.auth import get_youtube_client
from src.uploader.metadata import generate_metadata
from googleapiclient.http import MediaFileUpload

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

INPUT_DIR = "/app/data/output/aprobados"
ARCHIVE_DIR = "/app/data/archive"
JOBS_DIR = "/app/data/jobs/completed"
CREDS_PATH = "/app/claves/youtube_creds.json"
TOKEN_PATH = "/app/data/youtube_token.json"

class VideoHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith(".mp4"):
            logging.info(f"Nuevo video detectado: {event.src_path}")
            # Esperar un poco para asegurar que el archivo esté completo
            time.sleep(5)
            self.process_video(event.src_path)

    def process_video(self, video_path):
        try:
            filename = os.path.basename(video_path)
            job_id = filename.replace(".mp4", "")
            
            logging.info(f"Procesando Job ID: {job_id}")
            metadata = generate_metadata(job_id, JOBS_DIR)
            
            youtube = get_youtube_client(CREDS_PATH, TOKEN_PATH)
            
            body = {
                'snippet': {
                    'title': metadata['title'],
                    'description': metadata['description'],
                    'tags': metadata['tags'],
                    'categoryId': '28' # Science & Technology
                },
                'status': {
                    'privacyStatus': os.getenv("YOUTUBE_PRIVACY_STATUS", "public"),
                    'selfDeclaredMadeForKids': False
                }
            }
            
            media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype='video/mp4')
            
            request = youtube.videos().insert(part=','.join(body.keys()), body=body, media_body=media)
            
            logging.info(f"Subiendo a YouTube: {metadata['title']}...")
            response = request.execute()
            
            logging.info(f"Subida exitosa. Video ID: {response['id']}")
            
            # Archivar
            os.makedirs(ARCHIVE_DIR, exist_ok=True)
            shutil.move(video_path, os.path.join(ARCHIVE_DIR, filename))
            logging.info(f"Video movido a archivo.")
            
        except Exception as e:
            logging.error(f"Error procesando {video_path}: {e}")

if __name__ == "__main__":
    observer = Observer()
    handler = VideoHandler()
    observer.schedule(handler, INPUT_DIR, recursive=False)
    
    logging.info(f"Uploader iniciado. Monitoreando {INPUT_DIR}...")
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
```

- [ ] **Step 2: Commit bot logic**
```bash
git add src/uploader/bot.py
git commit -m "feat(uploader): add main bot logic and watchdog"
```

---

### Task 5: Integration Check

- [ ] **Step 1: Check imports and paths**
- [ ] **Step 2: Dry run (check if it starts without errors)**
- [ ] **Step 3: Verification of directory existence**
