# Plan de Implementación: Mejoras de Retención y Programación de YouTube

## Objective
Acelerar el ritmo de los videos (velocidad y cantidad de escenas), simplificar la narrativa (metáforas directas) y automatizar un límite de 2 subidas diarias usando la función nativa de programación (`publishAt`) de la API de YouTube.

## Key Files & Context
- `AGENTS.md`: Biblia creativa que define el tono, escenas y velocidad.
- `src/engine/processor.py`: Motor de generación (donde está configurado el `speaking_rate`).
- `src/uploader/bot.py`: Bot de subida que se actualizará para enviar los videos como programados.
- `data/upload_history.json`: Historial para llevar la cuenta de los videos programados por día.

## Implementation Steps
### 1. Aceleración Inteligente y Fragmentación Visual
- Modificar `AGENTS.md`:
  - Cambiar `speaking_rate=0.95` a `speaking_rate=1.1`.
  - Cambiar "6 Escenas" a "8 a 10 Escenas".
  - Añadir la instrucción de "Metáfora de Impacto": iniciar siempre con una pregunta directa y reducir la complejidad teórica.
- Modificar `src/engine/processor.py`: Asegurar que el `speaking_rate` esté alineado en `1.1` (o parametrizarlo si es necesario para que cumpla con el nuevo estándar).

### 2. Programación Nativa de YouTube
- Modificar `src/uploader/bot.py`:
  - Al detectar un nuevo video, leer `data/upload_history.json` para encontrar los videos ya programados.
  - Calcular el próximo "hueco" disponible:
    - Solo se permiten horarios entre las 18:00 y las 21:00 (ej. 18:00 para el primer video del día, 21:00 para el segundo).
    - Máximo 2 videos por día calendario.
    - Si el día actual ya tiene 2 videos programados, buscar el siguiente día con huecos libres.
  - Ajustar el cuerpo de la petición (body) de la API de YouTube:
    - Establecer `status.privacyStatus` a `private`.
    - Establecer `status.publishAt` con la fecha y hora en formato ISO 8601 calculada.
  - Actualizar `data/upload_history.json` guardando el campo `publishAt` para tener registro de los huecos ocupados.

## Verification & Testing
- Crear un *job* simulado y ejecutar el proceso de subida en un entorno de pruebas.
- Verificar en `upload_history.json` que el algoritmo asigne correctamente el horario de las 18:00 o 21:00, y pase al día siguiente al superar el límite de 2.
- Confirmar mediante logs o la interfaz de YouTube Studio que el video entra en estado "Programado" en lugar de "Público".