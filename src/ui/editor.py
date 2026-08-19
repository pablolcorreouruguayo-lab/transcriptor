import os
import json
import logging
from pathlib import Path
from typing import List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QLineEdit,
    QPushButton, QFileDialog, QMessageBox, QInputDialog, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QGuiApplication
from src.config import ConfigManager

logger = logging.getLogger(__name__)

def format_timestamp(seconds: float) -> str:
    """Convierte segundos flotantes a formato estructurado [HH:MM:SS]."""
    total_sec = int(seconds)
    hours = total_sec // 3600
    minutes = (total_sec % 3600) // 60
    secs = total_sec % 60
    return f"[{hours:02d}:{minutes:02d}:{secs:02d}]"

class TranscriptionEditor(QWidget):
    """
    Componente visual de revisión y edición interactiva de transcripciones.
    Soporta renombrado global de hablantes, edición libre de texto y exportación a TXT/Markdown.
    """
    back_requested = Signal()

    def __init__(self, config_manager: ConfigManager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.segments_data = []  # Lista de dicts: [{'start': 0, 'end': 10, 'speaker': 'Hablante 1', 'text': '...'}]
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Barra superior de herramientas del editor
        toolbar = QFrame()
        toolbar.setProperty("class", "card")
        tb_layout = QHBoxLayout(toolbar)
        tb_layout.setContentsMargins(12, 8, 12, 8)

        back_btn = QPushButton("← Transcribir Otro Archivo")
        back_btn.clicked.connect(self.back_requested.emit)
        tb_layout.addWidget(back_btn)

        title_lbl = QLabel("Revisión y Edición de Transcripción")
        title_lbl.setStyleSheet("font-weight: bold; font-size: 16px;")
        tb_layout.addWidget(title_lbl)

        tb_layout.addStretch()

        # Botón de Renombrado Global de Hablantes
        rename_btn = QPushButton("Renombrar Hablante...")
        rename_btn.setToolTip("Cambia el nombre de un hablante en TODA la transcripción de forma automática")
        rename_btn.clicked.connect(self.rename_speaker_globally)
        tb_layout.addWidget(rename_btn)

        layout.addWidget(toolbar)


        # Campo principal de texto editable
        self.text_editor = QTextEdit()
        self.text_editor.setStyleSheet("""
            QTextEdit {
                background-color: #0F172A;
                color: #F8FAFC;
                font-family: 'Segoe UI', system-ui, sans-serif;
                font-size: 14px;
                line-height: 1.6;
                padding: 16px;
                border: 1px solid #334155;
                border-radius: 8px;
            }
        """)
        layout.addWidget(self.text_editor)

        # Barra de acciones de exportación
        action_bar = QHBoxLayout()

        copy_btn = QPushButton("Copiar al Portapapeles")
        copy_btn.setObjectName("primary")
        copy_btn.clicked.connect(self.copy_to_clipboard)
        action_bar.addWidget(copy_btn)

        export_txt_btn = QPushButton("Exportar a TXT")
        export_txt_btn.setObjectName("success")
        export_txt_btn.clicked.connect(self.export_to_txt)
        action_bar.addWidget(export_txt_btn)

        export_md_btn = QPushButton("Exportar a Markdown (.md)")
        export_md_btn.setObjectName("success")
        export_md_btn.clicked.connect(self.export_to_md)
        action_bar.addWidget(export_md_btn)

        layout.addLayout(action_bar)

    def load_segments(self, segments: List[dict]):
        """Carga una lista de segmentos y formatea el editor."""
        self.segments_data = segments
        self._render_text()

    def add_segment_live(self, seg: dict):
        """Añade un segmento incremental durante la transcripción en vivo."""
        self.segments_data.append(seg)
        self._render_text()

    def _render_text(self):
        """Genera el texto estructurado en el editor con alto rendimiento."""
        blocks = []
        for seg in self.segments_data:
            ts_str = format_timestamp(seg.get('start', 0.0))
            speaker = seg.get('speaker', 'Hablante 1')
            text = seg.get('text', '').strip()
            
            block = f"{ts_str}\n{speaker}\n{text}\n"
            blocks.append(block)

        self.text_editor.setPlainText("\n".join(blocks))


    def rename_speaker_globally(self):
        """
        Permite al usuario renombrar cualquier hablante (ej: Hablante 1 -> Juan Pérez)
        y aplica la actualización a toda la transcripción de forma automática.
        """
        if not self.segments_data:
            QMessageBox.information(self, "Información", "No hay transcripción cargada para renombrar hablantes.")
            return

        # Obtener lista de hablantes únicos actuales
        speakers = sorted(list(set(s.get('speaker', 'Hablante 1') for s in self.segments_data)))
        
        if not speakers:
            return

        # 1. Seleccionar hablante a modificar
        speaker_to_change, ok1 = QInputDialog.getItem(
            self,
            "Renombrar Hablante Global",
            "Selecciona el hablante que deseas renombrar:",
            speakers,
            0,
            False
        )

        if not ok1 or not speaker_to_change:
            return

        # 2. Ingresar el nuevo nombre
        new_name, ok2 = QInputDialog.getText(
            self,
            "Nuevo Nombre",
            f"Ingresa el nuevo nombre para '{speaker_to_change}':",
            QLineEdit.Normal,
            speaker_to_change
        )

        if ok2 and new_name.strip():
            new_name = new_name.strip()
            count = 0
            for seg in self.segments_data:
                if seg.get('speaker') == speaker_to_change:
                    seg['speaker'] = new_name
                    count += 1

            self._render_text()
            QMessageBox.information(
                self,
                "Éxito",
                f"Se ha actualizado '{speaker_to_change}' a '{new_name}' en {count} bloques de la transcripción."
            )

    def copy_to_clipboard(self):
        """Copia todo el contenido actual del editor al portapapeles."""
        text = self.text_editor.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Advertencia", "El editor está vacío.")
            return
        
        clipboard = QGuiApplication.clipboard()
        clipboard.setText(text)
        QMessageBox.information(self, "Portapapeles", "Transcripción copiada al portapapeles correctamente.")

    def export_to_txt(self):
        """Exporta la transcripción como archivo .txt plano."""
        text = self.text_editor.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Advertencia", "No hay texto para exportar.")
            return

        last_dir = self.config_manager.last_folder
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar Transcripción a TXT",
            os.path.join(last_dir, "transcripcion.txt"),
            "Archivos de Texto (*.txt)"
        )

        if file_path:
            self.config_manager.last_folder = file_path
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(text)
            QMessageBox.information(self, "Exportación Completa", f"Archivo TXT guardado en:\n{file_path}")

    def export_to_md(self):
        """Exporta la transcripción como archivo Markdown (.md)."""
        text = self.text_editor.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Advertencia", "No hay texto para exportar.")
            return

        last_dir = self.config_manager.last_folder
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar Transcripción a Markdown",
            os.path.join(last_dir, "transcripcion.md"),
            "Archivos Markdown (*.md)"
        )

        if file_path:
            self.config_manager.last_folder = file_path
            
            # Formatear bonito en Markdown
            lines = text.split("\n")
            md_lines = ["# Transcripción de Audio\n"]
            
            i = 0
            while i < len(lines):
                line = lines[i].strip()
                if line.startswith("[") and line.endswith("]"):
                    ts = line
                    speaker = lines[i+1].strip() if i+1 < len(lines) else "Hablante"
                    content = lines[i+2].strip() if i+2 < len(lines) else ""
                    
                    md_lines.append(f"### {ts} - **{speaker}**")
                    md_lines.append(f"{content}\n")
                    i += 3
                else:
                    if line:
                        md_lines.append(line)
                    i += 1

            with open(file_path, "w", encoding="utf-8") as f:
                f.write("\n".join(md_lines))

            QMessageBox.information(self, "Exportación Completa", f"Archivo Markdown guardado en:\n{file_path}")
