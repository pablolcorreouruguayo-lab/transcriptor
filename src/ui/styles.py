"""
Estilos visuales QSS personalizados (Sleek Dark Theme) para la interfaz PySide6.
"""

DARK_THEME_QSS = """
/* Reset y fondo general */
QMainWindow, QDialog {
    background-color: #0F172A;
    color: #F8FAFC;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    font-size: 14px;
}

QWidget {
    color: #F8FAFC;
}

/* Tarjetas y Contenedores */
QFrame[class="card"] {
    background-color: #1E293B;
    border-radius: 12px;
    border: 1px solid #334155;
    padding: 16px;
}

QFrame[class="drop-zone"] {
    background-color: #1E293B;
    border: 2px dashed #6366F1;
    border-radius: 16px;
    padding: 32px;
}

QFrame[class="drop-zone"]:hover {
    background-color: #26334D;
    border-color: #818CF8;
}

/* Etiquetas e Iconos */
QLabel[class="title"] {
    font-size: 22px;
    font-weight: 700;
    color: #F8FAFC;
}

QLabel[class="subtitle"] {
    font-size: 13px;
    color: #94A3B8;
}

QLabel[class="badge"] {
    background-color: #312E81;
    color: #A5B4FC;
    font-weight: 600;
    font-size: 12px;
    padding: 4px 10px;
    border-radius: 6px;
}

QLabel[class="hardware-info"] {
    font-size: 12px;
    color: #10B981;
    background-color: #064E3B;
    padding: 6px 12px;
    border-radius: 6px;
}

/* Botones principales */
QPushButton {
    background-color: #334155;
    color: #F8FAFC;
    font-weight: 600;
    border: 1px solid #475569;
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
}

QPushButton:hover {
    background-color: #475569;
    border-color: #64748B;
}

QPushButton:pressed {
    background-color: #1E293B;
}

QPushButton#primary {
    background-color: #4F46E5;
    color: #FFFFFF;
    border: none;
}

QPushButton#primary:hover {
    background-color: #6366F1;
}

QPushButton#primary:pressed {
    background-color: #3730A3;
}

QPushButton#danger {
    background-color: #991B1B;
    color: #FEE2E2;
    border: none;
}

QPushButton#danger:hover {
    background-color: #DC2626;
}

QPushButton#success {
    background-color: #059669;
    color: #FFFFFF;
    border: none;
}

QPushButton#success:hover {
    background-color: #10B981;
}

/* Barra de progreso */
QProgressBar {
    border: 1px solid #334155;
    border-radius: 8px;
    text-align: center;
    background-color: #0F172A;
    color: #F8FAFC;
    font-weight: 600;
    height: 24px;
}

QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4F46E5, stop:1 #10B981);
    border-radius: 7px;
}

/* Campos de entrada de texto y listas */
QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: #0F172A;
    border: 1px solid #334155;
    border-radius: 8px;
    color: #F8FAFC;
    padding: 8px 12px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 14px;
    selection-background-color: #4F46E5;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border-color: #6366F1;
}

QListWidget {
    background-color: #0F172A;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 4px;
}

QListWidget::item {
    padding: 8px;
    border-radius: 4px;
}

QListWidget::item:hover {
    background-color: #1E293B;
}

QListWidget::item:selected {
    background-color: #312E81;
    color: #F8FAFC;
}

/* Scrollbars personalizados */
QScrollBar:vertical {
    border: none;
    background-color: #0F172A;
    width: 10px;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background-color: #334155;
    border-radius: 5px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background-color: #475569;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""
