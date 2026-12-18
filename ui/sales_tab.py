from decimal import Decimal
import pymysql
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import db
from ui.dialogs import confirm_action, show_error

def _format_qty(val) -> str:
    d = Decimal(str(val))
    if d == d.to_integral_value():
        return str(int(d))
    return f"{d.normalize():.3f}".rstrip("0").rstrip(".")

def _format_money(val) -> str:
    return f"{Decimal(str(val)):,.2f} ₽".replace(",", " ").replace(".", ",")

class SalesTab(QWidget):
    def __init__(self, user: dict, on_data_changed=None, parent=None):
        super().__init__(parent)
        self.user = user
        self.is_admin = user.get("role_name") == "Администратор"
        self.on_data_changed = on_data_changed
        self.sales: list[dict] = []

        self._build_ui()
        self.load_sales()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по номеру чека или кассиру")
        self.search_input.setMinimumWidth(260)
        self.search_input.textChanged.connect(self.load_sales)
        toolbar.addWidget(self.search_input)

        self.status_filter = QComboBox()
        self.status_filter.addItem("Все статусы", None)
        self.status_filter.addItem("Проведённые", "active")
        self.status_filter.addItem("Отменённые", "cancelled")
        self.status_filter.currentIndexChanged.connect(self.load_sales)
        toolbar.addWidget(self.status_filter)

        toolbar.addStretch()

        self.cancel_btn = QPushButton("Отменить чек")
        self.cancel_btn.clicked.connect(self._on_cancel_sale)
        self.cancel_btn.setVisible(self.is_admin)
        toolbar.addWidget(self.cancel_btn)
        root.addLayout(toolbar)

        content = QHBoxLayout()
        content.setSpacing(14)

        self.sales_table = QTableWidget(0, 6)
        self.sales_table.setHorizontalHeaderLabels(
            ["№", "Дата", "Кассир", "Оплата", "Сумма", "Статус"]
        )
        self.sales_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.sales_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.sales_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.sales_table.setAlternatingRowColors(True)
        self.sales_table.verticalHeader().setVisible(False)
        self.sales_table.itemSelectionChanged.connect(self._on_sale_selected)

        sh = self.sales_table.horizontalHeader()
        sh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        sh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        sh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        sh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        sh.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        sh.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        content.addWidget(self.sales_table, stretch=3)

        items_box = QVBoxLayout()
        self.items_title = QLabel("<b>Состав чека</b>")
        items_box.addWidget(self.items_title)

        self.items_table = QTableWidget(0, 3)
        self.items_table.setHorizontalHeaderLabels(["Товар", "Кол-во", "Цена"])
        self.items_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.items_table.setAlternatingRowColors(True)
        self.items_table.verticalHeader().setVisible(False)
        ih = self.items_table.horizontalHeader()
        ih.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        ih.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        ih.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        items_box.addWidget(self.items_table)

        content.addLayout(items_box, stretch=2)
        root.addLayout(content)

    def load_sales(self) -> None:
        try:
            self.sales = db.get_sales(
                search=self.search_input.text(),
                status=self.status_filter.currentData(),
            )
        except pymysql.MySQLError as exc:
            show_error(self, f"Ошибка загрузки журнала чеков: {exc}")
            return

        self.sales_table.setRowCount(len(self.sales))
        for row, s in enumerate(self.sales):
            num_item = QTableWidgetItem(s["receipt_number"])
            num_item.setData(Qt.ItemDataRole.UserRole, s["sale_id"])

            dt_text = s["sold_at"].strftime("%d.%m.%Y %H:%M") if s["sold_at"] else ""
            date_item = QTableWidgetItem(dt_text)
            cashier_item = QTableWidgetItem(s["cashier_name"])
            pay_item = QTableWidgetItem(s["payment_name"])

            sum_item = QTableWidgetItem(_format_money(s["total_amount"]))
            sum_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            is_cancelled = bool(s["is_cancelled"])
            status_item = QTableWidgetItem("отменён" if is_cancelled else "проведён")
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if is_cancelled:
                status_item.setForeground(QColor("#b91c1c"))

            self.sales_table.setItem(row, 0, num_item)
            self.sales_table.setItem(row, 1, date_item)
            self.sales_table.setItem(row, 2, cashier_item)
            self.sales_table.setItem(row, 3, pay_item)
            self.sales_table.setItem(row, 4, sum_item)
            self.sales_table.setItem(row, 5, status_item)

        if self.sales:
            self.sales_table.selectRow(0)
        else:
            self.items_title.setText("<b>Состав чека</b>")
            self.items_table.setRowCount(0)

    def _get_selected_sale(self) -> dict | None:
        selected = self.sales_table.selectionModel().selectedRows()
        if not selected:
            return None
        item = self.sales_table.item(selected[0].row(), 0)
        if not item:
            return None
        sale_id = item.data(Qt.ItemDataRole.UserRole)
        return next((s for s in self.sales if s["sale_id"] == sale_id), None)

    def _on_sale_selected(self) -> None:
        sale = self._get_selected_sale()
        if not sale:
            self.items_title.setText("<b>Состав чека</b>")
            self.items_table.setRowCount(0)
            return

        self.items_title.setText(f"<b>Состав чека {sale['receipt_number']}</b>")
        try:
            items = db.get_sale_items(sale["sale_id"])
        except pymysql.MySQLError as exc:
            show_error(self, f"Ошибка загрузки состава чека: {exc}")
            return

        self.items_table.setRowCount(len(items))
        for row, it in enumerate(items):
            name_item = QTableWidgetItem(it["product_name"])
            qty_item = QTableWidgetItem(f"{_format_qty(it['quantity'])} {it['unit_symbol']}")
            qty_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            price_item = QTableWidgetItem(_format_money(it["sale_price"]))
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            self.items_table.setItem(row, 0, name_item)
            self.items_table.setItem(row, 1, qty_item)
            self.items_table.setItem(row, 2, price_item)

        if self.is_admin:
            self.cancel_btn.setEnabled(not bool(sale["is_cancelled"]))

    def _on_cancel_sale(self) -> None:
        sale = self._get_selected_sale()
        if not sale:
            show_error(self, "Выберите чек для отмены.")
            return
        if sale["is_cancelled"]:
            show_error(self, "Этот чек уже отменён.")
            return

        if not confirm_action(
            self,
            f"Отменить чек {sale['receipt_number']}? Остатки товаров вернутся на склад.",
        ):
            return

        try:
            db.cancel_sale(self.user["employee_id"], sale["sale_id"])
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            show_error(self, f"Не удалось отменить чек: {msg}")
            return

        if self.on_data_changed:
            self.on_data_changed(f"Чек {sale['receipt_number']} отменён, остатки возвращены на склад.")
        else:
            self.load_sales()
