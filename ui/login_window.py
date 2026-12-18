import pymysql
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

import config
import db

class LoginWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.user: dict | None = None

        self.setWindowTitle("Авторизация")
        self.setFixedSize(400, 340)
        self.setModal(True)

        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(28, 22, 28, 20)

        title = QLabel(config.APP_TITLE)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setWordWrap(True)
        title.setStyleSheet("font-size: 14px; font-weight: bold; margin-bottom: 4px;")
        layout.addWidget(title)

        layout.addWidget(QLabel("Логин"))
        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText("Введите логин")
        layout.addWidget(self.login_input)

        layout.addWidget(QLabel("Пароль"))
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Введите пароль")
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.pass_input)

        self.error_label = QLabel("")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("color: #c62828; min-height: 20px;")
        layout.addWidget(self.error_label)

        self.login_button = QPushButton("Войти")
        self.login_button.setObjectName("primaryButton")
        self.login_button.setDefault(True)
        self.login_button.setMinimumHeight(34)
        self.login_button.clicked.connect(self._on_login)
        layout.addWidget(self.login_button)
        self.demo_seller_button = QPushButton("Войти как продавец")
        self.demo_seller_button.setMinimumHeight(32)
        self.demo_seller_button.clicked.connect(self._on_demo_seller)
        layout.addWidget(self.demo_seller_button)

        hint = QLabel("Учебные записи: admin / admin123, seller / seller123")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet("color: #6b7280; font-size: 11px;")
        layout.addWidget(hint)

        self.login_input.returnPressed.connect(self.pass_input.setFocus)
        self.pass_input.returnPressed.connect(self._on_login)

    def _on_demo_seller(self) -> None:
        self.login_input.setText("seller")
        self.pass_input.setText("seller123")
        self._on_login()

    def _on_login(self) -> None:
        login = self.login_input.text().strip()
        password = self.pass_input.text()

        if not login or not password:
            self.error_label.setText("Введите логин и пароль.")
            return
        
        self.error_label.setText("")
        self.login_button.setEnabled(False)
        self.demo_seller_button.setEnabled(False)
        try:
            user = db.authenticate(login, password)
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            self.error_label.setText(f"Ошибка подключения к БД: {msg}")
            return
        except Exception as exc:
            self.error_label.setText(f"Ошибка входа: {exc}")
            return
        finally:
            self.login_button.setEnabled(True)
            self.demo_seller_button.setEnabled(True)

        if user is None:
            self.error_label.setText("Неверный логин или пароль.")
            self.pass_input.clear()
            self.pass_input.setFocus()
            return
        
        self.user = user
        self.accept()
