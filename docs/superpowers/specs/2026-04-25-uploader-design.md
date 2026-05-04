# Especificación de Diseño: YouTube Uploader Daemon

**Fecha:** 2026-04-25
**Estado:** Propuesto
**Contexto:** Proyecto "Consultas Cuánticas" - Task 5

## 1. Visión General
El Uploader Daemon es un servicio en segundo plano que detecta videos aprobados en la carpeta de salida y los publica automáticamente en YouTube como "Shorts", utilizando IA para optimizar los metadatos.

## 2. Arquitectura y Componentes

### A. Monitor de Archivos (Watchdog)
- Utiliza la librería `watchdog` para observar `data/output/aprobados/`.
- Filtra eventos de creación de archivos con extensión `.mp4`.
- Implementa un pequeño retardo (debounce) para asegurar que el archivo se haya terminado de escribir.

### B. Generador de Metadatos (Gemini 1.5 Pro)
- Extrae el `job_id` del nombre del archivo (ej: `uuid.mp4`).
- Recupera el contexto del video desde `data/jobs/completed/{job_id}.json`.
- Envía un prompt a Gemini para generar:
  - **Título:** Atractivo, < 60 caracteres, incluyendo #Shorts.
  - **Descripción:** Resumen cautivador con palabras clave.
  - **Tags:** Lista de etiquetas relevantes.

### C. Publicador de YouTube
- **Autenticación:**
  - Carga credenciales desde `/app/claves/youtube_creds.json`.
  - Persiste el token de acceso en `data/youtube_token.json`.
  - Implementa flujo de autenticación local si el token no existe (mostrando URL para el usuario en los logs).
- **Upload:**
  - Utiliza `youtube.videos().insert`.
  - Configura el video como "público" y categoría "Ciencia y Tecnología" (ID 28).
  - Sube el archivo binario.

### D. Gestión de Archivos
- Tras una subida exitosa, el video se mueve de `data/output/aprobados/` a `data/archive/`.
- En caso de error, se reintenta (con backoff) o se notifica en los logs.

## 3. Consideraciones Técnicas
- **Docker:** Imagen basada en `python:3.11-slim`.
- **Dependencias:** `google-api-python-client`, `google-auth-oauthlib`, `watchdog`, `google-generativeai`.
- **Volúmenes:** Acceso a `data` y `claves`.

## 4. Plan de Verificación
- Mockeo de la API de YouTube para pruebas iniciales.
- Verificación de la lectura de JSON de jobs.
- Verificación del flujo de movimiento de archivos.
