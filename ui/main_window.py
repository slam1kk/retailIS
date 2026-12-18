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
from ui.analytics_tab import AnalyticsTab
from ui.cashier_tab import CashierTab
from ui.catalog_tab import CatalogTab
from ui.deliveries_tab import DeliveriesTab
from ui.dialogs import confirm_action
from ui.references_tab import ReferencesTab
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

        self.cashier_tab = CashierTab(self.user, on_data_changed=self._on_data_changed)
        self.catalog_tab = CatalogTab(
            self.user,
            on_catalog_changed=self.cashier_tab.reload_suggestions,
        )
        self.sales_tab = SalesTab(self.user, on_data_changed=self._on_data_changed)

        self.tabs.addTab(self.catalog_tab, "Каталог товаров")
        self.tabs.addTab(self.cashier_tab, "Касса")
        self.tabs.addTab(self.sales_tab, "Журнал чеков")

        if self.is_admin:
            self.deliveries_tab = DeliveriesTab(self.user, on_data_changed=self._on_data_changed)
            self.references_tab = ReferencesTab(
                self.user,
                on_categories_changed=self.catalog_tab.reload_all,
            )
            self.analytics_tab = AnalyticsTab(self.user)
            self.tabs.addTab(self.deliveries_tab, "Поставки")
            self.tabs.addTab(self.references_tab, "Справочники")
            self.tabs.addTab(self.analytics_tab, "Аналитика и отчеты")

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
        self.catalog_tab._update_completer()
        self.cashier_tab.reload_suggestions()
        self.sales_tab.load_sales()
        if message:
            self.status_bar.showMessage(message, 5000)

    def _on_logout(self) -> None:
        if confirm_action(self, "Вы действительно хотите выйти из учетной записи?"):
            self.logout_requested = True
            self.close()
