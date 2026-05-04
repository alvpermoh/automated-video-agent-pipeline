import os
import json
import subprocess
import shutil
import re
import logging
from pathlib import Path

# Rutas relativas para que funcione al hacer doble clic
BASE_DIR = Path(__file__).resolve().parent.parent.parent
COMPLETED_DIR = BASE_DIR / "data" / "jobs" / "completed"
PENDING_DIR = BASE_DIR / "data" / "jobs" / "pending"
AGENTS_MD = BASE_DIR / "Agents.MD"
LOGS_DIR = BASE_DIR / "data" / "logs"

# Configuración del Logger profesional
LOGS_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=LOGS_DIR / "generator.log",
    level=logging.INFO,
    format='%(asctime)s - [CLI] - %(levelname)s - %(message)s',
    encoding='utf-8'
)
logger = logging.getLogger(__name__)

def get_used_topics():
    """Lee los JSON completados para no repetir temas."""
    topics = []
    if COMPLETED_DIR.exists():
        for file in COMPLETED_DIR.glob("*.json"):
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if "topic" in data:
                        topics.append(data["topic"])
            except:
                pass
    logger.info(f"Se han leído {len(topics)} temas previos del historial.")
    return topics

def run_gemini(prompt):
    """Ejecuta el comando gemini localmente y devuelve la respuesta."""
    try:
        logger.info(f"Llamando a Gemini CLI... (Prompt de {len(prompt)} caracteres)")
        
        # Encontramos la ruta real de Gemini para no depender de la consola de Windows
        gemini_path = shutil.which('gemini') or 'gemini'
        auto_yes = "y\n" * 10
        
        print("\n" + "="*50)
        print("🐛 [DEBUG] EJECUTANDO COMANDO GEMINI:")
        print(f"Ruta ejecutable: {gemini_path}")
        print(f"Prompt a enviar:\n{prompt}\n")
        
        # CONFIGURACIÓN DEL COMANDO: 
        # Si tu CLI de NPM requiere un subcomando (ej: gemini generate "prompt"), añádelo a esta lista.
        comando = [gemini_path, prompt]
        
        # shell=False evita que Windows interprete los símbolos '>' de tu Agents.MD como comandos
        result = subprocess.run(comando, capture_output=True, text=True, shell=False, encoding='utf-8', timeout=120, input=auto_yes)
        
        print("🐛 [DEBUG] RESPUESTA CRUDA DE LA CONSOLA (STDOUT):")
        print(result.stdout)
        if result.stderr:
            print("🐛 [DEBUG] ERRORES DE LA CONSOLA (STDERR):")
            print(result.stderr)
        print("="*50 + "\n")

        if result.returncode != 0:
            logger.error(f"Gemini devolvió un error de consola: {result.stderr}")
            print(f"\n❌ Error de Gemini CLI:\n{result.stderr}")
            return None
        logger.info("Respuesta de Gemini recibida con éxito.")
        
        # Limpiar posibles mensajes técnicos del CLI como "MCP issues detected..."
        salida = result.stdout.strip()
        if "MCP issues detected" in salida:
            salida = re.sub(r'MCP issues detected[^\n]*\n?', '', salida).strip()
        return salida
    except subprocess.TimeoutExpired:
        logger.error("Timeout: Gemini CLI se quedó colgado (probablemente pidiendo autorización).")
        print("\n❌ Error: Gemini tardó más de 2 minutos y fue interrumpido. ¿Se quedó pidiendo autorización [Y/n] en segundo plano?")
        return None
    except Exception as e:
        logger.exception("Fallo fatal al intentar ejecutar Gemini CLI.")
        print(f"\n❌ Error ejecutando Gemini CLI: {e}")
        return None

def clean_json(text):
    """Limpia la respuesta de Gemini eliminando marcas de código Markdown."""
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    
    if text.endswith("```"):
        text = text[:-3]
        
    return text.strip()

def main():
    logger.info("=== INICIANDO SESIÓN DEL GENERADOR CLI ===")
    
    print("=================================================")
    print("🌌 DIRECTOR CUÁNTICO - GENERADOR DE IDEAS CLI 🌌")
    print("=================================================\n")
    
    PENDING_DIR.mkdir(parents=True, exist_ok=True)
    
    # 1. Obtener temas previos
    used_topics = get_used_topics()
    used_text = ", ".join(used_topics) if used_topics else "Ninguno todavía."
    
    # 2. Leer la "Biblia" (Agents.MD) para dar contexto desde el principio
    agents_context = ""
    if AGENTS_MD.exists():
        with open(AGENTS_MD, 'r', encoding='utf-8') as f:
            agents_context = f.read()
            logger.info("Archivo Agents.MD cargado correctamente como contexto base.")

    print("🧠 Leyendo las directrices del canal y proponiendo nuevas ideas...")
    prompt_ideas = f"""Eres un creador de contenido experto operando bajo estas directrices:
---
{agents_context}
---

HISTORIAL DE TEMAS (Estrictamente prohibido repetir): {used_text}

TAREA OBLIGATORIA:
Ignora cualquier instrucción previa de resumir. Tu ÚNICO objetivo es generar 4 ideas para nuevos videos virales que cumplan con la temática de las directrices.
Para cada idea, usa estrictamente el formato: 'NUMERO. TÍTULO: Breve explicación de 2 o 3 líneas sobre el concepto'.
ESTRICTAMENTE PROHIBIDO: NO escribas nada más. NO saludes, NO confirmes que has entendido, NO resumas la guía. Devuelve ÚNICAMENTE la lista numerada del 1 al 4."""
    
    ideas_raw = run_gemini(prompt_ideas)
    if not ideas_raw:
        logger.warning("No se recibieron ideas de Gemini. Abortando.")
        return
        
    print("\n💡 IDEAS PROPUESTAS:")
    print(ideas_raw)
    print("-" * 50)
    
    # 2. Selección del usuario
    eleccion = input("👉 Elige un número (1-4) o 'q' para salir: ").strip()
    if eleccion.lower() == 'q':
        logger.info("Usuario canceló la operación ('q').")
        return
        
    # Extraer la idea elegida
    tema_elegido = "Nuevo Tema"
    for linea in ideas_raw.split('\n'):
        if linea.startswith(f"{eleccion}."):
            tema_elegido = linea.split('.', 1)[1].strip()
            break
            
    logger.info(f"Usuario seleccionó la opción {eleccion}: '{tema_elegido}'")
            
    print(f"\n🚀 Investigando a nivel experto el tema: '{tema_elegido}'...")
    print("⏳ Esto puede tardar unos 10-20 segundos...")
    
    prompt_investigacion = f"""Lee detenidamente el marco estratégico de mi canal:
{agents_context}

Tema elegido: '{tema_elegido}'.
Actúa como un investigador experto en el nicho de este canal. Investiga este tema a nivel académico usando exclusivamente tu conocimiento interno (ESTRICTAMENTE PROHIBIDO usar herramientas externas o web).
Dame un resumen estructurado (máximo 3 párrafos) de los datos, teorías y conceptos reales que usarías para un guion hiper-realista, intrigante pero fácil de entender, respetando nuestro tono. NO generes el guion ni JSON todavía, solo los puntos clave."""

    investigacion_raw = run_gemini(prompt_investigacion)
    if not investigacion_raw:
        logger.error("No se recibió investigación de Gemini.")
        return

    print("\n🔬 RESULTADO DE LA INVESTIGACIÓN:")
    print(investigacion_raw)
    print("-" * 50)
    
    continuar = input("👉 Presiona ENTER para generar el guion con esta información, o escribe 'q' para salir: ").strip()
    if continuar.lower() == 'q':
        logger.info("Usuario canceló después de ver la investigación.")
        return
        
    print("\n🎬 Escribiendo guion y empaquetando en JSON...")
    print("⏳ Esto puede tardar otros 20-30 segundos...")
    
    # 4. Generar el JSON
    prompt_json = f"""Lee las siguientes reglas de operación del canal:
{agents_context}

Tema elegido: '{tema_elegido}'.
Investigación base para el guion:
{investigacion_raw}

Basándote ESTRICTAMENTE en esa investigación, genera un guion completo y preciso.
El tono debe ser hiper-realista, urgente y científicamente plausible.
Devuelve ÚNICAMENTE un archivo JSON válido con esta estructura exacta, sin texto extra fuera del JSON:
{{
  "topic": "Título corto",
  "script": "Texto completo para el narrador",
  "scenes": [
    {{"prompt": "Descripción de la imagen siguiendo las directrices high-glow...", "text": "Fragmento del guion"}}
  ],
  "pinned_comment": "Pregunta polarizante"
}}"""

    json_raw = run_gemini(prompt_json)
    if not json_raw:
        logger.error("No se recibió respuesta JSON de Gemini.")
        return
        
    json_clean = clean_json(json_raw)
    logger.info("Intentando parsear y guardar el JSON limpiado...")
    
    # 5. Guardar en Pending
    try:
        data = json.loads(json_clean)
        filename = re.sub(r'[^a-z0-9]+', '-', data.get('topic', 'nuevo-video').lower()).strip('-')
        filepath = PENDING_DIR / f"{filename}.json"
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
            
        logger.info(f"✅ Guion guardado con éxito en: {filepath}")
        print(f"\n✅ ¡ÉXITO! Guion generado y guardado en: {filepath.name}")
        print("🤖 El Enrutador lo detectará automáticamente y comenzará el renderizado.")
        
    except json.JSONDecodeError:
        logger.error(f"Fallo al decodificar el JSON. Respuesta cruda:\n{json_raw}")
        print("\n❌ Error: Gemini no devolvió un JSON válido. Respuesta cruda:")
        print(json_raw)
        
    input("\nPresiona ENTER para cerrar esta ventana...")

if __name__ == "__main__":
    main()