APP_QSS = """
QWidget {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
    color: #1f2937;
    background-color: #ffffff;
}

QMainWindow, QDialog {
    background-color: #ffffff;
}

QTabWidget::pane {
    border: 1px solid #d1d5db;
    top: -1px;
    background: #ffffff;
}

QTabBar::tab {
    padding: 8px 16px;
    border: 1px solid transparent;
    border-bottom: none;
    color: #4b5563;
    background: #f3f4f6;
    margin-right: 2px;
}

QTabBar::tab:selected {
    color: #111827;
    font-weight: bold;
    background: #ffffff;
    border-color: #d1d5db;
    border-bottom: 2px solid #2563eb;
}

QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {
    border: 1px solid #d1d5db;
    border-radius: 4px;
    padding: 5px 8px;
    background: #ffffff;
}

QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus {
    border-color: #2563eb;
}

QPushButton {
    border: 1px solid #d1d5db;
    border-radius: 4px;
    padding: 6px 14px;
    background: #ffffff;
    color: #1f2937;
}

QPushButton:hover {
    background: #f3f4f6;
}

QPushButton:disabled {
    color: #9ca3af;
    background: #f9fafb;
    border-color: #e5e7eb;
}

QPushButton#primaryButton {
    background-color: #2563eb;
    border-color: #2563eb;
    color: #ffffff;
    font-weight: bold;
}

QPushButton#primaryButton:hover {
    background-color: #1d4ed8;
}

QPushButton#primaryButton:disabled {
    background-color: #93c5fd;
    border-color: #93c5fd;
    color: #ffffff;
}

QTableWidget {
    border: 1px solid #d1d5db;
    gridline-color: #e5e7eb;
    selection-background-color: #dbeafe;
    selection-color: #111827;
    alternate-background-color: #f9fafb;
}

QHeaderView::section {
    background-color: #f3f4f6;
    color: #111827;
    font-weight: bold;
    padding: 6px 8px;
    border: none;
    border-bottom: 1px solid #d1d5db;
    border-right: 1px solid #e5e7eb;
}
"""
