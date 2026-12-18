from datetime import datetime
from decimal import Decimal

import pymysql
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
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

class DeliveryDialog(QDialog):
    def __init__(self, suppliers: list[dict], products: list[dict], parent=None):
        super().__init__(parent)
        self.items: list[dict] = []
        self.products = products

        self.setWindowTitle("Новая накладная")
        self.resize(620, 460)
        self.setModal(True)

        self._build_ui(suppliers, products)

    def _build_ui(self, suppliers: list[dict], products: list[dict]) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        form = QFormLayout()
        self.invoice_input = QLineEdit(f"ПН-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        form.addRow("Номер накладной:", self.invoice_input)

        self.supplier_combo = QComboBox()
        for s in suppliers:
            self.supplier_combo.addItem(s["supplier_name"], s["supplier_id"])
        form.addRow("Поставщик:", self.supplier_combo)
        layout.addLayout(form)

        add_row = QHBoxLayout()
        self.product_combo = QComboBox()
        for p in products:
            self.product_combo.addItem(f"{p['product_name']} ({p['article']})", p["product_id"])
        add_row.addWidget(self.product_combo, stretch=1)

        self.qty_input = QDoubleSpinBox()
        self.qty_input.setRange(0.001, 999999.0)
        self.qty_input.setDecimals(3)
        self.qty_input.setValue(10.0)
        self.qty_input.setPrefix("Кол-во: ")
        add_row.addWidget(self.qty_input)

        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0.0, 9999999.99)
        self.price_input.setDecimals(2)
        self.price_input.setSuffix(" ₽")
        self.price_input.setPrefix("Цена: ")
        add_row.addWidget(self.price_input)

        add_btn = QPushButton("Добавить")
        add_btn.clicked.connect(self._on_add_item)
        add_row.addWidget(add_btn)
        layout.addLayout(add_row)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Товар", "Кол-во", "Закупочная цена", "Сумма", ""])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(4, 42)
        layout.addWidget(self.table)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton("Сохранить")
        save_btn.setObjectName("primaryButton")
        save_btn.clicked.connect(self._on_save)
        buttons.addWidget(cancel_btn)
        buttons.addWidget(save_btn)
        layout.addLayout(buttons)

    def _on_add_item(self) -> None:
        product_id = self.product_combo.currentData()
        if product_id is None:
            return
        product = next((p for p in self.products if p["product_id"] == product_id), None)
        if not product:
            return

        qty = Decimal(f"{self.qty_input.value():.3f}")
        price = Decimal(f"{self.price_input.value():.2f}")

        existing = next((i for i in self.items if i["product_id"] == product_id), None)
        if existing:
            existing["quantity"] += qty
            existing["purchase_price"] = price
        else:
            self.items.append(
                {
                    "product_id": product_id,
                    "product_name": product["product_name"],
                    "quantity": qty,
                    "purchase_price": price,
                }
            )
        self._refresh_table()

    def _remove_item(self, product_id: int) -> None:
        self.items = [i for i in self.items if i["product_id"] != product_id]
        self._refresh_table()

    def _refresh_table(self) -> None:
        self.table.setRowCount(len(self.items))
        for row, item in enumerate(self.items):
            line_sum = (item["quantity"] * item["purchase_price"]).quantize(Decimal("0.01"))
            self.table.setItem(row, 0, QTableWidgetItem(item["product_name"]))

            qty_item = QTableWidgetItem(_format_qty(item["quantity"]))
            qty_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row, 1, qty_item)

            price_item = QTableWidgetItem(_format_money(item["purchase_price"]))
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row, 2, price_item)

            sum_item = QTableWidgetItem(_format_money(line_sum))
            sum_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row, 3, sum_item)

            rm_btn = QPushButton("×")
            rm_btn.setFixedWidth(30)
            pid = item["product_id"]
            rm_btn.clicked.connect(lambda _, p_id=pid: self._remove_item(p_id))
            self.table.setCellWidget(row, 4, rm_btn)

    def _on_save(self) -> None:
        if not self.invoice_input.text().strip():
            show_error(self, "Введите номер накладной.")
            return
        if self.supplier_combo.currentData() is None:
            show_error(self, "Выберите поставщика (добавьте его во вкладке «Справочники»).")
            return
        if not self.items:
            show_error(self, "Добавьте хотя бы одну позицию в спецификацию.")
            return
        self.accept()

    def get_data(self) -> tuple[str, int, list[dict]]:
        return (
            self.invoice_input.text().strip(),
            int(self.supplier_combo.currentData()),
            self.items,
        )

class DeliveriesTab(QWidget):
    def __init__(self, user: dict, on_data_changed=None, parent=None):
        super().__init__(parent)
        self.user = user
        self.on_data_changed = on_data_changed
        self.deliveries: list[dict] = []

        self._build_ui()
        self.load_deliveries()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        create_btn = QPushButton("Создать накладную")
        create_btn.clicked.connect(self._on_create)
        toolbar.addWidget(create_btn)

        self.post_btn = QPushButton("Провести")
        self.post_btn.clicked.connect(self._on_post)
        toolbar.addWidget(self.post_btn)

        self.cancel_btn = QPushButton("Отменить")
        self.cancel_btn.clicked.connect(self._on_cancel)
        toolbar.addWidget(self.cancel_btn)

        toolbar.addStretch()
        root.addLayout(toolbar)

        root.addWidget(QLabel("<b>Журнал накладных</b>"))

        self.deliveries_table = QTableWidget(0, 5)
        self.deliveries_table.setHorizontalHeaderLabels(
            ["Номер", "Дата", "Поставщик", "Сумма", "Статус"]
        )
        self.deliveries_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.deliveries_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.deliveries_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.deliveries_table.setAlternatingRowColors(True)
        self.deliveries_table.verticalHeader().setVisible(False)
        self.deliveries_table.itemSelectionChanged.connect(self._on_delivery_selected)

        dh = self.deliveries_table.horizontalHeader()
        dh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        dh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        dh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        dh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        dh.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        root.addWidget(self.deliveries_table, stretch=1)

        self.spec_title = QLabel("<b>Спецификация</b>")
        root.addWidget(self.spec_title)

        self.items_table = QTableWidget(0, 4)
        self.items_table.setHorizontalHeaderLabels(["Товар", "Кол-во", "Закупочная цена", "Сумма"])
        self.items_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.items_table.setAlternatingRowColors(True)
        self.items_table.verticalHeader().setVisible(False)

        ih = self.items_table.horizontalHeader()
        ih.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        ih.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        ih.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        ih.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        root.addWidget(self.items_table, stretch=1)

    def load_deliveries(self) -> None:
        try:
            self.deliveries = db.get_deliveries()
        except pymysql.MySQLError as exc:
            show_error(self, f"Ошибка загрузки поставок: {exc}")
            return

        self.deliveries_table.setRowCount(len(self.deliveries))
        for row, d in enumerate(self.deliveries):
            num_item = QTableWidgetItem(d["invoice_number"])
            num_item.setData(Qt.ItemDataRole.UserRole, d["delivery_id"])

            dt_text = d["delivered_at"].strftime("%d.%m.%Y %H:%M") if d["delivered_at"] else ""
            date_item = QTableWidgetItem(dt_text)
            sup_item = QTableWidgetItem(d["supplier_name"])

            sum_item = QTableWidgetItem(_format_money(d["total_amount"]))
            sum_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            status_item = QTableWidgetItem(d["status_name"].lower())
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.deliveries_table.setItem(row, 0, num_item)
            self.deliveries_table.setItem(row, 1, date_item)
            self.deliveries_table.setItem(row, 2, sup_item)
            self.deliveries_table.setItem(row, 3, sum_item)
            self.deliveries_table.setItem(row, 4, status_item)

        if self.deliveries:
            self.deliveries_table.selectRow(0)
        else:
            self.spec_title.setText("<b>Спецификация</b>")
            self.items_table.setRowCount(0)

    def _get_selected_delivery(self) -> dict | None:
        selected = self.deliveries_table.selectionModel().selectedRows()
        if not selected:
            return None
        item = self.deliveries_table.item(selected[0].row(), 0)
        if not item:
            return None
        delivery_id = item.data(Qt.ItemDataRole.UserRole)
        return next((d for d in self.deliveries if d["delivery_id"] == delivery_id), None)

    def _on_delivery_selected(self) -> None:
        delivery = self._get_selected_delivery()
        if not delivery:
            self.spec_title.setText("<b>Спецификация</b>")
            self.items_table.setRowCount(0)
            return

        self.spec_title.setText(f"<b>Спецификация {delivery['invoice_number']}</b>")
        try:
            items = db.get_delivery_items(delivery["delivery_id"])
        except pymysql.MySQLError as exc:
            show_error(self, f"Ошибка загрузки спецификации: {exc}")
            return

        self.items_table.setRowCount(len(items))
        for row, it in enumerate(items):
            self.items_table.setItem(row, 0, QTableWidgetItem(it["product_name"]))

            qty_item = QTableWidgetItem(f"{_format_qty(it['quantity'])} {it['unit_symbol']}")
            qty_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.items_table.setItem(row, 1, qty_item)

            price_item = QTableWidgetItem(_format_money(it["purchase_price"]))
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.items_table.setItem(row, 2, price_item)

            sum_item = QTableWidgetItem(_format_money(it["line_sum"]))
            sum_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.items_table.setItem(row, 3, sum_item)

        self.post_btn.setEnabled(delivery["status_name"] == "В обработке")
        self.cancel_btn.setEnabled(delivery["status_name"] != "Отменена")

    def _on_create(self) -> None:
        try:
            suppliers = db.get_suppliers()
            products = db.get_products()
        except pymysql.MySQLError as exc:
            show_error(self, f"Не удалось загрузить данные для накладной: {exc}")
            return

        if not suppliers:
            show_error(self, "Сначала добавьте хотя бы одного поставщика во вкладке «Справочники».")
            return
        if not products:
            show_error(self, "В каталоге нет товаров.")
            return

        dialog = DeliveryDialog(suppliers, products, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        invoice_number, supplier_id, items = dialog.get_data()
        try:
            db.create_delivery(self.user["employee_id"], invoice_number, supplier_id, items)
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            show_error(self, f"Не удалось создать накладную: {msg}")
            return

        self.load_deliveries()
        if self.on_data_changed:
            self.on_data_changed(f"Накладная {invoice_number} создана.")

    def _on_post(self) -> None:
        delivery = self._get_selected_delivery()
        if not delivery:
            return
        if delivery["status_name"] != "В обработке":
            show_error(self, "Провести можно только накладную со статусом «В обработке».")
            return

        if not confirm_action(
            self,
            f"Провести накладную {delivery['invoice_number']}? Остатки товаров будут увеличены на количество из спецификации.",
        ):
            return

        try:
            db.set_delivery_status(self.user["employee_id"], delivery["delivery_id"], "Проведена")
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            show_error(self, f"Не удалось провести накладную: {msg}")
            return

        self.load_deliveries()
        if self.on_data_changed:
            self.on_data_changed(f"Накладная {delivery['invoice_number']} проведена.")

    def _on_cancel(self) -> None:
        delivery = self._get_selected_delivery()
        if not delivery:
            return
        if delivery["status_name"] == "Отменена":
            return

        if not confirm_action(
            self,
            f"Отменить накладную {delivery['invoice_number']}?",
        ):
            return

        try:
            db.set_delivery_status(self.user["employee_id"], delivery["delivery_id"], "Отменена")
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            show_error(self, f"Не удалось отменить накладную: {msg}")
            return

        self.load_deliveries()
        if self.on_data_changed:
            self.on_data_changed(f"Накладная {delivery['invoice_number']} отменена.")
