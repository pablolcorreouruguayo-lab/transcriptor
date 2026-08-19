import os
import sys
import shutil
import subprocess
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def _get_app_base_dir() -> Path:
    """
    Retorna el directorio raíz de la aplicación de forma portable:
    - En desarrollo (src/main.py): el directorio del proyecto.
    - En PyInstaller (onedir): la carpeta que contiene el .exe (sys._MEIPASS es
      donde PyInstaller extrae los archivos embebidos, pero el directorio del exe
      es el que contiene 'ffmpeg' y los recursos copiadosjunto al ejecutable).
    """
    if getattr(sys, 'frozen', False):
        # Ejecutable PyInstaller: sys.executable apunta al .exe
        return Path(sys.executable).resolve().parent
    else:
        # Desarrollo: sube desde src/audio/ hasta la raíz del proyecto
        return Path(__file__).resolve().parent.parent.parent


def find_ffmpeg_executable() -> str:
    """
    Busca el binario de ffmpeg en la carpeta portátil de la aplicación primero,
    luego en el PATH del sistema.
    """
    app_dir = _get_app_base_dir()

    # 1. Buscar junto al EXE / en el directorio raíz del proyecto
    candidates = [
        app_dir / "ffmpeg" / "bin" / "ffmpeg.exe",
        app_dir / "ffmpeg" / "ffmpeg.exe",
        app_dir / "ffmpeg.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            logger.info(f"FFmpeg encontrado (embebido): {candidate}")
            return str(candidate)

    # 2. Buscar en el PATH del sistema
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        logger.info(f"FFmpeg encontrado en PATH del sistema: {system_ffmpeg}")
        return system_ffmpeg

    # 3. Intentar imageio_ffmpeg (empaquetado por pip)
    try:
        import imageio_ffmpeg
        path = imageio_ffmpeg.get_ffmpeg_exe()
        logger.info(f"FFmpeg obtenido de imageio_ffmpeg: {path}")
        return path
    except Exception:
        pass

    logger.warning("FFmpeg no encontrado. La conversión de audio puede fallar.")
    return "ffmpeg"


def get_audio_duration(file_path: str) -> float:
    """Obtiene la duración total del audio en segundos."""
    try:
        import soundfile as sf
        info = sf.info(file_path)
        return info.duration
    except Exception:
        pass

    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_file(file_path)
        return len(audio) / 1000.0
    except Exception as e:
        logger.warning(f"No se pudo determinar duración: {e}")
        return 0.0


def convert_to_wav_mono(input_path: str, output_path: str) -> str:
    """
    Convierte cualquier archivo de audio (m4a, mp3, ogg, wav, etc.) a formato
    WAV Mono 16kHz PCM (16-bit), óptimo para la IA de transcripción.
    """
    ffmpeg_bin = find_ffmpeg_executable()

    command = [
        ffmpeg_bin,
        "-y",                   # Sobrescribir si existe
        "-i", input_path,       # Entrada
        "-vn",                  # Ignorar video
        "-ac", "1",             # Mono
        "-ar", "16000",         # 16 kHz
        "-c:a", "pcm_s16le",    # PCM 16-bit
        output_path
    ]

    creation_flag = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    try:
        subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=creation_flag,
            check=True
        )
        logger.info(f"Audio convertido correctamente: {output_path}")
        return output_path
    except subprocess.CalledProcessError as e:
        err_msg = e.stderr.decode("utf-8", errors="ignore")
        logger.error(f"Error FFmpeg: {err_msg}")
        raise RuntimeError(f"Error en la conversión de audio (FFmpeg):\n{err_msg}")
