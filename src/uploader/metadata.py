import os
import json
import logging

def generate_metadata(job_id, jobs_dir):
    """
    Lee los metadatos SEO directamente del archivo JSON del job generado por el Director.
    """
    job_path = os.path.join(jobs_dir, f"{job_id}.json")
    
    if os.path.exists(job_path):
        try:
            with open(job_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Extraemos los metadatos que el Agente Director ya optimizó
            return {
                "title": data.get('youtube_title', f"{data.get('topic')} #Shorts"),
                "description": data.get('youtube_description', "Episodio de Consultas Cuánticas."),
                "tags": data.get('youtube_tags', ["shorts", "futurologia"]),
                "pinned_comment": data.get('pinned_comment', "")
            }
        except Exception as e:
            logging.error(f"Error leyendo metadatos del job {job_id}: {e}")

    # Fallback si no hay JSON
    return {
        "title": "Consultas Cuánticas #Shorts",
        "description": "Explorando el futuro.",
        "tags": ["shorts", "ciencia"],
        "pinned_comment": ""
    }
