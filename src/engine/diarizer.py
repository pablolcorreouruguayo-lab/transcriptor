import os
import logging
import numpy as np
from pathlib import Path
from typing import List
from src.engine.asr import TranscriptionSegment

logger = logging.getLogger(__name__)

class DiarizationEngine:
    """
    Motor de diarización e identificación automática de hablantes.
    Extrae características acústicas de cada segmento de audio y las agrupa
    vía clustering espectral / coseno para identificar cambios de voz.
    """

    def __init__(self):
        pass

    def diarize_segments(self, audio_path: str, segments: List[TranscriptionSegment]) -> List[TranscriptionSegment]:
        """
        Asigna a cada segmento de transcripción su hablante correspondiente (Hablante 1, Hablante 2, etc.).
        """
        if not segments:
            return segments

        try:
            import soundfile as sf
            audio_data, sr = sf.read(audio_path)
            
            # Si el audio es estéreo, convertir temporalmente a mono para análisis espectral
            if len(audio_data.shape) > 1:
                audio_data = np.mean(audio_data, axis=1)

            embeddings = []
            valid_segment_indices = []

            for idx, seg in enumerate(segments):
                start_sample = int(seg.start * sr)
                end_sample = int(seg.end * sr)
                
                # Evitar muestras vacías
                if end_sample <= start_sample or start_sample >= len(audio_data):
                    continue

                chunk = audio_data[start_sample:min(end_sample, len(audio_data))]
                if len(chunk) < int(0.2 * sr):  # Al menos 200ms de audio
                    continue

                # Extraer vector de características acústicas (MFCC / Banco de Filtros Mel + Estadísticos)
                feat_vector = self._extract_acoustic_features(chunk, sr)
                if not np.isnan(feat_vector).any():
                    embeddings.append(feat_vector)
                    valid_segment_indices.append(idx)

            if len(embeddings) < 2:
                # Menos de 2 segmentos válidos, asumir único hablante
                for seg in segments:
                    seg.speaker = "Hablante 1"
                return segments

            X = np.nan_to_num(np.array(embeddings))

            # Estimar automáticamente el número ideal de hablantes (entre 1 y 5 hablantes)
            n_speakers = self._estimate_num_speakers(X)
            logger.info(f"Número de hablantes detectados: {n_speakers}")

            if n_speakers > 1:
                from sklearn.cluster import AgglomerativeClustering
                clustering = AgglomerativeClustering(
                    n_clusters=n_speakers,
                    metric='cosine',
                    linkage='average'
                )
                labels = clustering.fit_predict(X)
                
                # Asignar hablantes según el cluster
                speaker_map = {}
                next_speaker_num = 1
                
                for valid_idx, cluster_id in zip(valid_segment_indices, labels):
                    if cluster_id not in speaker_map:
                        speaker_map[cluster_id] = f"Hablante {next_speaker_num}"
                        next_speaker_num += 1
                    segments[valid_idx].speaker = speaker_map[cluster_id]

            else:
                for seg in segments:
                    seg.speaker = "Hablante 1"

        except Exception as e:
            logger.error(f"Error en diarización de hablantes: {e}")
            # Fallback seguro: Asignar Hablante 1 si no se puede diarizar
            for seg in segments:
                seg.speaker = "Hablante 1"

        return segments

    def _extract_acoustic_features(self, chunk: np.ndarray, sr: int) -> np.ndarray:
        """Extrae características espectrales y estadísticas de timbre de voz."""
        try:
            from scipy.fft import dct
        except ImportError:
            from scipy.fftpack import dct
        
        # Tamaño de ventana: 25ms, salto: 10ms
        frame_len = int(0.025 * sr)
        frame_step = int(0.010 * sr)
        signal_len = len(chunk)

        if signal_len < frame_len:
            pad = np.zeros(frame_len - signal_len)
            chunk = np.concatenate((chunk, pad))
            signal_len = frame_len

        num_frames = 1 + int((signal_len - frame_len) / frame_step)
        frames = []
        for i in range(max(1, num_frames)):
            st = i * frame_step
            en = st + frame_len
            if en > signal_len:
                break
            frames.append(chunk[st:en] * np.hanning(en - st))

        if not frames:
            return np.zeros(24)

        frames = np.array(frames)
        # Espectro de potencia
        mag_frames = np.abs(np.fft.rfft(frames, 512))
        pow_frames = ((1.0 / 512) * (mag_frames ** 2))

        # Banco de filtros simples (20 bandas)
        nfilt = 20
        low_freq_mel = 0
        high_freq_mel = (2595 * np.log10(1 + (sr / 2) / 700))
        mel_points = np.linspace(low_freq_mel, high_freq_mel, nfilt + 2)
        hz_points = (700 * (10 ** (mel_points / 2595) - 1))
        bin = np.floor((512 + 1) * hz_points / sr)

        fbank = np.zeros((nfilt, int(np.floor(512 / 2 + 1))))
        for m in range(1, nfilt + 1):
            f_m_minus = int(bin[m - 1])
            f_m = int(bin[m])
            f_m_plus = int(bin[m + 1])
            for k in range(f_m_minus, f_m):
                fbank[m - 1, k] = (k - bin[m - 1]) / max(1e-5, (bin[m] - bin[m - 1]))
            for k in range(f_m, f_m_plus):
                fbank[m - 1, k] = (bin[m + 1] - k) / max(1e-5, (bin[m + 1] - bin[m]))

        filter_banks = np.dot(pow_frames, fbank.T)
        filter_banks = np.where(filter_banks == 0, np.finfo(float).eps, filter_banks)
        filter_banks = 20 * np.log10(filter_banks)

        # MFCCs
        mfcc = dct(filter_banks, type=2, axis=1, norm='ortho')[:, 1:13]

        # Concatenar media y desviación estándar de características
        mean = np.mean(mfcc, axis=0)
        std = np.std(mfcc, axis=0)
        return np.nan_to_num(np.concatenate([mean, std]))

    def _estimate_num_speakers(self, X: np.ndarray) -> int:
        """Estima si hay 1 o varios hablantes analizando la varianza entre segmentos."""
        if len(X) < 4:
            return 1
        try:
            from sklearn.metrics import pairwise_distances
            dist_matrix = pairwise_distances(X, metric='cosine')
            avg_dist = np.nanmean(dist_matrix)
            
            # Umbral espectral para definir si hay múltiples voces distintas
            if avg_dist > 0.35:
                return min(4, max(2, int(len(X) / 8)))
        except Exception:
            pass
        return 1

