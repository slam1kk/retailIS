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
from ui.cashier_tab import CashierTab
from ui.catalog_tab import CatalogTab
from ui.dialogs import confirm_action
from ui.sales_tab import SalesTab

class MainWindow(QMainWindow):
    def __init__(self, user: dict, parent=None):
        super().__init__(parent)
        self.user = user
        self.is_admin = user.get("role_name") == "Администратор"
        self.logout_requested = False

        self.setWindowTitle(config.APP_TITLE)
        self.resize(1280, 720)
        self.setMinimumSize(1024, 640)

        self._build_ui()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(10, 8, 10, 8)
        main_layout.setSpacing(0)

        self.tabs = QTabWidget()
        self.catalog_tab = CatalogTab(self.user)
        self.cashier_tab = CashierTab(self.user, on_data_changed=self._on_data_changed)
        self.sales_tab = SalesTab(self.user, on_data_changed=self._on_data_changed)
        self.tabs.addTab(self.catalog_tab, "Каталог товаров")
        self.tabs.addTab(self.cashier_tab, "Касса")
        self.tabs.addTab(self.sales_tab, "Журнал чеков")
        if self.is_admin:
            self.tabs.addTab(
                self._create_placeholder("Поставки", "Накладные и спецификации будут добавлены в коммите 4."),
                "Поставки",
            )
            self.tabs.addTab(
                self._create_placeholder(
                    "Справочники", "Категории, поставщики и сотрудники будут добавлены в коммите 4."
                ),
                "Справочники",
            )
            self.tabs.addTab(
                self._create_placeholder(
                    "Аналитика и отчеты", "Отчеты и экспорт будут добавлены в коммите 5."
                ),
                "Аналитика и отчеты",
            )

        corner = QWidget()
        corner_layout = QHBoxLayout(corner)
        corner_layout.setContentsMargins(8, 2, 4, 2)
        corner_layout.setSpacing(10)

        user_label = QLabel(f"{self.user['full_name']} · {self.user['role_name']}")
        user_label.setStyleSheet("color: #4b5563;")
        corner_layout.addWidget(user_label)

        logout_btn = QPushButton("Выйти")
        logout_btn.clicked.connect(self._on_logout)
        corner_layout.addWidget(logout_btn)
        self.tabs.setCornerWidget(corner, Qt.Corner.TopRightCorner)

        main_layout.addWidget(self.tabs)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage(f"БД подключена: {config.DB_NAME}")

    def _on_data_changed(self, message: str = "") -> None:
        self.catalog_tab.load_products()
        self.sales_tab.load_sales()
        if message:
            self.status_bar.showMessage(message, 5000)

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
        subtitle.setStyleSheet("color: #6b7280;")
        layout.addWidget(subtitle)
        return widget
    
    def _on_logout(self) -> None:
        if confirm_action(self, "Вы действительно хотите выйти из учетной записи?"):
            self.logout_requested = True
            self.close()
