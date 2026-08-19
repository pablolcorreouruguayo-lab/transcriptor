"""
download_model.py — Descarga anticipada del modelo Whisper para uso offline.

Ejecutar ÚNICAMENTE en el PC de desarrollo (con acceso a internet).
El modelo se descarga en la carpeta ./models/ del proyecto, que después
se copia junto al ejecutable portable para uso 100% offline.

Uso:
    python download_model.py

Tamaño estimado de descarga:
    - large-v3       : ~3.1 GB  (máxima precisión)
    - large-v3-turbo : ~1.6 GB  (alta precisión, más rápido — alternativa)

El modelo descargado en ./models/ será incluido automáticamente por
build_exe.py en el ejecutable portable final.
"""

import sys
import os
from pathlib import Path

# Modelo por defecto: large-v3 (máxima precisión)
MODEL_NAME = "large-v3"
MODELS_DIR = Path(__file__).resolve().parent / "models"


def download_model(model_name: str = MODEL_NAME):
    print("=" * 68)
    print(f"  Descarga de Modelo Whisper: {model_name}")
    print("=" * 68)
    print(f"  Destino: {MODELS_DIR}")
    print()

    # Verificar que faster-whisper esté instalado
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("[ERROR] faster-whisper no está instalado.")
        print("  Ejecuta primero: pip install faster-whisper")
        sys.exit(1)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    model_path = MODELS_DIR / model_name
    if model_path.exists():
        files = list(model_path.iterdir())
        if len(files) > 3:  # model.bin, config.json, tokenizer.json, etc.
            size_mb = sum(f.stat().st_size for f in files if f.is_file()) / (1024 * 1024)
            print(f"  [✓] El modelo '{model_name}' ya está descargado ({size_mb:.0f} MB).")
            print(f"  Ruta: {model_path}")
            print()
            print("  Puedes proceder a compilar el portable con:  python build_exe.py")
            return

    print(f"  Descargando '{model_name}' desde HuggingFace...")
    print("  (Esto puede tardar varios minutos dependiendo de la conexión)")
    print()

    try:
        # Cargar el modelo con download_root para forzar la descarga en ./models/
        # Se carga y descarga el modelo; luego se libera de memoria.
        model = WhisperModel(
            model_size_or_path=model_name,
            device="cpu",
            compute_type="int8",
            download_root=str(MODELS_DIR)
        )
        del model

        print()
        print("=" * 68)
        print(f"  [✓] Modelo '{model_name}' descargado correctamente.")
        print(f"  Ruta: {MODELS_DIR / model_name}")
        print()
        print("  PRÓXIMO PASO:")
        print("  Compila el portable con:  python build_exe.py")
        print()
        print("  El ejecutable portable buscará los modelos en esta carpeta:")
        print(f"  dist/TranscriptorPortable/models/{model_name}/")
        print()
        print("  (build_exe.py copiará automáticamente ./models/ al portable)")
        print("=" * 68)
    except Exception as e:
        print(f"\n[ERROR] No se pudo descargar el modelo: {e}")
        print("  Verifica que tienes conexión a internet y espacio en disco (~3 GB).")
        sys.exit(1)


if __name__ == "__main__":
    # Permitir pasar el nombre del modelo como argumento
    model_arg = sys.argv[1] if len(sys.argv) > 1 else MODEL_NAME
    download_model(model_arg)
