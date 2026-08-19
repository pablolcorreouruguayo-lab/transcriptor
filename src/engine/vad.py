import logging
import numpy as np
from dataclasses import dataclass
from typing import List

logger = logging.getLogger(__name__)

@dataclass
class AudioSegmentChunk:
    start_sec: float
    end_sec: float

def get_speech_timestamps(audio_path: str, sampling_rate: int = 16000) -> List[AudioSegmentChunk]:
    """
    Detecta los segmentos de habla activa en un archivo WAV utilizando
    un algoritmo local y offline basado en envolvente de energía RMS y detección de silencio.
    """
    chunks = []
    
    try:
        import soundfile as sf
        audio_data, sr = sf.read(audio_path)

        if len(audio_data.shape) > 1:
            audio_data = np.mean(audio_data, axis=1)

        total_duration = len(audio_data) / sr
        if total_duration <= 0:
            return [AudioSegmentChunk(0.0, 1.0)]

        # Tamaño de ventana: 30ms (480 muestras a 16kHz)
        frame_size = int(0.03 * sr)
        frames = []
        for i in range(0, len(audio_data) - frame_size, frame_size):
            frame = audio_data[i:i + frame_size]
            rms = np.sqrt(np.mean(frame ** 2) + 1e-10)
            frames.append((i / sr, rms))

        if not frames:
            return [AudioSegmentChunk(0.0, total_duration)]

        # Umbral dinámico basado en el nivel de ruido base (percentil 30)
        rms_values = [f[1] for f in frames]
        noise_floor = np.percentile(rms_values, 30)
        threshold = max(0.01, noise_floor * 2.5)

        # Detectar regiones activas
        in_speech = False
        speech_start = 0.0
        min_speech_duration = 0.3   # 300ms
        max_chunk_duration = 25.0    # 25s máximo por fragmento

        for time_sec, rms in frames:
            if rms > threshold:
                if not in_speech:
                    in_speech = True
                    speech_start = time_sec
                elif (time_sec - speech_start) >= max_chunk_duration:
                    chunks.append(AudioSegmentChunk(round(speech_start, 2), round(time_sec, 2)))
                    speech_start = time_sec
            else:
                if in_speech:
                    if (time_sec - speech_start) >= min_speech_duration:
                        chunks.append(AudioSegmentChunk(round(speech_start, 2), round(time_sec, 2)))
                    in_speech = False

        if in_speech and (total_duration - speech_start) >= min_speech_duration:
            chunks.append(AudioSegmentChunk(round(speech_start, 2), round(total_duration, 2)))

        if not chunks:
            # Fallback en caso de audio muy silencioso
            curr_start = 0.0
            chunk_duration = 20.0
            while curr_start < total_duration:
                curr_end = min(curr_start + chunk_duration, total_duration)
                chunks.append(AudioSegmentChunk(round(curr_start, 2), round(curr_end, 2)))
                curr_start += chunk_duration

        logger.info(f"VAD Local detectó {len(chunks)} segmentos de voz.")
        return chunks

    except Exception as e:
        logger.error(f"Error en VAD Local: {e}")
        return [AudioSegmentChunk(start_sec=0.0, end_sec=99999.0)]

