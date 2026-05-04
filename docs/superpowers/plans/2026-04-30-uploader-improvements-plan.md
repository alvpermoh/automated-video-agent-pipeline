# Uploader Improvements: Scheduling & Comment Publisher Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Actualizar horarios de programación a 15:00 y 03:00, e implementar un publicador de comentarios robusto y persistente en el bot de subida.

**Architecture:** Modificación de `src/uploader/bot.py` para actualizar la lógica de slots, ampliar el esquema de `upload_history.json` con estados de comentarios, y añadir una tarea periódica de limpieza de comentarios pendientes.

**Tech Stack:** Python, YouTube Data API v3, watchdog.

---

### Task 1: Actualizar Lógica de Horarios (Scheduling)

**Files:**
- Modify: `src/uploader/bot.py`

- [ ] **Step 1: Modificar `calculate_publish_time` para usar 15:00 y 03:00**

Cambiar los objetivos de búsqueda de huecos.

```python
    def calculate_publish_time(self):
        """Calcula el próximo hueco libre: 15:00 o 03:00, máximo 2 por día."""
        # ... logic to load history ...
        
        # Empezar a buscar desde hoy
        now = datetime.now()
        target_date = now.replace(hour=15, minute=0, second=0, microsecond=0)
        
        while True:
            # Hueco 1: 15:00 (Hoy o mañana)
            slot1 = target_date.replace(hour=15)
            if slot1 > now + timedelta(minutes=15) and slot1 not in scheduled_times:
                return slot1.strftime("%Y-%m-%dT%H:%M:%SZ")
            
            # Hueco 2: 03:00 (Mañana del target_date)
            slot2 = (target_date + timedelta(days=1)).replace(hour=3)
            if slot2 > now + timedelta(minutes=15) and slot2 not in scheduled_times:
                return slot2.strftime("%Y-%m-%dT%H:%M:%SZ")
            
            # Siguiente ciclo
            target_date += timedelta(days=1)
```

### Task 2: Persistencia de Comentarios en Historial

**Files:**
- Modify: `src/uploader/bot.py`

- [ ] **Step 1: Actualizar `save_to_history` para incluir metadatos de comentarios**

Añadir campos `comment_status` y `pending_comment` para seguimiento.

```python
    def save_to_history(self, job_id, video_id, title, publish_at=None, pinned_comment=None):
        # ... load history ...
        comment_status = "PENDING" if pinned_comment else "NOT_NEEDED"
        
        # Actualizar entrada existente o crear nueva
        entry = {
            "job_id": job_id,
            "video_id": video_id,
            "title": title,
            "timestamp": datetime.now().isoformat(),
            "publish_at": publish_at,
            "url": f"https://youtu.be/{video_id}",
            "status": "Programado" if publish_at else "Subido",
            "comment_status": comment_status,
            "pending_comment": pinned_comment
        }
        # ... replace or append to history list ...
```

### Task 3: Implementar Publicador Retroactivo

**Files:**
- Modify: `src/uploader/bot.py`

- [ ] **Step 1: Crear función `check_and_publish_comments`**

Esta función escaneará el historial y publicará lo pendiente.

```python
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
```

- [ ] **Step 2: Integrar en `main()` y en el ciclo de vida**

Llamar al inicio y añadir un hilo o intervalo de comprobación.

```python
def main():
    # ... setup ...
    handler = VideoHandler()
    
    # Comprobación inicial de comentarios
    handler.check_and_publish_comments()
    
    # ... watchdog loop ...
    try:
        count = 0
        while True:
            time.sleep(1)
            count += 1
            if count >= 1800: # Cada 30 minutos
                handler.check_and_publish_comments()
                count = 0
    # ...
```

### Task 4: Verificación y Despliegue

- [ ] **Step 1: Reiniciar contenedor `cc-uploader`**
- [ ] **Step 2: Simular subida con un video de test (usando `processor_test.py`)**
- [ ] **Step 3: Verificar en `data/upload_history.json` que el horario es 15:00 o 03:00 y el estado del comentario es coherente**
