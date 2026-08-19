import os
import logging
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QProgressBar, QMessageBox, QFrame,
    QStackedWidget
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QDragEnterEvent, QDropEvent

from src.config import ConfigManager
from src.hardware.detector import detect_hardware
from src.engine.pipeline import TranscriptionPipelineWorker
from src.ui.editor import TranscriptionEditor
from src.ui.dictionary_dialog import DictionaryDialog
from src.ui.styles import DARK_THEME_QSS

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".m4a", ".mp3", ".wav", ".ogg", ".flac", ".aac", ".wma", ".opus", ".mp4", ".mkv"}

class MainWindow(QMainWindow):
    """
    Ventana principal de la aplicación Transcriptor.
    Soporta Drag & Drop, selección de archivos, monitoreo de progreso/ETA,
    cancelación limpia y editor de transcripción.
    """

    def __init__(self):
        super().__init__()
        self.config_manager = ConfigManager()
        self.selected_audio_path = None
        self.worker = None

        self.setWindowTitle("Transcriptor de Audio - Máxima Precisión (100% Offline)")
        self.resize(1000, 750)
        self.setMinimumSize(850, 600)
        self.setStyleSheet(DARK_THEME_QSS)
        
        # Habilitar Drag & Drop en toda la ventana
        self.setAcceptDrops(True)

        self.setup_ui()
        self.detect_and_show_hardware()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(16)

        # --- Header ---
        header_frame = QFrame()
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(0, 0, 0, 0)

        title_container = QVBoxLayout()
        title_label = QLabel("Transcriptor Local de Audio")
        title_label.setProperty("class", "title")
        subtitle_label = QLabel("Procesamiento 100% local, seguro y de máxima precisión")
        subtitle_label.setProperty("class", "subtitle")
        title_container.addWidget(title_label)
        title_container.addWidget(subtitle_label)

        header_layout.addLayout(title_container)
        header_layout.addStretch()

        # Botón para abrir el Diccionario Personal
        dict_btn = QPushButton("Diccionario Personal")
        dict_btn.setToolTip("Gestiona nombres propios, marcas y términos frecuentes para mejorar el reconocimiento")
        dict_btn.clicked.connect(self.open_dictionary_dialog)
        header_layout.addWidget(dict_btn)

        main_layout.addWidget(header_frame)

        # Banner de Detección de Hardware
        self.hardware_label = QLabel("Detectando hardware del sistema...")
        self.hardware_label.setProperty("class", "hardware-info")
        main_layout.addWidget(self.hardware_label)

        # Stacked Widget para cambiar entre Zona de Carga y Editor
        self.stacked_widget = QStackedWidget()

        # --- PÁGINA 1: ZONA DE CARGA Y CONTROLES ---
        page_upload = QWidget()
        upload_layout = QVBoxLayout(page_upload)
        upload_layout.setSpacing(16)

        # Drop Zone Frame
        self.drop_frame = QFrame()
        self.drop_frame.setProperty("class", "drop-zone")
        drop_layout = QVBoxLayout(self.drop_frame)
        drop_layout.setAlignment(Qt.AlignCenter)
        drop_layout.setSpacing(12)

        drop_icon = QLabel("🎙️")
        drop_icon.setStyleSheet("font-size: 48px;")
        drop_icon.setAlignment(Qt.AlignCenter)
        drop_layout.addWidget(drop_icon)

        self.drop_text = QLabel("Arrastra y suelta tu archivo de audio aquí\no haz clic en el botón para buscarlo")
        self.drop_text.setStyleSheet("font-size: 16px; font-weight: bold; color: #CBD5E1; text-align: center;")
        self.drop_text.setAlignment(Qt.AlignCenter)
        drop_layout.addWidget(self.drop_text)

        supported_lbl = QLabel("Formatos soportados: m4a, mp3, wav, ogg, flac, aac, wma, opus (sin límites de duración)")
        supported_lbl.setStyleSheet("color: #64748B; font-size: 12px;")
        supported_lbl.setAlignment(Qt.AlignCenter)
        drop_layout.addWidget(supported_lbl)

        select_btn = QPushButton("Seleccionar Archivo de Audio")
        select_btn.clicked.connect(self.select_audio_file)
        drop_layout.addWidget(select_btn, alignment=Qt.AlignCenter)

        upload_layout.addWidget(self.drop_frame)

        # Panel de Estado de Archivo Seleccionado y Acciones
        self.file_card = QFrame()
        self.file_card.setProperty("class", "card")
        self.file_card.setVisible(False)
        file_card_layout = QVBoxLayout(self.file_card)

        self.file_info_label = QLabel("Archivo no seleccionado")
        self.file_info_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #F8FAFC;")
        file_card_layout.addWidget(self.file_info_label)

        # Barra de progreso y tiempo restante (ETA)
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        file_card_layout.addWidget(self.progress_bar)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #94A3B8; font-size: 13px;")
        file_card_layout.addWidget(self.status_label)

        # Botones de Acción (Iniciar / Cancelar)
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("Iniciar Transcripción de Máxima Precisión")
        self.start_btn.setObjectName("primary")
        self.start_btn.clicked.connect(self.start_transcription)
        btn_layout.addWidget(self.start_btn)

        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.setObjectName("danger")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self.cancel_transcription)
        btn_layout.addWidget(self.cancel_btn)

        file_card_layout.addLayout(btn_layout)
        upload_layout.addWidget(self.file_card)

        self.stacked_widget.addWidget(page_upload)

        # --- PÁGINA 2: EDITOR DE TRANSCRIPCIÓN ---
        self.editor = TranscriptionEditor(self.config_manager)
        self.editor.back_requested.connect(lambda: self.stacked_widget.setCurrentIndex(0))
        self.stacked_widget.addWidget(self.editor)

        main_layout.addWidget(self.stacked_widget)


    def detect_and_show_hardware(self):
        """Ejecuta la detección automática de hardware y muestra la recomendación en la UI."""
        hw = detect_hardware()
        self.hardware_label.setText(f"⚡ Hardware Detectado: {hw.description}")

    # --- DRAG & DROP HANDLING ---

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                path = urls[0].toLocalFile()
                ext = Path(path).suffix.lower()
                if ext in SUPPORTED_EXTENSIONS:
                    event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            self.load_audio_file(path)

    # --- SELECCIÓN Y CARGA DE ARCHIVO ---

    def select_audio_file(self):
        last_dir = self.config_manager.last_folder
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar Archivo de Audio",
            last_dir,
            "Archivos de Audio (*.m4a *.mp3 *.wav *.ogg *.flac *.aac *.wma *.opus *.mp4 *.mkv)"
        )
        if file_path:
            self.config_manager.last_folder = file_path
            self.load_audio_file(file_path)

    def load_audio_file(self, file_path: str):
        self.selected_audio_path = file_path
        filename = Path(file_path).name
        file_size_mb = round(os.path.getsize(file_path) / (1024 * 1024), 2)
        
        self.file_info_label.setText(f"📁 Archivo Seleccionado: {filename} ({file_size_mb} MB)")
        self.file_card.setVisible(True)
        self.start_btn.setVisible(True)
        self.cancel_btn.setVisible(False)
        self.progress_bar.setVisible(False)
        self.status_label.setText("Listo para transcribir.")

    # --- EJECUCIÓN DEL PIPELINE ---

    def start_transcription(self):
        if not self.selected_audio_path or not os.path.exists(self.selected_audio_path):
            QMessageBox.warning(self, "Error", "Por favor selecciona un archivo de audio válido.")
            return

        self.start_btn.setVisible(False)
        self.cancel_btn.setVisible(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("Iniciando pipeline de transcripción...")

        # Iniciar hilo de trabajo (Worker Thread)
        self.worker = TranscriptionPipelineWorker(self.selected_audio_path, self.config_manager)
        self.worker.progress_changed.connect(self.on_progress)
        self.worker.completed.connect(self.on_completed)
        self.worker.failed.connect(self.on_failed)
        self.worker.cancelled.connect(self.on_cancelled)
        self.worker.start()

    def cancel_transcription(self):
        if self.worker and self.worker.isRunning():
            self.status_label.setText("Cancelando transcripción y liberando memoria...")
            self.worker.cancel()

    def on_progress(self, percentage: int, message: str, eta_str: str):
        self.progress_bar.setValue(percentage)
        self.status_label.setText(f"{message} | {eta_str}")

    def on_completed(self, segments: list, elapsed_sec: float):
        mins = int(elapsed_sec // 60)
        secs = int(elapsed_sec % 60)
        
        # Cargar segmentos en el editor de transcripción
        self.editor.load_segments(segments)
        
        # Cambiar a la vista del editor
        self.stacked_widget.setCurrentWidget(self.editor)
        
        QMessageBox.information(
            self,
            "Transcripción Exitosa",
            f"La transcripción ha finalizado en {mins}m {secs}s.\n\n"
            "Puedes revisar, renombrar hablantes globalmente, corregir texto y exportar a TXT o Markdown."
        )

    def on_failed(self, error_msg: str):
        self.start_btn.setVisible(True)
        self.cancel_btn.setVisible(False)
        self.progress_bar.setVisible(False)
        self.status_label.setText("Error en la transcripción.")
        QMessageBox.critical(self, "Error de Transcripción", f"Ocurrió un error inesperado:\n{error_msg}")

    def on_cancelled(self):
        self.start_btn.setVisible(True)
        self.cancel_btn.setVisible(False)
        self.progress_bar.setVisible(False)
        self.status_label.setText("Transcripción cancelada por el usuario.")
        QMessageBox.information(self, "Cancelado", "La transcripción ha sido cancelada correctamente.")

    def open_dictionary_dialog(self):
        dialog = DictionaryDialog(self.config_manager, self)
        dialog.exec()
