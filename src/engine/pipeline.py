import os
import time
import json
import logging
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from src.config import ConfigManager
from src.hardware.detector import detect_hardware, HardwareConfig
from src.audio.converter import convert_to_wav_mono, get_audio_duration
from src.engine.asr import ASREngine, TranscriptionSegment
from src.engine.diarizer import DiarizationEngine

logger = logging.getLogger(__name__)

class TranscriptionPipelineWorker(QThread):
    """
    Hilo de trabajo (Worker) en segundo plano para ejecutar el pipeline de transcripción
    sin congelar ni bloquear la interfaz gráfica.
    """
    # Señales para comunicar el progreso a la UI
    progress_changed = Signal(int, str, str)  # (porcentaje 0-100, mensaje_estado, eta_str)
    segment_added = Signal(dict)               # Transcripción parcial
    completed = Signal(list, float)            # (lista_completa_segmentos, tiempo_total_segundos)
    failed = Signal(str)                        # Mensaje de error
    cancelled = Signal()                       # Transcripción cancelada

    def __init__(self, audio_file_path: str, config_manager: ConfigManager):
        super().__init__()
        self.audio_file_path = audio_file_path
        self.config_manager = config_manager
        self._is_cancelled = False
        self.temp_wav_path = None

    def cancel(self):
        """Solicita la cancelación limpia de la transcripción en curso."""
        self._is_cancelled = True

    def run(self):
        start_time = time.time()
        try:
            # 1. Detección automática de hardware
            self.progress_changed.emit(5, "Analizando hardware del sistema...", "Calculando...")
            hardware_config = detect_hardware()
            logger.info(f"Hardware seleccionado: {hardware_config.description}")

            if self._is_cancelled:
                self.cancelled.emit()
                return

            # 2. Conversión de Audio con FFmpeg
            # El WAV temporal se escribe en %TEMP% del usuario para garantizar
            # permisos de escritura en cualquier entorno (incluyendo corporativos)
            self.progress_changed.emit(10, "Normalizando formato de audio (16kHz PCM WAV)...", "Calculando...")
            import hashlib, tempfile
            audio_hash = hashlib.md5(str(self.audio_file_path).encode("utf-8")).hexdigest()[:8]
            audio_stem = Path(self.audio_file_path).stem
            temp_dir = Path(tempfile.gettempdir()) / "TranscriptorTemp"
            temp_dir.mkdir(parents=True, exist_ok=True)
            self.temp_wav_path = str(temp_dir / f"temp_{audio_hash}_{audio_stem}.wav")

            convert_to_wav_mono(self.audio_file_path, self.temp_wav_path)
            total_audio_duration = get_audio_duration(self.temp_wav_path)

            if self._is_cancelled:
                self._cleanup_temp_files()
                self.cancelled.emit()
                return


            # 3. Inicialización del motor ASR Whisper
            self.progress_changed.emit(25, f"Cargando modelo de IA {hardware_config.model_name}...", "Calculando...")
            asr_engine = ASREngine(hardware_config)
            
            # Obtener prompt personalizado del diccionario
            initial_prompt = self.config_manager.get_initial_prompt()

            # Callback para actualización incremental y estimación de tiempo (ETA)
            def on_segment(seg: TranscriptionSegment):
                if self._is_cancelled:
                    return

                # Calcular progreso basado en la posición del audio en segundos
                processed_sec = seg.end
                if total_audio_duration > 0:
                    pct = int(25 + (processed_sec / total_audio_duration) * 55)
                    pct = min(80, max(25, pct))
                else:
                    pct = 50

                elapsed = time.time() - start_time
                if processed_sec > 0 and total_audio_duration > 0:
                    speed_factor = processed_sec / elapsed if elapsed > 0 else 1.0
                    remaining_sec = max(0, (total_audio_duration - processed_sec) / speed_factor)
                    mins = int(remaining_sec // 60)
                    secs = int(remaining_sec % 60)
                    eta_str = f"{mins:02d}m {secs:02d}s restantes"
                else:
                    eta_str = "Procesando..."

                status_msg = f"Transcribiendo audio ({int(processed_sec)}s / {int(total_audio_duration)}s)..."
                self.progress_changed.emit(pct, status_msg, eta_str)
                
                # Emitir segmento individual a la GUI
                seg_dict = {
                    "id": seg.id,
                    "start": seg.start,
                    "end": seg.end,
                    "text": seg.text,
                    "speaker": seg.speaker
                }
                self.segment_added.emit(seg_dict)

            # 4. Transcripción ASR
            raw_segments = asr_engine.transcribe_audio(
                audio_path=self.temp_wav_path,
                initial_prompt=initial_prompt,
                segment_callback=on_segment,
                should_cancel=lambda: self._is_cancelled
            )

            if self._is_cancelled:
                self._cleanup_temp_files()
                self.cancelled.emit()
                return

            # 5. Diarización e identificación de hablantes
            self.progress_changed.emit(85, "Identificando hablantes y agrupando voces...", "Casi listo...")
            diarizer = DiarizationEngine()
            final_segments = diarizer.diarize_segments(self.temp_wav_path, raw_segments)

            # 6. Auto-Guardado de sesión de seguridad
            session_file = self.config_manager.get_session_file(self.audio_file_path)
            session_data = [
                {
                    "id": s.id,
                    "start": s.start,
                    "end": s.end,
                    "speaker": s.speaker,
                    "text": s.text
                }
                for s in final_segments
            ]
            with open(session_file, "w", encoding="utf-8") as f:
                json.dump(session_data, f, ensure_ascii=False, indent=2)

            self._cleanup_temp_files()

            elapsed_total = time.time() - start_time
            self.progress_changed.emit(100, "¡Transcripción completada con éxito!", "Completado")
            
            # Emitir lista final serializable
            self.completed.emit(session_data, elapsed_total)

        except Exception as e:
            logger.error(f"Error en pipeline de transcripción: {e}", exc_info=True)
            self._cleanup_temp_files()
            self.failed.emit(str(e))

    def _cleanup_temp_files(self):
        """Elimina archivos temporales WAV creados durante el procesamiento."""
        if self.temp_wav_path and os.path.exists(self.temp_wav_path):
            try:
                os.remove(self.temp_wav_path)
            except Exception as e:
                logger.warning(f"No se pudo eliminar archivo temporal {self.temp_wav_path}: {e}")
