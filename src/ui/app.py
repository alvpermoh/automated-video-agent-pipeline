import streamlit as st
import json
import os
from datetime import datetime
import shutil
from pathlib import Path
from dotenv import load_dotenv
from src.uploader.auth import get_youtube_client

# Load environment variables
load_dotenv()

# Paths
CUARENTENA_DIR = "data/output/cuarentena"
APROBADOS_DIR = "data/output/aprobados"
UPLOAD_HISTORY_PATH = "data/upload_history.json"
JOBS_COMPLETED_DIR = "data/jobs/completed"
CREDS_PATH = "claves/youtube_creds.json"
TOKEN_PATH = "data/youtube_token.json"

st.set_page_config(page_title="Director Cuántico v2.2 - Panel de Control", layout="wide", page_icon="🌌")

def load_upload_history():
    if os.path.exists(UPLOAD_HISTORY_PATH):
        try:
            with open(UPLOAD_HISTORY_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []

def save_to_history_manual(job_id, title):
    history = load_upload_history()
    # Evitar duplicados
    if any(h.get('job_id') == job_id for h in history):
        return
    
    history.append({
        "job_id": job_id,
        "video_id": "PENDING",
        "title": title,
        "timestamp": datetime.now().isoformat(),
        "url": "#",
        "status": "Aprobado - En cola de subida"
    })
    with open(UPLOAD_HISTORY_PATH, 'w', encoding='utf-8') as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

def get_channel_stats():
    try:
        youtube = get_youtube_client(CREDS_PATH, TOKEN_PATH)
        request = youtube.channels().list(part="statistics,snippet", mine=True)
        response = request.execute()
        if response['items']:
            item = response['items'][0]
            return {
                "title": item['snippet']['title'],
                "subs": item['statistics']['subscriberCount'],
                "views": item['statistics']['viewCount'],
                "videos": item['statistics']['videoCount'],
                "thumbnail": item['snippet']['thumbnails']['default']['url']
            }
    except Exception as e:
        st.error(f"Error conectando con YouTube: {e}")
    return None

st.title("🌌 Consultas Cuánticas - Intelligence Dashboard")

st.sidebar.title("Menú")
choice = st.sidebar.radio("Ir a:", ["📈 Estadísticas de Canal", "📥 Revisión (Cuarentena)", "📋 Historial de Subidas"])

if choice == "📈 Estadísticas de Canal":
    st.header("Estadísticas en Tiempo Real")
    with st.spinner("Sincronizando con YouTube..."):
        stats = get_channel_stats()
    if stats:
        col1, col2, col3, col4 = st.columns([1, 1, 1, 1])
        with col1:
            st.image(stats['thumbnail'], width=100)
            st.subheader(stats['title'])
        with col2: st.metric("Suscriptores", stats['subs'])
        with col3: st.metric("Vistas Totales", stats['views'])
        with col4: st.metric("Videos Públicos", stats['videos'])
        st.divider()
        st.info("Sistema v2.2 Operativo. Retención Pro Activada.")
    else:
        st.warning("No se pudo obtener información. Verifica la conexión.")

elif choice == "📥 Revisión (Cuarentena)":
    st.header("🔍 Control de Calidad")
    video_files = [f for f in os.listdir(CUARENTENA_DIR) if f.endswith(".mp4")]
    if not video_files:
        st.info("No hay videos pendientes.")
    else:
        for video_file in video_files:
            video_path = os.path.join(CUARENTENA_DIR, video_file)
            job_id = Path(video_file).stem
            st.divider()
            col_v, col_a = st.columns([1.5, 2]) # AJUSTE: Video más pequeño (col_v es 1.5 de 3.5 total)
            with col_v:
                st.subheader(f"🎬 {video_file}")
                st.video(video_path)
            with col_a:
                st.write("**Opciones de Director:**")
                if st.button("✅ Aprobar para Subida", key=f"app_{video_file}"):
                    # Obtener título del JSON original si existe
                    job_json = os.path.join(JOBS_COMPLETED_DIR, f"{job_id}.json")
                    title = job_id
                    if os.path.exists(job_json):
                        with open(job_json, 'r') as f: title = json.load(f).get('topic', job_id)
                    
                    save_to_history_manual(job_id, title)
                    shutil.move(video_path, os.path.join(APROBADOS_DIR, video_file))
                    
                    st.success("✅ Aprobado. El bot de subida lo procesará en breve.")
                    
                    st.rerun()
                if st.button("❌ Rechazar y Borrar", key=f"rej_{video_file}"):
                    os.remove(video_path)
                    st.warning("Eliminado.")
                    st.rerun()

elif choice == "📋 Historial de Subidas":
    st.header("Archivo de Publicaciones")
    history = load_upload_history()
    if not history:
        st.info("No hay registros.")
    else:
        for item in reversed(history):
            with st.expander(f"🎬 {item.get('title')} - {item.get('timestamp')[:10]}"):
                c1, c2 = st.columns([2, 1])
                with c1:
                    st.write(f"**Estado:** {item.get('status', 'Subido')}")
                    if item.get('video_id') != "PENDING":
                        st.write(f"**URL:** [Ver en YouTube]({item.get('url')})")
                with c2:
                    if item.get('video_id') != "PENDING":
                        st.image(f"https://img.youtube.com/vi/{item.get('video_id')}/hqdefault.jpg")

st.sidebar.markdown("---")
st.sidebar.write("**Modo:** Director Cuántico v2.2")
