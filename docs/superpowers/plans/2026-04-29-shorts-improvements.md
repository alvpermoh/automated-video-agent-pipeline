# Shorts Automation Improvements Plan v2

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the comment authentication error, speed up the visual hook, add high-impact dynamic subtitles, and integrate cinematic SFX.

**Architecture:** 
- **Uploader**: Add delay and retries for comments on scheduled videos.
- **Engine**: Implement variable scene durations (faster hook), dynamic keyword highlighting based on power-word dictionary + caps detection, and automated SFX mixing.

**Tech Stack:** Python, FFmpeg, YouTube Data API v3.

---

### Task 1: Fix Comment Reliability for Scheduled Videos

**Files:**
- Modify: `src/uploader/bot.py`

- [ ] **Step 1: Add delay and retry logic**
  Wait 15s before commenting and retry up to 3 times.

```python
# Inside process_video, after video_id = response['id']
            
            time.sleep(15) # Wait for YouTube to process the ID

            if metadata.get('pinned_comment'):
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
                        break
                    except Exception as ce:
                        logger.error(f"Error en comentario (Intento {attempt+1}): {ce}")
                        time.sleep(5)
```

---

### Task 2: Fast Visual Hook (Variable Scene Durations)

**Files:**
- Modify: `src/engine/processor.py`

- [ ] **Step 1: Calculate variable durations**
  Make the first 2 scenes fast (1.8s) to hook the viewer.

```python
        # logic inside process_job
        num_scenes = len(scenes)
        hook_duration = 1.8 
        if num_scenes > 2:
            durations = [hook_duration, hook_duration]
            remaining_dur = total_dur - (hook_duration * 2)
            rest_per_scene = remaining_dur / (num_scenes - 2)
            durations.extend([rest_per_scene] * (num_scenes - 2))
        else:
            durations = [total_dur / num_scenes] * num_scenes
```

---

### Task 3: High-Impact Dynamic Subtitles

**Files:**
- Modify: `src/engine/processor.py`

- [ ] **Step 1: Robust Keyword Highlighting**
  Highlight words if they are: 1) In a power-word list, 2) All uppercase, 3) Longer than 8 chars.

```python
def create_srt(scenes, durations, srt_path):
    POWER_WORDS = ["ANIQUILA", "SOLOS", "SILENCIO", "RUINAS", "PARADOJA", "CUÁNTICO", "EXTINCIÓN", "VACÍO", "MISTERIO", "TERROR", "UNIVERSO", "FIN", "MUERTE", "VIDA", "SECRETO", "MENTIRA", "VERDAD"]
    # Logic to add {\c&H00FFFF&} (Yellow) to keywords
```

---

### Task 4: SFX Mixing Infrastructure

**Files:**
- Modify: `src/engine/processor.py`

- [ ] **Step 1: Mix SFX at transitions**
  Look for `assets/sfx/whoosh.wav` and `assets/sfx/impact.wav`. Mix them in the final FFmpeg command using `adelay` and `amix`.

---

### Task 5: Content Variety (Thematic Expansion)

**Files:**
- Modify: `AGENTS.md`

- [ ] **Step 1: Expand the thematic universe**
  Add topics like: Civilizaciones Tipo III, El Gran Filtro, Bosque Oscuro, Simulación, IA vs Humano, Arqueología Galáctica, Paradojas Temporales, El Vacío Industrial.
