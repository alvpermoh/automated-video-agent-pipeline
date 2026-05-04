import os
import json
import time
import shutil
import logging
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
from src.uploader.auth import get_youtube_client
from src.uploader.metadata import generate_metadata
from googleapiclient.http import MediaFileUpload

# Cargar variables de entorno
load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Rutas dentro del contenedor
INPUT_DIR = Path("/app/data/output/aprobados")
ARCHIVE_DIR = Path("/app/data/archive")
JOBS_DIR = Path("/app/data/jobs/completed")
CREDS_PATH = Path("/app/claves/youtube_creds.json")
TOKEN_PATH = Path("/app/data/youtube_token.json")
HISTORY_PATH = Path("/app/data/upload_history.json")

class VideoHandler:
    def scan_directory(self):
        """Revisa activamente si hay videos nuevos en la carpeta de aprobados."""
        for video_file in INPUT_DIR.glob("*.mp4"):
            logger.info(f"Nuevo video detectado para subida: {video_file.name}")
            time.sleep(2) # Pequeña pausa de seguridad por si el archivo se está moviendo
            self.process_video(video_file)

    def check_and_publish_comments(self):
        """Busca videos con comentarios PENDING y los publica."""
        if not HISTORY_PATH.exists(): return
        
        try:
            with open(HISTORY_PATH, 'r', encoding='utf-8') as f:
                history = json.load(f)
            
            youtube = get_youtube_client(str(CREDS_PATH), str(TOKEN_PATH))
            updated = False
            
            for item in history:
                if item.get("comment_status") == "PENDING" and item.get("video_id") and item.get("pending_comment"):
                    vid_id = item["video_id"]
                    comment_text = item["pending_comment"]
                    
                    logger.info(f"Intentando publicar comentario pendiente para {vid_id}...")
                    try:
                        youtube.commentThreads().insert(
                            part="snippet",
                            body={
                                "snippet": {
                                    "videoId": vid_id,
                                    "topLevelComment": {"snippet": {"textOriginal": comment_text}}
                                }
                            }
                        ).execute()
                        item["comment_status"] = "PUBLISHED"
                        updated = True
                        logger.info(f"✅ Comentario publicado para {vid_id}")
                    except Exception as e:
                        logger.error(f"Fallo temporal publicando comentario para {vid_id}: {e}")
            
            if updated:
                with open(HISTORY_PATH, 'w', encoding='utf-8') as f:
                    json.dump(history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error en check_and_publish_comments: {e}")

    def calculate_publish_time(self):
        """Calcula el próximo hueco libre: 15:00 o 03:00, máximo 2 por día."""
        history = []
        if HISTORY_PATH.exists():
            try:
                with open(HISTORY_PATH, 'r', encoding='utf-8') as f:
                    history = json.load(f)
            except:
                history = []
        
        # Obtener todas las fechas programadas futuras
        scheduled_times = []
        for item in history:
            p_at = item.get("publish_at")
            if p_at:
                try:
                    # Limpiar el formato Z para fromisoformat si es necesario o manejarlo
                    dt_str = p_at.replace('Z', '+00:00')
                    scheduled_times.append(datetime.fromisoformat(dt_str).replace(tzinfo=None))
                except Exception as e:
                    logger.error(f"Error parseando fecha del historial: {e}")
                    continue
        
        # Empezar a buscar desde hoy
        now = datetime.now()
        target_date = now.replace(hour=15, minute=0, second=0, microsecond=0)
        
        while True:
            # Hueco 1: 15:00 (Hoy o mañana)
            slot1 = target_date.replace(hour=15)
            if slot1 > now + timedelta(minutes=15) and slot1 not in scheduled_times:
                return slot1.astimezone().isoformat()
            
            # Hueco 2: 03:00 (Mañana del target_date)
            slot2 = (target_date + timedelta(days=1)).replace(hour=3)
            if slot2 > now + timedelta(minutes=15) and slot2 not in scheduled_times:
                return slot2.astimezone().isoformat()
            
            # Siguiente ciclo
            target_date += timedelta(days=1)

    def save_to_history(self, job_id, video_id, title, publish_at=None, pinned_comment=None, comment_status="PENDING"):
        history = []
        if HISTORY_PATH.exists():
            try:
                with open(HISTORY_PATH, 'r', encoding='utf-8') as f:
                    history = json.load(f)
            except:
                history = []
        
        if not pinned_comment:
            comment_status = "NOT_NEEDED"

        # Buscar si ya existe una entrada para este job (creada por la UI)
        updated = False
        for item in history:
            if item.get('job_id') == job_id:
                item["video_id"] = video_id
                item["status"] = "Programado" if publish_at else "Subido"
                item["url"] = f"https://youtu.be/{video_id}"
                item["timestamp"] = datetime.now().isoformat()
                if publish_at: item["publish_at"] = publish_at
                item["comment_status"] = comment_status
                item["pending_comment"] = pinned_comment
                updated = True
                break
        
        # Si no existía (subida directa sin pasar por UI), la añadimos
        if not updated:
            history.append({
                "job_id": job_id,
                "video_id": video_id,
                "title": title,
                "timestamp": datetime.now().isoformat(),
                "publish_at": publish_at,
                "url": f"https://youtu.be/{video_id}",
                "status": "Programado" if publish_at else "Subido",
                "comment_status": comment_status,
                "pending_comment": pinned_comment
            })
        
        with open(HISTORY_PATH, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
        logger.info("Historial de subida actualizado.")

    def process_video(self, video_path):
        try:
            filename = video_path.name
            job_id = video_path.stem
            
            logger.info(f"Generando metadatos para {job_id}...")
            metadata = generate_metadata(job_id, str(JOBS_DIR))
            
            publish_at = self.calculate_publish_time()
            logger.info(f"Programando video para: {publish_at}")

            logger.info(f"Iniciando subida a YouTube: {metadata['title']}")
            youtube = get_youtube_client(str(CREDS_PATH), str(TOKEN_PATH))
            
            body = {
                'snippet': {
                    'title': metadata['title'],
                    'description': metadata['description'],
                    'tags': metadata['tags'],
                    'categoryId': '28' # Ciencia y Tecnología
                },
                'status': {
                    'privacyStatus': 'private', # Debe ser private para poder programar
                    'publishAt': publish_at,
                    'selfDeclaredMadeForKids': False
                },
                'recordingDetails': {
                    'locationDescription': 'Planeta Tierra'
                }
            }
            
            # Asegurar que los comentarios estén permitidos
            body['snippet']['defaultLanguage'] = 'es'
            body['snippet']['defaultAudioLanguage'] = 'es'
            
            media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True, mimetype='video/mp4')
            request = youtube.videos().insert(part=','.join(body.keys()), body=body, media_body=media)
            
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    logger.info(f"Subiendo... {int(status.progress() * 100)}%")
            
            logger.info(f"Subida exitosa! ID del video: {response['id']}")
            video_id = response['id']

            # Guardar en Historial para la UI (Inicialmente PENDING si hay comentario)
            self.save_to_history(job_id, video_id, metadata['title'], publish_at, metadata.get('pinned_comment'))

            # Publicar Comentario Fijado con Retraso y Reintentos
            if metadata.get('pinned_comment'):
                time.sleep(15) # Espera de seguridad para que YouTube procese el ID
                for attempt in range(3):
                    try:
                        logger.info(f"Publicando comentario fijado (Intento {attempt+1})...")
                        youtube.commentThreads().insert(
                            part="snippet",
                            body={
                                "snippet": {
                                    "videoId": video_id,
                                    "topLevelComment": {
                                        "snippet": {"textOriginal": metadata['pinned_comment']}
                                    }
                                }
                            }
                        ).execute()
                        logger.info("Comentario publicado exitosamente.")
                        # Actualizar historial a PUBLISHED
                        self.save_to_history(job_id, video_id, metadata['title'], publish_at, metadata.get('pinned_comment'), "PUBLISHED")
                        break
                    except Exception as ce:
                        logger.error(f"Error publicando comentario (Intento {attempt+1}): {ce}")
                        if attempt < 2:
                            time.sleep(10)
                        else:
                            logger.error("Se agotaron los reintentos para el comentario.")
            
            # Archivar
            ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
            shutil.move(str(video_path), str(ARCHIVE_DIR / filename))
            logger.info(f"Video archivado en {ARCHIVE_DIR}")
            
        except Exception as e:
            logger.error(f"Error procesando subida de {video_path.name}: {e}")

def main():
    # Asegurar que los directorios existan
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    logger.info(f"Bot de subida iniciado. Monitoreando {INPUT_DIR}...")
    
    bot = VideoHandler()
    
    # Comprobación inicial de comentarios pendientes
    bot.check_and_publish_comments()

    last_comment_check = time.time()
    try:
        while True:
            bot.scan_directory()
            time.sleep(10) # Escanea la carpeta cada 10 segundos
            
            # Comprobar comentarios cada 30 minutos (1800s)
            if time.time() - last_comment_check > 1800:
                bot.check_and_publish_comments()
                last_comment_check = time.time()
    except KeyboardInterrupt:
        logger.info("Bot detenido por el usuario.")

if __name__ == '__main__':
    main()
