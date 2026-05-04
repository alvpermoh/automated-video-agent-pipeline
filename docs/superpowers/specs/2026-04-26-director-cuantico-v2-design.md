# Especificación Técnica: Director Cuántico v2.0

**Estado:** Aprobado / En Diseño
**Fecha:** 2026-04-26
**Autor:** Gemini CLI (Director Creativo)

## 1. Visión General
Transformación del pipeline de creación de Shorts de un sistema "pull" (donde el contenedor pide contenido) a un sistema "agentic push" (donde el Gemini CLI dirige la producción). El objetivo es maximizar la calidad narrativa, la consistencia visual y la automatización del renderizado.

## 2. Componentes del Sistema

### 2.1 Cerebro: Comando `/short` (Gemini CLI)
Comando personalizado que gestiona la pre-producción total:
- **Investigación**: Búsqueda activa de tendencias en futurología y paradojas.
- **Propuesta**: Sistema de selección de 3 temas con el usuario.
- **Generación**: Creación de un JSON de producción estricto.
- **Memoria**: Registro en `data/history.json` para evitar repeticiones.
- **Control de Infraestructura**: Gestión automática de `docker-compose`.

### 2.2 Estudio de Producción: Engine (Docker)
Versión simplificada de `src/engine/processor.py`:
- **Entrada**: JSON generado por el Agente.
- **Audio**: TTS de Google Cloud (Wavenet).
- **Imágenes**: Generación vía Vertex AI Imagen 3 usando prompts ultra-descriptivos provistos en el JSON.
- **Ensamblaje**: FFmpeg con configuración de subtítulos de alta precisión.

## 3. Especificaciones Visuales y de Audio

### 3.1 Subtítulos "Invisible Box" (Formato ASS)
Para evitar desbordamientos y mantener una estética limpia:
- **Márgenes Laterales**: 250px (fuerza saltos de línea para mantener el texto centrado y estrecho).
- **Tamaño de Fuente**: 38-40 (Miniatura).
- **Alineación**: Centro-Inferior (Alignment=2).
- **Margen Vertical**: 40-50px desde el borde inferior.
- **Estilo**: Texto blanco, sin caja de fondo, borde negro ultra-fino (Outline=1).

### 3.2 Coherencia Visual
- Estilo obligatorio en prompts: "Cinematic sci-fi, 8k, hyper-realistic, consistent lighting, anamorphic lens".
- Paleta de colores definida por el Agente según el tema.

## 4. Estructura de Datos

### 4.1 Production JSON (`data/jobs/pending/`)
```json
{
  "job_id": "id-unico",
  "topic": "La Paradoja de Fermi",
  "script": "Texto optimizado para lectura fluida...",
  "scenes": [
    {
      "prompt": "Descripción detallada para Vertex AI...",
      "duration_weight": 0.2
    }
  ],
  "audio_config": { "speaking_rate": 1.1, "pitch": 0.0 }
}
```

### 4.2 Historial (`data/history.json`)
```json
[
  { "id": "uuid", "topic": "Tema", "date": "2026-04-26" }
]
```

## 5. Estrategia de Implementación
1. **Fase 1**: Creación de `AGENTS.md` con las reglas de estilo.
2. **Fase 2**: Refactorización de `processor.py` para eliminar la dependencia de Gemini (ahora es pasivo).
3. **Fase 3**: Implementación de la lógica de subtítulos ASS en el comando FFmpeg.
4. **Fase 4**: Creación del comando `/short` y el sistema de memoria.
