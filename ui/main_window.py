import pymysql
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStatusBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import config
import db
from ui.dialogs import confirm_action, show_error

class MainWindow(QMainWindow):

    def __init__(self, user: dict, parent=None):
        super().__init__(parent)
        self.user = user
        self.is_admin = user.get("role_name") == "Администратор"
        self.logout_requested = False

        self.setWindowTitle(config.APP_TITLE)
        self.resize(1100, 680)
        self.setMinimumSize(960, 600)

        self._build_ui()
        self._load_initial_status()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(12, 10, 12, 10)
        main_layout.setSpacing(8)

        # Верхняя панель
        header = QHBoxLayout()
        user_info = QLabel(
            f"Пользователь: <b>{self.user['full_name']}</b> &nbsp;|&nbsp; "
            f"Роль: <b>{self.user['role_name']}</b>"
        )
        header.addWidget(user_info)
        header.addStretch()

        self.logout_btn = QPushButton("Выйти")
        self.logout_btn.clicked.connect(self._on_logout)
        header.addWidget(self.logout_btn)
        main_layout.addLayout(header)

        # Вкладки 
        self.tabs = QTabWidget()
        self.tabs.addTab(self._create_catalog_placeholder(), "Каталог товаров")
        self.tabs.addTab(
            self._create_placeholder("Касса (оформление чеков)", ""),
            "Касса",
        )

        # Разграничение прав
        if self.is_admin:
            self.tabs.addTab(
                self._create_placeholder("Поставки (накладные)", ""),
                "Поставки",
            )
            self.tabs.addTab(
                self._create_placeholder("Аналитика и отчеты", ""),
                "Аналитика и отчеты",
            )

        main_layout.addWidget(self.tabs)

        # Строка состояния
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Подключение к БД...")

    def _create_catalog_placeholder(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel("Каталог товаров")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)

        self.catalog_info_label = QLabel("Проверка соединения с таблицей product...")
        self.catalog_info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.catalog_info_label)

        role_note = (
            "Права администратора: полный доступ"
            if self.is_admin
            else "Права продавца: только чтение каталога"
        )
        note_label = QLabel(role_note)
        note_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note_label.setStyleSheet("color: #555555;")
        layout.addWidget(note_label)

        return widget

    def _create_placeholder(self, heading: str, text: str) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel(heading)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)

        subtitle = QLabel(text)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #555555;")
        layout.addWidget(subtitle)

        return widget

    def _load_initial_status(self) -> None:
        try:
            count = db.get_products_count(user_id=self.user["employee_id"])
            self.catalog_info_label.setText(f"Подключение успешно. Товаров в базе данных: {count}")
            self.status_bar.showMessage(f"БД подключена ({config.DB_NAME}) | Товаров в каталоге: {count}")
        except pymysql.MySQLError as exc:
            message = f"Не удалось прочитать данные из БД: {exc}"
            self.catalog_info_label.setText(message)
            self.status_bar.showMessage("Ошибка подключения к БД")
            show_error(self, message)

    def _on_logout(self) -> None:
        if confirm_action(self, "Вы действительно хотите выйти из учетной записи?"):
            self.logout_requested = True
            self.close()
