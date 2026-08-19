import os
import sys
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional

from src.hardware.detector import HardwareConfig

logger = logging.getLogger(__name__)


def _get_models_dir() -> Path:
    """
    Directorio de modelos Whisper con prioridad para uso portable offline:

    Prioridad 1 (Portable/Corporativo):
        <carpeta_del_exe>/models/
        Si existe esta carpeta junto al .exe, la usa directamente.
        Permite copiar el modelo con el portable sin necesitar internet.

    Prioridad 2 (Descarga Automática):
        %APPDATA%/TranscriptorApp/models/
        Si no existe la carpeta junto al exe, descarga el modelo aquí.
        Una vez descargado, funciona offline permanentemente.
    """
    portable_models = None
    if getattr(sys, 'frozen', False):
        # Ejecutable PyInstaller: buscar en _internal (sys._MEIPASS) primero, luego junto al .exe
        if hasattr(sys, '_MEIPASS'):
            meipass_models = Path(sys._MEIPASS) / "models"
            if meipass_models.exists():
                portable_models = meipass_models
        
        if portable_models is None:
            portable_models = Path(sys.executable).resolve().parent / "models"
    else:
        # Desarrollo: buscar en la raíz del proyecto
        portable_models = Path(__file__).resolve().parent.parent.parent / "models"

    if portable_models and portable_models.exists():
        logger.info(f"Usando modelos desde carpeta portable: {portable_models}")
        return portable_models

    # Fallback: APPDATA del usuario (siempre escribible)
    appdata_models = Path(os.environ.get("APPDATA", Path.home())) / "TranscriptorApp" / "models"
    appdata_models.mkdir(parents=True, exist_ok=True)
    logger.info(f"Usando modelos desde APPDATA: {appdata_models}")
    return appdata_models


@dataclass
class WordTimestamp:
    word: str
    start: float
    end: float


@dataclass
class TranscriptionSegment:
    id: int
    start: float
    end: float
    text: str
    speaker: str = "Hablante 1"
    words: List[WordTimestamp] = field(default_factory=list)


class ASREngine:
    """Motor de transcripción de voz a texto utilizando faster-whisper (CTranslate2)."""

    def __init__(self, hardware_config: HardwareConfig):
        self.config = hardware_config
        self.model = None

    def load_model(self, progress_callback: Optional[Callable[[str], None]] = None):
        """Carga e inicializa el modelo Whisper en memoria/GPU."""
        if self.model is not None:
            return

        if progress_callback:
            progress_callback(f"Cargando modelo {self.config.model_name}...")

        models_dir = _get_models_dir()

        try:
            from faster_whisper import WhisperModel
            self.model = WhisperModel(
                model_size_or_path=self.config.model_name,
                device=self.config.device,
                compute_type=self.config.compute_type,
                cpu_threads=self.config.cpu_threads,
                download_root=str(models_dir)
            )
            logger.info(f"Modelo Whisper '{self.config.model_name}' cargado [{self.config.device}].")
        except Exception as e:
            logger.error(f"Error al cargar faster-whisper ({self.config.device}): {e}")
            # Fallback automático a CPU si CUDA falla
            if self.config.device == "cuda":
                logger.info("Fallback a CPU INT8...")
                from faster_whisper import WhisperModel
                self.model = WhisperModel(
                    model_size_or_path="large-v3-turbo",
                    device="cpu",
                    compute_type="int8",
                    cpu_threads=self.config.cpu_threads,
                    download_root=str(models_dir)
                )
            else:
                raise

    def transcribe_audio(
        self,
        audio_path: str,
        initial_prompt: str = "",
        language: str = "es",
        segment_callback: Optional[Callable[["TranscriptionSegment"], None]] = None,
        should_cancel: Optional[Callable[[], bool]] = None
    ) -> List[TranscriptionSegment]:
        """Transcribe el archivo de audio con máxima precisión."""
        if self.model is None:
            self.load_model()

        logger.info(f"Transcribiendo: {audio_path}")

        # Parámetros optimizados para MÁXIMA PRECISIÓN
        segments_generator, _info = self.model.transcribe(
            audio_path,
            language=language,
            beam_size=5,
            best_of=5,
            temperature=0.0,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500),
            word_timestamps=True,
            initial_prompt=initial_prompt if initial_prompt else None
        )

        results: List[TranscriptionSegment] = []
        try:
            for idx, segment in enumerate(segments_generator):
                if should_cancel and should_cancel():
                    logger.info("Transcripción cancelada.")
                    break

                words_list = []
                if segment.words:
                    for w in segment.words:
                        words_list.append(WordTimestamp(
                            word=w.word,
                            start=round(w.start, 2),
                            end=round(w.end, 2)
                        ))

                seg_obj = TranscriptionSegment(
                    id=idx + 1,
                    start=round(segment.start, 2),
                    end=round(segment.end, 2),
                    text=segment.text.strip(),
                    speaker="Hablante 1",
                    words=words_list
                )
                results.append(seg_obj)

                if segment_callback:
                    segment_callback(seg_obj)
        finally:
            import gc
            gc.collect()
            try:
                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                pass

        return results
