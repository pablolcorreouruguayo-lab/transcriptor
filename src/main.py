import sys
import os
import logging
from pathlib import Path

# ---------------------------------------------------------------------------
# Resolución portable del directorio raíz del proyecto
# - En desarrollo: el directorio que contiene la carpeta src/
# - En PyInstaller (--onedir): el directorio que contiene el .exe
# ---------------------------------------------------------------------------
if getattr(sys, 'frozen', False):
    # Ejecutándose como PyInstaller portable
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    # Ejecutándose en desarrollo normal (python src/main.py)
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))

from PySide6.QtWidgets import QApplication
from src.ui.main_window import MainWindow


def setup_logging():
    """Configura el logging de la aplicación en AppData del usuario."""
    log_dir = Path(os.environ.get("APPDATA", Path.home())) / "TranscriptorApp"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "app.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ]
    )


def main():
    setup_logging()

    # Soporte High DPI para pantallas 4K y escalado de Windows
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"

    app = QApplication(sys.argv)
    app.setApplicationName("Transcriptor")
    app.setOrganizationName("Antigravity")

    window = MainWindow()
    window.show()

    ret = app.exec() if hasattr(app, "exec") else app.exec_()
    sys.exit(ret)


if __name__ == "__main__":
    main()
