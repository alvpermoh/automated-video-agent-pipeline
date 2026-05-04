import os
import json
import time
import shutil
import logging
import subprocess
import re
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

from google.cloud import texttospeech
import vertexai
from vertexai.preview.vision_models import ImageGenerationModel

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

load_dotenv()

BASE_DIR = Path("/app")
DATA_DIR = BASE_DIR / "data"
PENDING_DIR = DATA_DIR / "jobs" / "pending"
PROCESSING_DIR = DATA_DIR / "jobs" / "processing"
COMPLETED_DIR = DATA_DIR / "jobs" / "completed"
FAILED_DIR = DATA_DIR / "jobs" / "failed"
TEMP_DIR = DATA_DIR / "temp"
OUTPUT_DIR = DATA_DIR / "output" / "cuarentena"
USAGE_STATS_FILE = DATA_DIR / "usage_stats.json"
GOOGLE_CREDS = BASE_DIR / "claves" / "google_creds.json"
ASSETS_MUSIC = BASE_DIR / "assets" / "music" / "bg.mp3"

os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(GOOGLE_CREDS)
tts_client = texttospeech.TextToSpeechClient()

def ensure_dirs():
    for d in [PENDING_DIR, PROCESSING_DIR, COMPLETED_DIR, FAILED_DIR, TEMP_DIR, OUTPUT_DIR]:
        d.mkdir(parents=True, exist_ok=True)

def update_usage_stats(chars):
    try:
        stats = {"total_characters": 0, "month": datetime.now().strftime("%Y-%m")}
        if USAGE_STATS_FILE.exists():
            with open(USAGE_STATS_FILE, 'r') as f:
                stats = json.load(f)
        
        current_month = datetime.now().strftime("%Y-%m")
        if stats.get("month") != current_month:
            stats = {"total_characters": 0, "month": current_month}
            
        stats["total_characters"] += chars
        with open(USAGE_STATS_FILE, 'w') as f:
            json.dump(stats, f, indent=4)
        logger.info(f"   Estadísticas actualizadas. Total mes: {stats['total_characters']}")
    except Exception as e:
        logger.error(f"   Error actualizando estadísticas: {e}")

def generate_scene_image_blindado(model, prompt, output_path, scene_index, max_retries=3):
    for attempt in range(max_retries):
        try:
            logger.info(f"   Generando Imagen {scene_index} (Intento {attempt+1})...")
            enhanced_prompt = f"{prompt} -- v{time.time()}"
            response = model.generate_images(prompt=enhanced_prompt, number_of_images=1, aspect_ratio="9:16")
            response[0].save(location=str(output_path))
            if output_path.exists() and output_path.stat().st_size > 50000:
                return True
        except Exception as e:
            logger.error(f"   Fallo en escena {scene_index}: {e}")
            time.sleep(15 if "429" in str(e) else 5)
    
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=gray:s=1080x1920:d=1", "-vframes", "1", str(output_path)], capture_output=True)
    return False

def create_srt(scenes, total_duration, srt_path):
    POWER_WORDS = ["ANIQUILA", "SOLOS", "SILENCIO", "RUINAS", "PARADOJA", "CUÁNTICO", "EXTINCIÓN", "VACÍO", "MISTERIO", "TERROR", "UNIVERSO", "FIN", "MUERTE", "VIDA", "SECRETO", "MENTIRA", "VERDAD", "PELIGRO", "ADVERTENCIA", "FUTURO", "PASADO", "TIEMPO", "ESPACIO", "AGUJERO", "NEGRO", "ESTRELLA", "GALAXIA", "SISTEMA", "SOLAR", "PLANETA", "HUMANO", "IA", "ROBOT", "MÁQUINA", "CONCIENCIA", "ALMA", "DESTINO", "APOCALIPSIS", "GÉNESIS", "BIG", "BANG", "COLAPSO", "SIMULACIÓN", "REALIDAD", "ILUSIÓN", "CÓDIGO", "MATRIX", "DIOS", "CIENCIA", "TECNOLOGÍA", "NUNCA", "SIEMPRE", "AHORA", "MUNDO", "TIERRA", "MARTE", "ESPACIAL", "CÓSMICO", "ETERNO", "GRAN", "FILTRO", "FERMI", "DYSON", "KARDASHEV"]

    all_text = " ".join(s['text'] for s in scenes)
    all_text_len = len(all_text)
    if all_text_len == 0: return

    current_time = 0
    srt_index = 1
    
    with open(srt_path, "w", encoding="utf-8") as f:
        for s in scenes:
            scene_audio_dur = total_duration * (len(s['text']) / all_text_len)
            words_raw = s['text'].split()
            if not words_raw: continue
            
            groups = [words_raw[j:j + 3] for j in range(0, len(words_raw), 3)]
            dur_per_group = scene_audio_dur / len(groups)
            
            for group in groups:
                highlighted_group = []
                for w in group:
                    # Limpiar solo para comparar con POWER_WORDS
                    clean_w = re.sub(r'[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑ]', '', w).upper()
                    display_w = w.upper() # Usar la palabra original (en mayúsculas) para mostrar
                    
                    if clean_w in POWER_WORDS or (w.isupper() and len(w) > 1) or len(clean_w) > 8:
                        highlighted_group.append(f'<font color="#FFFF00">{display_w}</font>')
                    else:
                        highlighted_group.append(display_w)
                
                text = " ".join(highlighted_group)
                st, en = current_time, current_time + dur_per_group - 0.05
                def ft(s): return f"{int(s//3600):02d}:{int((s%3600)//60):02d}:{int(s%60):02d},{int((s-int(s))*1000):03d}"
                f.write(f"{srt_index}\n{ft(st)} --> {ft(en)}\n{text}\n\n")
                current_time += dur_per_group
                srt_index += 1

def process_job(job_path):
    job_id = job_path.stem
    proc_path = PROCESSING_DIR / job_path.name
    try:
        logger.info(f"--- INICIANDO PRODUCCIÓN v2.2 (REVERTED AUDIO): {job_id} ---")
        
        # LIMPIEZA: Borrar carpeta temp al inicio para evitar reusar basura de fallos previos
        if TEMP_DIR.exists():
            shutil.rmtree(str(TEMP_DIR))
        TEMP_DIR.mkdir(parents=True, exist_ok=True)
        
        if not proc_path.exists(): shutil.move(str(job_path), str(proc_path))
        
        is_test = job_id.startswith("test-")

        with open(proc_path, 'r') as f: data = json.load(f)
        script, scenes = data.get('script', ''), data.get('scenes', [])
        if not script or not scenes: raise ValueError("El job no contiene guion o escenas.")

        # 1. TTS
        a_path = TEMP_DIR / "audio.mp3"
        if not a_path.exists():
            logger.info(f"   Generando TTS ({len(script)} caracteres)...")
            s_in = texttospeech.SynthesisInput(text=script)
            voice = texttospeech.VoiceSelectionParams(language_code="es-US", name="es-US-Wavenet-B")
            res = tts_client.synthesize_speech(input=s_in, voice=voice, audio_config=texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3, speaking_rate=1.1))
            with open(a_path, "wb") as out: out.write(res.audio_content)
            update_usage_stats(len(script))

        res_dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(a_path)], capture_output=True, text=True)
        total_dur = float(res_dur.stdout.strip())
        
        num_scenes = len(scenes)
        hook_dur = 1.8 
        if num_scenes > 2:
            durations = [hook_dur, hook_dur]
            remaining_dur = total_dur - (hook_dur * 2)
            rest_per_scene = remaining_dur / (num_scenes - 2)
            durations.extend([rest_per_scene] * (num_scenes - 2))
        else:
            durations = [total_dur / num_scenes] * num_scenes
        fps = 25

        # 3. Imágenes IA
        vertexai.init(project="consultas-cuanticas-494407", location="us-central1")
        img_model = ImageGenerationModel.from_pretrained("imagen-3.0-generate-001")
        image_clips = []
        for i, s in enumerate(scenes):
            scene_dur = durations[i]
            img_p, clip_p = TEMP_DIR / f"scene_{i}.png", TEMP_DIR / f"clip_{i}.mp4"
            
            if is_test:
                if not img_p.exists():
                    logger.info(f"   [MODO TEST] Generando placeholder para escena {i}...")
                    txt = s['prompt'][:30].replace("'", "")
                    cmd_img = [
                        "ffmpeg", "-y", "-f", "lavfi", 
                        "-i", "color=c=blue:s=1080x1920:d=1", 
                        "-vf", f"drawtext=text='TEST {i}\\n{txt}':fontcolor=white:fontsize=40:x=(w-text_w)/2:y=(h-text_h)/2",
                        "-vframes", "1", str(img_p)
                    ]
                    subprocess.run(cmd_img, capture_output=True)
            else:
                if not img_p.exists() or img_p.stat().st_size < 1000:
                    generate_scene_image_blindado(img_model, s['prompt'], img_p, i)

            if not clip_p.exists():
                logger.info(f"   Renderizando clip {i}...")
                num_frames = int(scene_dur * fps)
                z_speed = 0.002 if i < 2 else 0.001
                vf = f"scale=1920:3413,zoompan=z='zoom+{z_speed}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={num_frames}:s=1080x1920:fps={fps},format=yuv420p"
                subprocess.run(["ffmpeg", "-y", "-loop", "1", "-t", str(scene_dur), "-i", str(img_p), "-vf", vf, "-c:v", "libx264", "-preset", "ultrafast", "-frames:v", str(num_frames), str(clip_p)], check=True, capture_output=True)
            image_clips.append(clip_p)

        # 4. Unión y Mezcla
        concat_txt = TEMP_DIR / "list.txt"
        with open(concat_txt, "w") as f:
            for c in image_clips: f.write(f"file '{c.name}'\n")
        joined_v = TEMP_DIR / "joined.mp4"
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(joined_v)], check=True, capture_output=True)

        srt_p = TEMP_DIR / "subtitles.srt"
        create_srt(scenes, total_dur, srt_p)
        final_v = OUTPUT_DIR / f"{job_id}.mp4"
        ass_style = "FontSize=16,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H00000000,BorderStyle=3,Outline=0,Shadow=0,Alignment=2,MarginV=60"

        
        cmd = ["ffmpeg", "-y", "-i", str(joined_v), "-i", str(a_path)]
        
        def find_sfx(name):
            for ext in [".wav", ".mp3", ".aif", ".aiff"]:
                p = BASE_DIR / "assets" / "sfx" / f"{name}{ext}"
                if p.exists(): return p
            return None

        whoosh_p, impact_p = find_sfx("whoosh"), find_sfx("impact")
        if whoosh_p: cmd.extend(["-i", str(whoosh_p)])
        if impact_p: cmd.extend(["-i", str(impact_p)])
        
        has_bg = ASSETS_MUSIC.exists()
        if has_bg: cmd.extend(["-stream_loop", "-1", "-i", str(ASSETS_MUSIC)])
        
        # Mezcla Simple
        f_v = f"[0:v]subtitles='{srt_p}':force_style='{ass_style}'[v]"
        a_filters = ["[1:a]volume=1.5[voice]"]
        mix_targets = ["[voice]"]
        
        curr_idx = 2
        if whoosh_p:
            a_filters.append(f"[{curr_idx}:a]asplit=2[w1][w2];[w1]adelay=0|0[wd1];[w2]adelay=1800|1800[wd2];[wd1][wd2]amix=inputs=2[whooshes];[whooshes]volume=0.8[w_final]")
            mix_targets.append("[w_final]")
            curr_idx += 1
        
        if impact_p:
            a_filters.append(f"[{curr_idx}:a]adelay=0|0[impact];[impact]volume=1.0[i_final]")
            mix_targets.append("[i_final]")
            curr_idx += 1
            
        if has_bg:
            a_filters.append(f"[{curr_idx}:a]volume=0.2[music]")
            mix_targets.append("[music]")

        f_a = f"{';'.join(a_filters)};{''.join(mix_targets)}amix=inputs={len(mix_targets)}:duration=first[a]"
        f_complex = f"{f_v};{f_a}"

        cmd.extend(["-filter_complex", f_complex, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "ultrafast", "-t", str(total_dur), str(final_v)])
        subprocess.run(cmd, check=True, capture_output=True)

        shutil.move(str(proc_path), str(COMPLETED_DIR / proc_path.name))
        logger.info(f"✅ ÉXITO TOTAL: {final_v.name}")
    except Exception as e:
        logger.error(f"❌ FALLO en {job_id}: {e}")
        if proc_path.exists(): shutil.move(str(proc_path), str(FAILED_DIR / proc_path.name))

# Rutas de Test Aisladas para validación segura
TEST_OUTPUT_DIR = DATA_DIR / "test_output"

def process_test_job(job_path):
    """Lógica experimental v2.2.1: Sincronización all_text + Edge-TTS"""
    job_id = job_path.stem
    proc_path = PROCESSING_DIR / job_path.name
    try:
        logger.info(f"--- [MODO TEST v2.2.1] Procesando: {job_id} ---")
        if TEMP_DIR.exists(): shutil.rmtree(str(TEMP_DIR))
        TEMP_DIR.mkdir(parents=True, exist_ok=True)
        TEST_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
        if not proc_path.exists(): shutil.move(str(job_path), str(proc_path))
        
        with open(proc_path, 'r') as f: data = json.load(f)
        scenes = data.get('scenes', [])
        if not scenes: raise ValueError("El job no contiene escenas.")

        # 1. TTS (Sincronización Total v2.2.1: Usamos el texto de las escenas para el audio)
        all_text = " ".join(s['text'] for s in scenes)
        a_path = TEMP_DIR / "audio.mp3"
        logger.info(f"   [MODO TEST] Generando Edge-TTS ({len(all_text)} caracteres)...")
        subprocess.run(["edge-tts", "--voice", "es-ES-AlvaroNeural", "--text", all_text, "--write-media", str(a_path)], check=True)

        res_dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(a_path)], capture_output=True, text=True)
        total_dur = float(res_dur.stdout.strip())
        
        num_scenes = len(scenes)
        durations = [total_dur / num_scenes] * num_scenes
        fps = 25

        # 3. Imágenes IA (Placeholder en test)
        image_clips = []
        for i, s in enumerate(scenes):
            scene_dur = durations[i]
            img_p, clip_p = TEMP_DIR / f"scene_{i}.png", TEMP_DIR / f"clip_{i}.mp4"
            
            logger.info(f"   [MODO TEST] Generando placeholder para escena {i}...")
            txt = s['prompt'][:30].replace("'", "")
            cmd_img = [
                "ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=blue:s=1080x1920:d=1", 
                "-vf", f"drawtext=text='TEST {i}\\n{txt}':fontcolor=white:fontsize=40:x=(w-text_w)/2:y=(h-text_h)/2",
                "-vframes", "1", str(img_p)
            ]
            subprocess.run(cmd_img, capture_output=True)

            num_frames = int(scene_dur * fps)
            vf = f"scale=1920:3413,zoompan=z='zoom+0.001':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={num_frames}:s=1080x1920:fps={fps},format=yuv420p"
            subprocess.run(["ffmpeg", "-y", "-loop", "1", "-t", str(scene_dur), "-i", str(img_p), "-vf", vf, "-c:v", "libx264", "-preset", "ultrafast", "-frames:v", str(num_frames), str(clip_p)], check=True, capture_output=True)
            image_clips.append(clip_p)

        # 4. Unión y Mezcla
        concat_txt = TEMP_DIR / "list.txt"
        with open(concat_txt, "w") as f:
            for c in image_clips: f.write(f"file '{c.name}'\n")
        joined_v = TEMP_DIR / "joined.mp4"
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(joined_v)], check=True, capture_output=True)

        srt_p = TEMP_DIR / "subtitles.srt"
        create_srt(scenes, total_dur, srt_p)
        final_v = TEST_OUTPUT_DIR / f"{job_id}.mp4"
        ass_style = "FontSize=16,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H00000000,BorderStyle=3,Outline=0,Shadow=0,Alignment=2,MarginV=60"
        
        cmd = ["ffmpeg", "-y", "-i", str(joined_v), "-i", str(a_path)]
        if ASSETS_MUSIC.exists(): cmd.extend(["-stream_loop", "-1", "-i", str(ASSETS_MUSIC)])
        
        f_v = f"[0:v]subtitles='{srt_p}':force_style='{ass_style}'[v]"
        f_a = "[1:a]volume=1.5[voice];[2:a]volume=0.2[music];[voice][music]amix=inputs=2:duration=first[a]"
        if not ASSETS_MUSIC.exists(): f_a = "[1:a]volume=1.5[a]"
        
        cmd.extend(["-filter_complex", f"{f_v};{f_a}", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "ultrafast", "-t", str(total_dur), str(final_v)])
        subprocess.run(cmd, check=True, capture_output=True)

        shutil.move(str(proc_path), str(COMPLETED_DIR / proc_path.name))
        logger.info(f"✅ ÉXITO TEST v2.2.1: {final_v.name}")
    except Exception as e:
        logger.error(f"❌ FALLO TEST: {e}")
        if proc_path.exists(): shutil.move(str(proc_path), str(FAILED_DIR / proc_path.name))

def main():
    ensure_dirs()
    os.chdir("/app")
    logger.info("Motor de Producción v2.2 Listo.")

if __name__ == "__main__": main()
