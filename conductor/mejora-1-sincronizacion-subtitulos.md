# Mejora 1: Sincronización de Subtítulos y Modo Test Gratuito

**Objetivo:** Solucionar el desfase de palabras en los subtítulos y añadir soporte para TTS gratuito (`edge-tts`) en el modo de pruebas para no gastar cuota de Google Cloud.

## Contexto y Causa del Error
El desfase ocurre porque el modelo LLM a veces omite palabras de las escenas (campo `text` de `scenes`) que sí están presentes en el `script` completo. Como el TTS lee el `script` pero los subtítulos calculan los tiempos basándose en los caracteres de las escenas, las palabras "extra" en el audio rompen la sincronización de los subtítulos.

## Cambios Propuestos

### 1. Fix de Sincronización en `src/engine/processor.py`
Modificar la lógica de generación del audio para que use **estrictamente** la suma de los textos de las escenas (`all_text`) en lugar del campo `script`. Esto garantiza una paridad del 100% entre lo que se escucha y lo que se subtitula.

### 2. Edge-TTS para el Modo Test (`test-*`)
Añadir una bifurcación en la lógica de TTS en `src/engine/processor.py`:
- Si el job **no** empieza por `test-`: Usa Google Cloud TTS (Wavenet) como siempre.
- Si el job **sí** empieza por `test-`: Usa el CLI de `edge-tts` (librería gratuita de Microsoft) para generar el archivo `audio.mp3` sin consumir cuota de Google.

### 3. Dependencias
Asegurar que `edge-tts` esté instalado o añadirlo a `requirements-common.txt` si es necesario.

## Pasos de Implementación

- [ ] **Paso 1: Modificar `processor.py` para usar `all_text` en lugar de `script`**
  - Identificar la variable `all_text` (ya existe en la función `create_srt`, pero debe estar disponible en la generación del TTS).
  - Cambiar el input del TTS para que reciba `all_text` en lugar de `script`.

- [ ] **Paso 2: Implementar fallback a `edge-tts` en `processor.py`**
  - Añadir lógica condicional: `if is_test:`
  - Ejecutar un subproceso con `edge-tts`: `subprocess.run(["edge-tts", "--voice", "es-ES-AlvaroNeural", "--text", all_text, "--write-media", str(a_path)])`

- [ ] **Paso 3: Verificación con un Job de Prueba**
  - Crear un job `data/jobs/pending/test-sync.json` con un guion que tenga diferencias intencionadas entre `script` y `scenes`.
  - Procesar el video y validar que:
    1. Usa una voz de Edge-TTS en lugar de Wavenet.
    2. Los subtítulos están 100% sincronizados porque el audio ignoró el campo `script` y leyó directamente las escenas.
