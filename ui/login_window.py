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
        self.setFixedSize(380, 290)
        self.setModal(True)

        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(28, 24, 28, 24)

        title = QLabel(config.APP_TITLE)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setWordWrap(True)
        title.setStyleSheet("font-size: 14px; font-weight: bold; margin-bottom: 6px;")
        layout.addWidget(title)

        login_label = QLabel("Логин")
        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText("Введите логин")
        layout.addWidget(login_label)
        layout.addWidget(self.login_input)

        pass_label = QLabel("Пароль")
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Введите пароль")
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(pass_label)
        layout.addWidget(self.pass_input)

        self.error_label = QLabel("")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("color: #c62828; min-height: 20px;")
        layout.addWidget(self.error_label)

        self.login_button = QPushButton("Войти")
        self.login_button.setDefault(True)
        self.login_button.setMinimumHeight(34)
        self.login_button.clicked.connect(self._on_login)
        layout.addWidget(self.login_button)

        self.login_input.returnPressed.connect(self.pass_input.setFocus)
        self.pass_input.returnPressed.connect(self._on_login)

    def _on_login(self) -> None:
        login = self.login_input.text().strip()
        password = self.pass_input.text()

        if not login or not password:
            self.error_label.setText("Введите логин и пароль.")
            return

        self.error_label.setText("")
        self.login_button.setEnabled(False)
        try:
            user = db.authenticate(login, password)
        except pymysql.MySQLError as exc:
            self.error_label.setText(f"Ошибка подключения к БД: {exc.args[1] if len(exc.args) > 1 else exc}")
            self.login_button.setEnabled(True)
            return
        except Exception as exc:
            self.error_label.setText(f"Ошибка входа: {exc}")
            self.login_button.setEnabled(True)
            return
        finally:
            self.login_button.setEnabled(True)

        if user is None:
            self.error_label.setText("Неверный логин или пароль.")
            self.pass_input.clear()
            self.pass_input.setFocus()
            return

        self.user = user
        self.accept()
