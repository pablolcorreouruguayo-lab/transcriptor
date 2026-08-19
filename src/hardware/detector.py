import os
import psutil
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class HardwareConfig:
    device: str           # "cuda" o "cpu"
    compute_type: str     # "float16", "int8_float16", "int8", "float32"
    model_name: str       # "large-v3", "large-v3-turbo", "medium"
    cpu_threads: int
    gpu_name: str
    vram_gb: float
    ram_gb: float
    description: str

def detect_hardware() -> HardwareConfig:
    """
    Analiza el hardware disponible en el sistema (GPU NVIDIA, VRAM, CPU y RAM)
    y selecciona la configuración óptima para lograr la Máxima Precisión.
    """
    gpu_available = False
    gpu_name = "Ninguna (Procesamiento por CPU)"
    vram_gb = 0.0
    
    # Detectar GPU CUDA vía CTranslate2 (no requiere torch)
    try:
        import ctranslate2
        cuda_count = ctranslate2.get_cuda_device_count()
        if cuda_count > 0:
            gpu_available = True
            # Intentar obtener nombre y VRAM via torch si está disponible
            try:
                import torch
                if torch.cuda.is_available():
                    gpu_name = torch.cuda.get_device_name(0)
                    total_bytes = torch.cuda.get_device_properties(0).total_memory
                    vram_gb = round(total_bytes / (1024 ** 3), 2)
                else:
                    gpu_name = f"NVIDIA CUDA GPU (x{cuda_count})"
                    vram_gb = 4.0
            except Exception:
                gpu_name = f"NVIDIA CUDA GPU (x{cuda_count})"
                vram_gb = 4.0
    except Exception as e:
        logger.info(f"CUDA no disponible (usando CPU): {e}")


    # Memoria RAM del sistema
    ram_bytes = psutil.virtual_memory().total
    ram_gb = round(ram_bytes / (1024 ** 3), 2)
    cpu_cores = psutil.cpu_count(logical=False) or 4
    cpu_threads = min(cpu_cores, 8)

    # Reglas de selección automática orientadas a la MÁXIMA PRECISIÓN
    if gpu_available and vram_gb >= 4.5:
        return HardwareConfig(
            device="cuda",
            compute_type="float16",
            model_name="large-v3",
            cpu_threads=cpu_threads,
            gpu_name=gpu_name,
            vram_gb=vram_gb,
            ram_gb=ram_gb,
            description=f"GPU NVIDIA {gpu_name} ({vram_gb} GB VRAM) - Modo Máxima Precisión (CUDA FP16 + Large-v3)"
        )
    elif gpu_available and vram_gb >= 2.5:
        return HardwareConfig(
            device="cuda",
            compute_type="int8_float16",
            model_name="large-v3",
            cpu_threads=cpu_threads,
            gpu_name=gpu_name,
            vram_gb=vram_gb,
            ram_gb=ram_gb,
            description=f"GPU NVIDIA {gpu_name} ({vram_gb} GB VRAM) - Modo Alta Precisión Optimizado (CUDA INT8 + Large-v3)"
        )
    elif ram_gb >= 8.0:
        return HardwareConfig(
            device="cpu",
            compute_type="int8",
            model_name="large-v3",
            cpu_threads=cpu_threads,
            gpu_name=gpu_name,
            vram_gb=vram_gb,
            ram_gb=ram_gb,
            description=f"CPU Intel/AMD ({cpu_cores} núcleos, {ram_gb} GB RAM) - Modo Máxima Precisión por CPU (AVX INT8 + Large-v3)"
        )
    else:
        return HardwareConfig(
            device="cpu",
            compute_type="int8",
            model_name="large-v3-turbo",
            cpu_threads=cpu_threads,
            gpu_name=gpu_name,
            vram_gb=vram_gb,
            ram_gb=ram_gb,
            description=f"CPU con recursos limitados ({ram_gb} GB RAM) - Modo Optimizado (CPU INT8 + Large-v3-Turbo)"
        )
