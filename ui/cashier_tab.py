from decimal import Decimal

import pymysql
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QCompleter,
    QDoubleSpinBox,
    QFrame,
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


class CashierTab(QWidget):
    def __init__(self, user: dict, on_data_changed=None, parent=None):
        super().__init__(parent)
        self.user = user
        self.on_data_changed = on_data_changed
        self.cart: list[dict] = []
        self.suggestion_map: dict[str, str] = {}

        self._build_ui()
        self.reload_payment_types()
        self.reload_suggestions()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(20)

        left = QVBoxLayout()
        left.setSpacing(10)

        left.addWidget(QLabel("<b>Поиск товара</b>"))

        search_row = QHBoxLayout()
        search_row.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по наименованию, артикулу или штрихкоду")
        self.search_input.returnPressed.connect(self._on_add_to_cart)
        search_row.addWidget(self.search_input, stretch=1)

        self.qty_input = QDoubleSpinBox()
        self.qty_input.setRange(0.001, 99999.0)
        self.qty_input.setDecimals(3)
        self.qty_input.setValue(1.0)
        self.qty_input.setFixedWidth(90)
        search_row.addWidget(self.qty_input)

        add_btn = QPushButton("В чек")
        add_btn.setObjectName("primaryButton")
        add_btn.clicked.connect(self._on_add_to_cart)
        search_row.addWidget(add_btn)

        left.addLayout(search_row)
        left.addWidget(QLabel("<b>Состав чека</b>"))

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Товар", "Цена", "Кол-во", "Сумма", ""])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(4, 42)
        left.addWidget(self.table)

        root.addLayout(left, stretch=3)

        right_panel = QFrame()
        right_panel.setFixedWidth(280)
        right = QVBoxLayout(right_panel)
        right.setContentsMargins(10, 4, 4, 4)
        right.setSpacing(10)

        right.addWidget(QLabel("К оплате"))
        self.total_label = QLabel("0,00 ₽")
        self.total_label.setStyleSheet("font-size: 28px; font-weight: bold; color: #111827;")
        right.addWidget(self.total_label)

        right.addSpacing(8)
        right.addWidget(QLabel("Тип оплаты"))
        self.payment_combo = QComboBox()
        right.addWidget(self.payment_combo)

        right.addSpacing(8)
        btn_row = QHBoxLayout()
        self.checkout_btn = QPushButton("Провести чек")
        self.checkout_btn.setObjectName("primaryButton")
        self.checkout_btn.setMinimumHeight(36)
        self.checkout_btn.clicked.connect(self._on_checkout)
        btn_row.addWidget(self.checkout_btn)

        clear_btn = QPushButton("Очистить")
        clear_btn.setMinimumHeight(36)
        clear_btn.clicked.connect(self._on_clear)
        btn_row.addWidget(clear_btn)
        right.addLayout(btn_row)

        cashier_label = QLabel(f"Кассир: {self.user['full_name']}")
        cashier_label.setStyleSheet("color: #6b7280; font-size: 12px;")
        cashier_label.setWordWrap(True)
        right.addWidget(cashier_label)

        right.addStretch()
        root.addWidget(right_panel)

    def reload_payment_types(self) -> None:
        try:
            payment_types = db.get_payment_types()
        except pymysql.MySQLError as exc:
            show_error(self, f"Не удалось загрузить типы оплаты: {exc}")
            return

        self.payment_combo.clear()
        for pt in payment_types:
            self.payment_combo.addItem(pt["payment_name"], pt["payment_type_id"])

    def reload_suggestions(self) -> None:
        try:
            products = db.get_products()
        except pymysql.MySQLError:
            return

        labels = []
        self.suggestion_map = {}
        for p in products:
            label = (
                f"{p['product_name']} · {p['article']} · "
                f"{_format_money(p['retail_price'])} (ост. {_format_qty(p['stock_qty'])} {p['unit_symbol']})"
            )
            labels.append(label)
            self.suggestion_map[label] = p["article"]

        completer = QCompleter(labels, self.search_input)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setMaxVisibleItems(10)
        completer.activated.connect(self._on_suggestion_picked)
        self.search_input.setCompleter(completer)

    def _on_suggestion_picked(self, text: str) -> None:
        article = self.suggestion_map.get(text)
        if article:
            QTimer.singleShot(0, lambda: self.search_input.setText(article))

    def _on_add_to_cart(self) -> None:
        query = self.search_input.text().strip()
        query = self.suggestion_map.get(query, query)
        if not query:
            show_error(self, "Введите наименование, артикул или штрихкод товара.")
            return

        qty = Decimal(f"{self.qty_input.value():.3f}")
        try:
            product = db.find_product_for_sale(query)
        except pymysql.MySQLError as exc:
            show_error(self, f"Ошибка поиска товара в БД: {exc}")
            return

        if not product:
            show_error(self, f"Товар по запросу «{query}» не найден.")
            return

        stock = Decimal(str(product["stock_qty"]))
        existing = next((c for c in self.cart if c["product_id"] == product["product_id"]), None)
        already_in_cart = existing["quantity"] if existing else Decimal("0")
        requested_total = already_in_cart + qty

        if requested_total > stock:
            show_error(
                self,
                f"Недостаточно товара на складе. «{product['product_name']}»: "
                f"доступно {_format_qty(stock)} {product['unit_symbol']}, "
                f"запрошено {_format_qty(requested_total)} {product['unit_symbol']}.",
            )
            return

        if existing:
            existing["quantity"] = requested_total
        else:
            self.cart.append(
                {
                    "product_id": product["product_id"],
                    "product_name": product["product_name"],
                    "retail_price": Decimal(str(product["retail_price"])),
                    "quantity": qty,
                    "unit_symbol": product["unit_symbol"],
                }
            )

        self.search_input.clear()
        self.qty_input.setValue(1.0)
        self.search_input.setFocus()
        self._refresh_cart_table()

    def _remove_row(self, product_id: int) -> None:
        self.cart = [c for c in self.cart if c["product_id"] != product_id]
        self._refresh_cart_table()

    def _refresh_cart_table(self) -> None:
        self.table.setRowCount(len(self.cart))
        total = Decimal("0.00")

        for row, item in enumerate(self.cart):
            line_sum = (item["quantity"] * item["retail_price"]).quantize(Decimal("0.01"))
            total += line_sum

            name_item = QTableWidgetItem(item["product_name"])
            price_item = QTableWidgetItem(_format_money(item["retail_price"]))
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            qty_item = QTableWidgetItem(_format_qty(item["quantity"]))
            qty_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            sum_item = QTableWidgetItem(_format_money(line_sum))
            sum_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            self.table.setItem(row, 0, name_item)
            self.table.setItem(row, 1, price_item)
            self.table.setItem(row, 2, qty_item)
            self.table.setItem(row, 3, sum_item)

            rm_btn = QPushButton("×")
            rm_btn.setStyleSheet("padding: 0px; font-weight: bold;")
            rm_btn.setFixedWidth(32)
            pid = item["product_id"]
            rm_btn.clicked.connect(lambda _, p_id=pid: self._remove_row(p_id))
            self.table.setCellWidget(row, 4, rm_btn)

        self.table.resizeColumnToContents(3)
        self.total_label.setText(_format_money(total))

    def _on_clear(self) -> None:
        if not self.cart:
            return
        if confirm_action(self, "Очистить текущий состав чека?"):
            self.cart.clear()
            self._refresh_cart_table()

    def _on_checkout(self) -> None:
        if not self.cart:
            show_error(self, "Добавьте хотя бы один товар в чек.")
            return
        payment_type_id = self.payment_combo.currentData()
        if payment_type_id is None:
            show_error(self, "Выберите тип оплаты.")
            return

        try:
            receipt_number = db.create_sale(self.user["employee_id"], int(payment_type_id), self.cart)
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            show_error(self, f"Не удалось провести чек: {msg}")
            return

        self.cart.clear()
        self._refresh_cart_table()
        self.reload_suggestions()
        if self.on_data_changed:
            self.on_data_changed(f"Чек {receipt_number} успешно проведен.")
