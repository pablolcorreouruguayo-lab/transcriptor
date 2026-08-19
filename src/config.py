import os
import json
import hashlib
import logging
from pathlib import Path
from typing import List

logger = logging.getLogger(__name__)

# Directorio base de la aplicación en AppData del usuario
APP_DIR = Path(os.environ.get("APPDATA", Path.home())) / "TranscriptorApp"
APP_DIR.mkdir(parents=True, exist_ok=True)

CONFIG_FILE = APP_DIR / "config.json"
DICTIONARY_FILE = APP_DIR / "dictionary.json"
SESSIONS_DIR = APP_DIR / "sessions"
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_CONFIG = {
    "last_folder": str(Path.home()),
    "auto_hardware": True,
    "selected_model": "auto",  # 'auto', 'large-v3', 'large-v3-turbo', 'medium'
    "language": "es",
    "export_timestamps": True,
    "export_speakers": True,
}

DEFAULT_DICTIONARY = [
    "Transcriptor",
    "OpenAI",
    "Whisper",
    "PySide6",
    "Python",
    "Windows",
]

class ConfigManager:
    """Gestor centralizado de configuración y diccionario personal de la aplicación."""

    def __init__(self):
        self.config = self._load_json(CONFIG_FILE, DEFAULT_CONFIG)
        dict_data = self._load_json(DICTIONARY_FILE, DEFAULT_DICTIONARY)
        if isinstance(dict_data, list):
            self.dictionary = set(dict_data)
        else:
            self.dictionary = set(DEFAULT_DICTIONARY)

    def _load_json(self, filepath: Path, default_data):
        if filepath.exists():
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error al cargar {filepath}: {e}")
        return default_data

    def _save_json(self, filepath: Path, data):
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Error al guardar {filepath}: {e}")

    def get(self, key, default=None):
        return self.config.get(key, default)

    def set(self, key, value):
        self.config[key] = value
        self._save_json(CONFIG_FILE, self.config)

    @property
    def last_folder(self) -> str:
        folder = self.config.get("last_folder", str(Path.home()))
        if not os.path.exists(folder):
            return str(Path.home())
        return folder

    @last_folder.setter
    def last_folder(self, path_str: str):
        if os.path.exists(path_str):
            if os.path.isfile(path_str):
                path_str = str(Path(path_str).parent)
            self.set("last_folder", path_str)

    # --- Gestión del Diccionario Personal ---

    def get_dictionary_words(self) -> List[str]:
        return sorted(list(self.dictionary))

    def add_dictionary_word(self, word: str) -> bool:
        word = word.strip()
        if word and word not in self.dictionary:
            self.dictionary.add(word)
            self._save_json(DICTIONARY_FILE, sorted(list(self.dictionary)))
            return True
        return False

    def remove_dictionary_word(self, word: str) -> bool:
        if word in self.dictionary:
            self.dictionary.remove(word)
            self._save_json(DICTIONARY_FILE, sorted(list(self.dictionary)))
            return True
        return False

    def get_initial_prompt(self) -> str:
        """Genera el prompt inicial para Whisper con el vocabulario personalizado."""
        words = self.get_dictionary_words()
        if not words:
            return ""
        return "Términos y nombres frecuentes: " + ", ".join(words) + "."

    def get_session_file(self, audio_path: str) -> Path:
        """Genera la ruta de archivo de auto-guardado determinista para una sesión de transcripción."""
        path_hash = hashlib.md5(str(audio_path).encode("utf-8")).hexdigest()[:10]
        filename = Path(audio_path).stem
        return SESSIONS_DIR / f"session_{path_hash}_{filename}.json"

