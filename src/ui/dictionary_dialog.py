from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QListWidget, QListWidgetItem, QMessageBox
)
from PySide6.QtCore import Qt
from src.config import ConfigManager

class DictionaryDialog(QDialog):
    """Diálogo modal para gestionar el diccionario personal de términos frecuentes."""

    def __init__(self, config_manager: ConfigManager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.setWindowTitle("Diccionario Personal de Términos Frecuentes")
        self.resize(500, 450)
        self.setup_ui()
        self.load_words()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        header_label = QLabel("Diccionario Personal")
        header_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #F8FAFC;")
        layout.addWidget(header_label)

        sub_label = QLabel(
            "Añade nombres propios, marcas, siglas o palabras específicas.\n"
            "Whisper utilizará estos términos como contexto para mejorar drásticamente la precisión."
        )
        sub_label.setWordWrap(True)
        sub_label.setStyleSheet("color: #94A3B8; font-size: 12px;")
        layout.addWidget(sub_label)

        # Entrada de texto para nuevos términos
        input_layout = QHBoxLayout()
        self.word_input = QLineEdit()
        self.word_input.setPlaceholderText("Ejemplo: Pablo, OpenAI, Deepmind, Antigravity...")
        self.word_input.returnPressed.connect(self.add_word)
        input_layout.addWidget(self.word_input)

        add_btn = QPushButton("Añadir")
        add_btn.setObjectName("primary")
        add_btn.clicked.connect(self.add_word)
        input_layout.addWidget(add_btn)

        layout.addLayout(input_layout)

        # Lista de términos
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        # Botones inferiores
        bottom_layout = QHBoxLayout()
        
        remove_btn = QPushButton("Eliminar Seleccionado")
        remove_btn.setObjectName("danger")
        remove_btn.clicked.connect(self.remove_word)
        bottom_layout.addWidget(remove_btn)

        bottom_layout.addStretch()

        close_btn = QPushButton("Cerrar")
        close_btn.clicked.connect(self.accept)
        bottom_layout.addWidget(close_btn)

        layout.addLayout(bottom_layout)

    def load_words(self):
        self.list_widget.clear()
        words = self.config_manager.get_dictionary_words()
        for w in words:
            self.list_widget.addItem(QListWidgetItem(w))

    def add_word(self):
        text = self.word_input.text().strip()
        if not text:
            return

        # Soportar adición de múltiples términos separados por comas
        terms = [t.strip() for t in text.split(",") if t.strip()]
        added_count = 0
        for term in terms:
            if self.config_manager.add_dictionary_word(term):
                added_count += 1

        self.word_input.clear()
        self.load_words()

    def remove_word(self):
        current_item = self.list_widget.currentItem()
        if not current_item:
            QMessageBox.information(self, "Información", "Por favor, selecciona un término para eliminar.")
            return

        word = current_item.text()
        if self.config_manager.remove_dictionary_word(word):
            self.load_words()
