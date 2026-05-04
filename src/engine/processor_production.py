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

import whisper
from google.cloud import texttospeech
import vertexai
from vertexai.preview.vision_models import ImageGenerationModel
from constants import POWER_WORDS

logging.basicConfig(level=logging.INFO, format='%(asctime)s - [PROD] - %(levelname)s - %(message)s')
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

def create_ass(words_data, ass_path):
    if not words_data: return

    ass_header = """[Script Info]
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,16,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,3,0,0,2,30,30,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def ft(s):
        h = int(s // 3600)
        m = int((s % 3600) // 60)
        sec = int(s % 60)
        cs = int(round((s - int(s)) * 100))
        return f"{h}:{m:02d}:{sec:02d}.{cs:02d}"

    chunks = [words_data[i:i + 3] for i in range(0, len(words_data), 3)]
    lines = []
    
    for chunk in chunks:
        if not chunk: continue
        chunk_end = chunk[-1]['end']
        
        for i, active_word in enumerate(chunk):
            start_time = active_word['start']
            end_time = chunk[i+1]['start'] if i + 1 < len(chunk) else chunk_end
            
            if end_time <= start_time:
                end_time = start_time + 0.1
            
            text_parts = []
            for w in chunk:
                display_text = w['text'].upper()
                clean_w = re.sub(r'[^A-ZÁÉÍÓÚÑ]', '', display_text)
                is_power = clean_w in POWER_WORDS or len(clean_w) > 8
                
                color_tag = "{\\c&H00FFFF&}" if is_power else "" 
                reset_color = "{\\c&HFFFFFF&}" if is_power else ""
                
                if w == active_word:
                    part = f"{color_tag}{{\\fscx120\\fscy120}}{display_text}{{\\fscx100\\fscy100}}{reset_color}"
                else:
                    part = f"{color_tag}{display_text}{reset_color}"
                text_parts.append(part)
            
            line_text = " ".join(text_parts)
            lines.append(f"Dialogue: 0,{ft(start_time)},{ft(end_time)},Default,,0,0,0,,{line_text}")

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass_header + "\n".join(lines) + "\n")

def process_job(job_path):
    ensure_dirs()
    job_id = job_path.stem
    proc_path = PROCESSING_DIR / job_path.name
    try:
        logger.info(f"--- INICIANDO PRODUCCIÓN: {job_id} ---")
        
        if TEMP_DIR.exists():
            shutil.rmtree(str(TEMP_DIR))
        TEMP_DIR.mkdir(parents=True, exist_ok=True)
        
        if not proc_path.exists(): shutil.move(str(job_path), str(proc_path))

        with open(proc_path, 'r') as f: data = json.load(f)
        script, scenes = data.get('script', ''), data.get('scenes', [])
        if not script or not scenes: raise ValueError("El job no contiene guion o escenas.")

        # TTS Google Cloud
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
        
        logger.info("   Ejecutando Whisper para alineación forzada (estilo Karaoke)...")
        model = whisper.load_model("base")
        result = model.transcribe(str(a_path), word_timestamps=True, language="es")
        
        words_data = []
        for segment in result.get('segments', []):
            for word in segment.get('words', []):
                words_data.append({
                    'text': word['word'].strip(),
                    'start': word['start'],
                    'end': word['end']
                })
        
        num_scenes = len(scenes)
        hook_dur = 1.8 
        if num_scenes > 2:
            durations = [hook_dur, hook_dur]
            remaining_dur = total_dur - (hook_dur * 2)
            durations.extend([remaining_dur / (num_scenes - 2)] * (num_scenes - 2))
        else:
            durations = [total_dur / num_scenes] * num_scenes
        fps = 25

        # Imágenes VertexAI
        vertexai.init(project="consultas-cuanticas-494407", location="us-central1")
        img_model = ImageGenerationModel.from_pretrained("imagen-3.0-generate-001")
        image_clips = []
        for i, s in enumerate(scenes):
            scene_dur = durations[i]
            img_p, clip_p = TEMP_DIR / f"scene_{i}.png", TEMP_DIR / f"clip_{i}.mp4"
            if not img_p.exists() or img_p.stat().st_size < 1000:
                generate_scene_image_blindado(img_model, s['prompt'], img_p, i)
            
            frames = int(scene_dur * fps)
            if i % 2 == 0:
                vf = f"scale=1920:3413,zoompan=z='zoom+0.002':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={fps},format=yuv420p"
            else:
                vf = f"scale=1920:3413,zoompan=z='1.15':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(on/{frames})':d={frames}:s=1080x1920:fps={fps},format=yuv420p"
                
            subprocess.run(["ffmpeg", "-y", "-loop", "1", "-t", str(scene_dur), "-i", str(img_p), "-vf", vf, "-c:v", "libx264", "-preset", "ultrafast", "-frames:v", str(frames), str(clip_p)], check=True, capture_output=True)
            image_clips.append(clip_p)

        concat_txt = TEMP_DIR / "list.txt"
        with open(concat_txt, "w") as f:
            for c in image_clips: f.write(f"file '{c.name}'\n")
        joined_v = TEMP_DIR / "joined.mp4"
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(joined_v)], check=True, capture_output=True)

        ass_p = TEMP_DIR / "subtitles.ass"
        create_ass(words_data, ass_p)
        final_v = OUTPUT_DIR / f"{job_id}.mp4"
        
        ass_p_str = str(ass_p).replace('\\', '/')
        
        cmd = ["ffmpeg", "-y", "-i", str(joined_v), "-i", str(a_path)]
        
        def find_sfx(name):
            for ext in [".wav", ".mp3", ".aif", ".aiff"]:
                p = BASE_DIR / "assets" / "sfx" / f"{name}{ext}"
                if p.exists(): return p
            return None

        has_bg = ASSETS_MUSIC.exists()
        whoosh_p = find_sfx("whoosh")
        impact_p = find_sfx("impact")

        if has_bg: cmd.extend(["-stream_loop", "-1", "-i", str(ASSETS_MUSIC)])
        if whoosh_p: cmd.extend(["-i", str(whoosh_p)])
        if impact_p: cmd.extend(["-i", str(impact_p)])

        # Color Grading más suave
        f_v = f"[0:v]eq=contrast=1.03:saturation=1.03,vignette=PI/10,subtitles='{ass_p_str}'[v]"
        
        a_filters = []
        mix_inputs = []
        
        curr_idx = 2
        if has_bg:
            a_filters.append("[1:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=1.5[voice_mix]")
            mix_inputs.append("[voice_mix]")
            a_filters.append(f"[{curr_idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=0.15[music]")
            mix_inputs.append("[music]")
            curr_idx += 1
        else:
            a_filters.append("[1:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=1.5[voice_mix]")
            mix_inputs.append("[voice_mix]")
            
        if whoosh_p and num_scenes > 1:
            num_transitions = num_scenes - 1
            if num_transitions > 1:
                splits = "".join([f"[w_s{i}]" for i in range(num_transitions)])
                split_filter = f",asplit={num_transitions}{splits}"
            else:
                split_filter = "[w_s0]"
                
            a_filters.append(f"[{curr_idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=start=0.15,asetpts=PTS-STARTPTS,volume=0.5{split_filter}")
            
            whoosh_delays = []
            trans_time = 0
            for i in range(num_transitions):
                trans_time += durations[i]
                delay_ms = max(0, int(trans_time * 1000) - 200)
                a_filters.append(f"[w_s{i}]adelay={delay_ms}|{delay_ms}[wd{i}]")
                whoosh_delays.append(f"[wd{i}]")
                
            if num_transitions > 1:
                a_filters.append(f"{''.join(whoosh_delays)}amix=inputs={num_transitions}:duration=longest:normalize=0[whooshes]")
                mix_inputs.append("[whooshes]")
            else:
                mix_inputs.append(whoosh_delays[0])
            curr_idx += 1
            
        if impact_p:
            a_filters.append(f"[{curr_idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=start=0.05,asetpts=PTS-STARTPTS,volume=0.8,adelay=0|0[impact]")
            mix_inputs.append("[impact]")
            curr_idx += 1

        if len(mix_inputs) > 1:
            f_a = f"{';'.join(a_filters)};{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0[a]"
        else:
            f_a = f"{';'.join(a_filters)};{mix_inputs[0]}anull[a]"

        cmd.extend(["-filter_complex", f"{f_v};{f_a}", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "ultrafast", "-t", str(total_dur), str(final_v)])
        subprocess.run(cmd, check=True, capture_output=True)

        shutil.move(str(proc_path), str(COMPLETED_DIR / proc_path.name))
        logger.info(f"✅ ÉXITO PROD: {final_v.name}")
    except subprocess.CalledProcessError as e:
        err_msg = e.stderr.decode('utf-8', errors='ignore') if e.stderr else str(e)
        logger.error(f"❌ FALLO FFMPEG en {job_id}:\n{err_msg}")
        if proc_path.exists(): shutil.move(str(proc_path), str(FAILED_DIR / proc_path.name))
    except Exception as e:
        logger.exception(f"❌ FALLO GENERAL en {job_id}: {e}")
        if proc_path.exists(): shutil.move(str(proc_path), str(FAILED_DIR / proc_path.name))