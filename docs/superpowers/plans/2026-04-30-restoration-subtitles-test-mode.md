# Restauración de Procesador y Modo Test

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restaurar el estilo de subtítulos "cuadrados" opacos con 3 palabras y resaltado dinámico, e implementar un modo de prueba que use imágenes dummy para ahorrar créditos de IA.

**Architecture:** Modificación de `src/engine/processor.py` para cambiar la lógica de generación de SRT, el estilo ASS de FFmpeg y la lógica de obtención de imágenes condicionada por el nombre del job.

**Tech Stack:** Python, FFmpeg, Python-dotenv.

---

### Task 1: Refactor de Subtítulos (Estilo y Lógica)

**Files:**
- Modify: `src/engine/processor.py`

- [ ] **Step 1: Ampliar lista de palabras clave para resaltado dinámico**

Actualizar `POWER_WORDS` para incluir más variedad y asegurar que el video se sienta "vivo".

```python
# En create_srt
POWER_WORDS = [
    "ANIQUILA", "SOLOS", "SILENCIO", "RUINAS", "PARADOJA", "CUÁNTICO", "EXTINCIÓN", "VACÍO",
    "MISTERIO", "TERROR", "UNIVERSO", "FIN", "MUERTE", "VIDA", "SECRETO", "MENTIRA", "VERDAD",
    "PELIGRO", "ADVERTENCIA", "FUTURO", "PASADO", "TIEMPO", "ESPACIO", "AGUJERO", "NEGRO",
    "ESTRELLA", "GALAXIA", "SISTEMA", "SOLAR", "PLANETA", "HUMANO", "IA", "ROBOT", "MÁQUINA",
    "CONCIENCIA", "ALMA", "DESTINO", "APOCALIPSIS", "GÉNESIS", "BIG", "BANG", "COLAPSO",
    "SIMULACIÓN", "REALIDAD", "ILUSIÓN", "CÓDIGO", "MATRIX", "DIOS", "CIENCIA", "TECNOLOGÍA",
    "NUNCA", "SIEMPRE", "AHORA", "MUNDO", "TIERRA", "MARTE", "ESPACIAL", "CÓSMICO", "ETERNO",
    "GRAN", "FILTRO", "FERMI", "DYSON", "KARDASHEV"
]
```

- [ ] **Step 2: Cambiar agrupación a 3 palabras**

```python
# Cambiar en create_srt:
groups = [words_raw[j:j + 3] for j in range(0, len(words_raw), 3)]
```

- [ ] **Step 3: Ajustar estilo ASS para "Caja Opaca" y tamaño moderado**

```python
# En process_job, cambiar ass_style:
# FontSize=16 (moderado), BorderStyle=3 (fondo), Outline=0 (sin borde extra), Shadow=0
# BackColour=&H00000000 (Fondo Negro Totalmente Opaco - AA=00 en formato AABBGGRR)
ass_style = "FontSize=16,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H00000000,BorderStyle=3,Outline=0,Shadow=0,Alignment=2,MarginV=60"
```

### Task 2: Implementar Modo Test (Dummy Images)

**Files:**
- Modify: `src/engine/processor.py`

- [ ] **Step 1: Detectar prefijo 'test-' en el Job ID**

```python
# Al inicio de process_job
is_test = job_id.startswith("test-")
```

- [ ] **Step 2: Modificar lógica de generación de imágenes para usar placeholders si is_test es True**

```python
# En el bucle de escenas:
if is_test:
    if not img_p.exists():
        logger.info(f"   [MODO TEST] Generando placeholder para escena {i}...")
        txt = s['prompt'][:30].replace("'", "")
        cmd_img = [
            "ffmpeg", "-y", "-f", "lavfi", 
            "-i", f"color=c=blue:s=1080x1920:d=1", 
            "-vf", f"drawtext=text='TEST {i}\n{txt}':fontcolor=white:fontsize=40:x=(w-text_w)/2:y=(h-text_h)/2",
            "-vframes", "1", str(img_p)
        ]
        subprocess.run(cmd_img, capture_output=True)
else:
    if not img_p.exists() or img_p.stat().st_size < 1000:
        generate_scene_image_blindado(img_model, s['prompt'], img_p, i)
```

### Task 3: Verificación con Job de Prueba

- [ ] **Step 1: Crear un archivo de job de prueba**

Crear `data/jobs/pending/test-verificacion.json` con un guion corto.

- [ ] **Step 2: Ejecutar el procesador (o esperar a que lo detecte)**

Verificar que genera imágenes azules y que los subtítulos tienen el fondo negro opaco y grupos de 3 palabras.

- [ ] **Step 3: Validar visualmente el video resultante**

Comprobar que `data/output/cuarentena/test-verificacion.mp4` cumple con los requisitos.
