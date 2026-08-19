"""
build_exe.py — Empaquetado portable para Windows con PyInstaller.

Genera la carpeta dist/TranscriptorPortable que puede ejecutarse en cualquier
PC con Windows 10/11 sin instalar Python, pip ni dependencias de ningún tipo.
Compatible con entornos corporativos bloqueados (sin permisos de administrador).

Flujo recomendado antes de compilar:
    1. python download_model.py      (descarga el modelo en ./models/)
    2. python build_exe.py           (compila el portable con el modelo incluido)
    3. Copiar dist/TranscriptorPortable/ al equipo de destino

Uso:
    python build_exe.py
"""

import sys
import os
import subprocess
from pathlib import Path


def build_portable_exe():
    print("=" * 72)
    print("  Transcriptor — Compilación de Ejecutable Portable para Windows")
    print("=" * 72)

    base_dir = Path(__file__).resolve().parent
    main_script = base_dir / "src" / "main.py"
    dist_dir = base_dir / "dist" / "TranscriptorPortable"

    if not main_script.exists():
        print(f"[ERROR] No se encontró el script principal: {main_script}")
        sys.exit(1)

    # ------------------------------------------------------------------
    # Archivos y carpetas estáticas a incluir dentro del portable
    # ------------------------------------------------------------------
    add_data = []

    # Carpeta src/ completa (módulos Python de la aplicación)
    add_data.append(f"--add-data={base_dir / 'src'};src")

    # Modelos Whisper pre-descargados (Opción B: portable offline)
    models_dir = base_dir / "models"
    if models_dir.exists() and any(models_dir.iterdir()):
        add_data.append(f"--add-data={models_dir};models")
        model_names = [d.name for d in models_dir.iterdir() if d.is_dir()]
        print(f"  [✓] Modelos Whisper embebidos: {', '.join(model_names)}")
        print(f"      ({sum(f.stat().st_size for f in models_dir.rglob('*') if f.is_file()) / (1024**3):.1f} GB)")
    else:
        print("  [!] AVISO: No se encontró ./models/ con el modelo Whisper.")
        print("      El portable descargará el modelo (~3 GB) en el primer uso.")
        print("      Para portable 100% offline, ejecuta primero: python download_model.py")

    # FFmpeg embebido (si existe dentro del proyecto)
    for ffmpeg_candidate in [
        base_dir / "ffmpeg" / "bin",
        base_dir / "ffmpeg",
    ]:
        ffmpeg_exe = ffmpeg_candidate / "ffmpeg.exe"
        if ffmpeg_exe.exists():
            add_data.append(f"--add-data={ffmpeg_candidate};ffmpeg/bin")
            print(f"  [✓] FFmpeg embebido: {ffmpeg_exe}")
            break
    else:
        print("  [!] AVISO: FFmpeg no encontrado en el proyecto.")
        print("      Descarga de https://www.gyan.dev/ffmpeg/builds/ y coloca")
        print("      ffmpeg.exe en ./ffmpeg/bin/ffmpeg.exe")

    print()

    # ------------------------------------------------------------------
    # Hidden imports: módulos no detectados automáticamente por PyInstaller
    # NOTA: torch y torchaudio han sido ELIMINADOS intencionalmente.
    # La inferencia Whisper la ejecuta CTranslate2 de forma nativa.
    # La detección CUDA usa ctranslate2.get_cuda_device_count().
    # ------------------------------------------------------------------
    hidden_imports = [
        # --- PySide6 / Qt6 ---
        "PySide6",
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "PySide6.QtNetwork",

        # --- faster-whisper y CTranslate2 ---
        "faster_whisper",
        "faster_whisper.transcribe",
        "ctranslate2",

        # --- ONNX Runtime ---
        "onnxruntime",
        "onnxruntime.capi",

        # --- HuggingFace Hub (descarga inicial si no hay modelo embebido) ---
        "huggingface_hub",
        "huggingface_hub.file_download",
        "huggingface_hub.utils",
        "tokenizers",

        # --- Audio ---
        "soundfile",
        "pydub",
        "pydub.audio_segment",

        # --- scikit-learn (submódulos C++ no detectados automáticamente) ---
        "sklearn",
        "sklearn.cluster",
        "sklearn.cluster._agglomerative",
        "sklearn.cluster._k_means_elkan",
        "sklearn.cluster._k_means_lloyd",
        "sklearn.metrics",
        "sklearn.metrics.pairwise",
        "sklearn.utils",
        "sklearn.utils._typedefs",
        "sklearn.utils._heap",
        "sklearn.utils._sorting",
        "sklearn.utils._vector_sentinel",
        "sklearn.neighbors._partition_nodes",

        # --- SciPy ---
        "scipy",
        "scipy.fft",
        "scipy.fftpack",
        "scipy.special",
        "scipy.signal",
        "scipy.sparse",
        "scipy.sparse.csgraph",
        "scipy.spatial",
        "scipy.linalg",

        # --- NumPy ---
        "numpy",
        "numpy.core",
        "numpy.core._multiarray_umath",
        "numpy.lib",
        "numpy.random",

        # --- Sistema ---
        "psutil",
    ]

    hidden_import_args = [f"--hidden-import={m}" for m in hidden_imports]

    # ------------------------------------------------------------------
    # Exclusiones: reducen el tamaño sin impacto en funcionalidad
    # ------------------------------------------------------------------
    excludes = [
        "--exclude-module=matplotlib",
        "--exclude-module=tkinter",
        "--exclude-module=IPython",
        "--exclude-module=jupyter",
        "--exclude-module=notebook",
        "--exclude-module=pytest",
        "--exclude-module=unittest",
        "--exclude-module=test",
        "--exclude-module=torch",       # Eliminado explícitamente
        "--exclude-module=torchaudio",  # Eliminado explícitamente
    ]

    # ------------------------------------------------------------------
    # Comando PyInstaller completo
    # ------------------------------------------------------------------
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onedir",           # Carpeta portable aislada (mejor que onefile: sin extracción)
        "--windowed",         # Sin ventana de consola en segundo plano
        "--name=TranscriptorPortable",
        *add_data,
        *hidden_import_args,
        *excludes,
        str(main_script),
    ]

    print(f"  Directorio de salida: {dist_dir}")
    print(f"  Script principal:     {main_script}")
    print()

    # Añadir el raíz del proyecto al PYTHONPATH para imports relativos de src/
    env = dict(os.environ)
    env["PYTHONPATH"] = str(base_dir)

    print("=" * 72)
    print("  Iniciando PyInstaller...")
    print("=" * 72)
    print()

    try:
        subprocess.run(cmd, check=True, env=env)

        # Calcular tamaño total del portable generado
        total_mb = sum(
            f.stat().st_size for f in dist_dir.rglob("*") if f.is_file()
        ) / (1024 * 1024) if dist_dir.exists() else 0

        print()
        print("=" * 72)
        print("  ¡COMPILACIÓN EXITOSA!")
        print(f"  Portable generado en: {dist_dir}")
        print(f"  Tamaño total:         {total_mb:.0f} MB")
        print()
        print("  ESTRUCTURA GENERADA:")
        print("  TranscriptorPortable/")
        print("  ├── TranscriptorPortable.exe   ← Ejecutar en el equipo corporativo")
        print("  ├── _internal/                 ← Runtime Python + librerías")
        print("  ├── models/                    ← Modelo Whisper (si fue embebido)")
        print("  └── ffmpeg/                    ← FFmpeg (si fue detectado)")
        print()
        if models_dir.exists():
            print("  [✓] Modelo Whisper incluido: funciona 100% offline.")
        else:
            print("  [!] Sin modelo incluido: descargará ~3 GB en primer uso.")
        print("=" * 72)

    except subprocess.CalledProcessError as e:
        print(f"\n[ERROR] PyInstaller falló con código de salida {e.returncode}")
        print("  Revisa la salida de PyInstaller para identificar el módulo problemático.")
        sys.exit(e.returncode)


if __name__ == "__main__":
    build_portable_exe()
