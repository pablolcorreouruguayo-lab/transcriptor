# Transcriptor de Audio Local para Windows
### 100% Offline · Sin instalación · Compatible con entornos corporativos

Herramienta de escritorio para transcribir archivos de audio a texto con la **máxima precisión posible**, identificación automática de hablantes, diccionario personal y exportación a TXT y Markdown.

---

## Compilación del ejecutable portable desde un PC de desarrollo

### Versión de Python recomendada

> **Python 3.11.x (64-bit)** — Obligatorio.
>
> Descarga: https://www.python.org/downloads/release/python-3119/
>
> - ❌ Python 3.7, 3.8, 3.9: incompatibles con PySide6 6.6+
> - ❌ Python 3.13+: aún no soportado por CTranslate2
> - ✅ Python 3.10, 3.11, 3.12: soportados (3.11 es la opción más estable)

> **Nota sobre torch**: Esta aplicación **NO necesita PyTorch**. La inferencia Whisper la ejecuta CTranslate2 de forma nativa. Esto reduce el portable en ~2-3 GB respecto a instalaciones con torch.

---

### Proceso de compilación en 3 pasos

#### Paso 1 — Preparar el entorno de compilación

```cmd
cd C:\ruta\al\proyecto\Transcriptor

:: Crear entorno virtual limpio con Python 3.11
py -3.11 -m venv venv
venv\Scripts\activate

:: Instalar dependencias (sin torch, intencionalmente)
pip install -r requirements.txt
```

#### Paso 2 — Pre-descargar el modelo Whisper (requiere internet, solo una vez)

```cmd
:: Descarga el modelo large-v3 (~3.1 GB) en ./models/
:: El compilador lo incluirá automáticamente en el portable
python download_model.py
```

> **¿Para qué sirve este paso?**
> La app busca primero una carpeta `models/` junto al ejecutable.
> Si la encuentra, trabaja 100% offline. Si no, intenta descargar en el primer uso.
> Para entornos corporativos bloqueados, este paso es **imprescindible**.

#### Paso 3 — Compilar el portable

```cmd
:: FFmpeg opcional pero recomendado: coloca ffmpeg.exe en ./ffmpeg/bin/ffmpeg.exe
:: Descarga desde https://www.gyan.dev/ffmpeg/builds/ (ffmpeg-release-essentials.zip)

:: Compilar
python build_exe.py
```

---

### Estructura generada después de compilar

```
dist/
└── TranscriptorPortable/              ← Esta carpeta completa es el portable
    ├── TranscriptorPortable.exe       ← Doble clic para ejecutar
    ├── _internal/                     ← Runtime Python 3.11 + librerías C++
    │   ├── python311.dll              ← Python embebido (ignora el del sistema)
    │   ├── PySide6/                   ← Qt6 DLLs (interfaz gráfica)
    │   ├── ctranslate2/               ← Motor de inferencia Whisper
    │   ├── onnxruntime/               ← Runtime ONNX
    │   └── ...
    ├── models/                        ← Modelo Whisper pre-descargado
    │   └── large-v3/
    │       ├── model.bin              ← Pesos del modelo (~3.1 GB)
    │       ├── config.json
    │       └── tokenizer.json
    └── ffmpeg/                        ← FFmpeg (si fue detectado al compilar)
        └── bin/
            └── ffmpeg.exe
```

**Tamaño estimado de la carpeta portable:**
- Sin modelo Whisper: ~250 MB
- Con modelo Whisper large-v3: ~3.4 GB
- Con FFmpeg añadido: ~3.5 GB

---

### Traslado al equipo corporativo

1. Copia la carpeta `dist/TranscriptorPortable/` completa a un USB o red.
2. En el equipo corporativo, pégala en tu carpeta de usuario:
   ```
   C:\Users\TuNombre\Documents\TranscriptorPortable\
   ```
3. Abre la carpeta y haz doble clic en **`TranscriptorPortable.exe`**.
4. No requiere instalación, permisos de administrador ni acceso a internet.

---

### Ubicación de datos de la aplicación

La aplicación escribe en rutas de usuario (sin necesidad de permisos de admin):

| Dato | Ruta |
| :--- | :--- |
| Configuración | `%APPDATA%\TranscriptorApp\config.json` |
| Diccionario personal | `%APPDATA%\TranscriptorApp\dictionary.json` |
| Sesiones auto-guardadas | `%APPDATA%\TranscriptorApp\sessions\` |
| Log de la aplicación | `%APPDATA%\TranscriptorApp\app.log` |
| Modelos (si no están junto al exe) | `%APPDATA%\TranscriptorApp\models\` |
| WAV temporal (se borra automáticamente) | `%TEMP%\TranscriptorTemp\` |

---

## Uso básico

1. **Seleccionar o arrastrar** un archivo de audio (`m4a`, `mp3`, `wav`, `ogg`, `flac`, `aac`, `wma`, `opus`, `mp4`).
2. *(Opcional)* Abre **Diccionario Personal** para añadir nombres propios o siglas frecuentes.
3. Haz clic en **Iniciar Transcripción**.
4. Espera. La barra de progreso muestra el porcentaje y el tiempo restante estimado.
5. Revisa el resultado. Usa **Renombrar Hablante...** para etiquetar a los participantes.
6. Exporta con **Copiar al portapapeles**, **Exportar a TXT** o **Exportar a Markdown**.

---

## Riesgos conocidos en entornos corporativos

| Riesgo | Impacto | Solución |
| :--- | :--- | :--- |
| Antivirus bloquea el `.exe` | La app no arranca | Pedir excepción de IT para la carpeta `TranscriptorPortable` |
| Sin internet en el equipo corporativo | No puede descargar modelos | Ejecutar `python download_model.py` en el PC de desarrollo y copiar la carpeta `models/` |
| Sin GPU NVIDIA | Transcripción más lenta | El sistema lo detecta automáticamente y usa CPU INT8. Funciona correctamente |
| Audio en carpeta de red protegida | No puede crear temporales allí | Resuelto: los temporales se crean en `%TEMP%` del usuario |

---

## Características principales

- **Máxima Precisión**: Whisper `large-v3` con CTranslate2 INT8/FP16 (sin torch)
- **Diarización Automática**: Separación de hablantes `[HH:MM:SS] Hablante N`
- **Renombrado Global**: Cambia `Hablante 1` por `Juan Pérez` en toda la transcripción
- **Diccionario Personal**: Nombres propios y siglas para mejorar el reconocimiento
- **Sin límite de duración**: Procesamiento incremental con auto-guardado de sesión
- **Drag & Drop**: Arrastra el archivo directamente sobre la ventana
- **Exportación**: TXT plano y Markdown estructurado
- **100% Offline**: Sin APIs, sin suscripciones, sin telemetría
