# Director Cuántico v2.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementar un sistema de producción de Shorts donde el Agente CLI dirige la creación (guion, prompts) y el motor de Docker renderiza de forma pasiva con subtítulos de alta precisión.

**Architecture:** Inversión de control. Se crea un script `director.py` para la pre-producción (agente) y se simplifica `processor.py` para que solo procese JSONs pre-generados. Se utiliza el formato ASS para subtítulos "mini" contenidos en una caja invisible.

**Tech Stack:** Python 3.11, FFmpeg (filtros ASS), Vertex AI Imagen 3, Google Cloud TTS.

---

### Task 1: Estándares y Memoria

**Files:**
- Create: `AGENTS.md`
- Create: `data/history.json`

- [ ] **Step 1: Crear la "Biblia Creativa" (AGENTS.md)**
Definir las reglas de tono, estilo visual y prohibiciones narrativas.
- [ ] **Step 2: Inicializar el historial de videos**
Crear `data/history.json` con una lista vacía `[]`.
- [ ] **Step 3: Commit**
```bash
git add AGENTS.md data/history.json
git commit -m "docs: add creative bible and initialize history"
```

---

### Task 2: Motor de Renderizado Pasivo (Engine Refactor)

**Files:**
- Modify: `src/engine/processor.py`

- [ ] **Step 1: Eliminar llamadas a Gemini en processor.py**
Quitar las funciones `generate_with_retry` y la lógica de generación de guion dentro de `process_job`.
- [ ] **Step 2: Actualizar la carga de datos del Job**
Asegurar que el motor lea el `script` y los `prompts` directamente del JSON sin intentar generarlos.
- [ ] **Step 3: Implementar Subtítulos de Precisión (ASS)**
Cambiar el filtro de subtítulos de FFmpeg para usar márgenes laterales de 250px y fuente de 38px.
- [ ] **Step 4: Commit**
```bash
git add src/engine/processor.py
git commit -m "feat: refactor engine to passive mode with ASS subtitles"
```

---

### Task 3: Script de Gestión del Director

**Files:**
- Create: `src/engine/director.py`

- [ ] **Step 1: Implementar lógica de Scouting**
Script que busca tendencias y propone temas basados en `AGENTS.md`.
- [ ] **Step 2: Implementar Generador de Producción**
Lógica que toma un tema, genera el JSON completo con guion optimizado y prompts de Vertex, y lo guarda en `data/jobs/pending/`.
- [ ] **Step 3: Implementar integración con Docker**
Función que levanta el contenedor de engine si no está activo.
- [ ] **Step 4: Commit**
```bash
git add src/engine/director.py
git commit -m "feat: add director script for pre-production management"
```

---

### Task 4: Verificación y Pruebas de Calidad

**Files:**
- Create: `src/engine/verify_subtitles.py`

- [ ] **Step 1: Crear script de prueba de renderizado**
Generar un video de 5 segundos con texto largo para verificar que los subtítulos no se salgan del centro.
- [ ] **Step 2: Validar el flujo de memoria**
Confirmar que tras generar un video, este se registra en `history.json`.
- [ ] **Step 3: Prueba final de integración**
Ejecutar el flujo completo: Scouting -> Selección -> Renderizado.
- [ ] **Step 4: Commit**
```bash
git add src/engine/verify_subtitles.py
git commit -m "test: add subtitle verification and final integration test"
```
