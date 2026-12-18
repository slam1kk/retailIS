import csv
import re
from decimal import Decimal

import pymysql
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QCompleter,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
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


def _format_price(val) -> str:
    return f"{Decimal(str(val)):,.2f} ₽".replace(",", " ").replace(".", ",")


class ProductDialog(QDialog):
    def __init__(self, categories: list[dict], units: list[dict], product: dict | None = None, parent=None):
        super().__init__(parent)
        self.product = product
        self.setWindowTitle("Редактирование товара" if product else "Новый товар")
        self.setFixedWidth(440)
        self.setModal(True)

        self._build_ui(categories, units)
        if product:
            self._fill_form(product)

    def _build_ui(self, categories: list[dict], units: list[dict]) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self.article_input = QLineEdit()
        self.article_input.setPlaceholderText("Например, M-2001")
        form.addRow("Артикул:", self.article_input)

        self.barcode_input = QLineEdit()
        self.barcode_input.setPlaceholderText("13 цифр (EAN-13)")
        self.barcode_input.setMaxLength(13)
        form.addRow("Штрихкод (EAN-13):", self.barcode_input)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Наименование товара")
        form.addRow("Наименование:", self.name_input)

        self.category_combo = QComboBox()
        for cat in categories:
            self.category_combo.addItem(cat["category_name"], cat["category_id"])
        form.addRow("Категория:", self.category_combo)

        self.unit_combo = QComboBox()
        for unit in units:
            self.unit_combo.addItem(f"{unit['unit_symbol']} ({unit['unit_name']})", unit["unit_id"])
        form.addRow("Единица измерения:", self.unit_combo)

        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0.0, 9999999.99)
        self.price_input.setDecimals(2)
        self.price_input.setSuffix(" ₽")
        form.addRow("Розничная цена:", self.price_input)

        self.min_stock_input = QDoubleSpinBox()
        self.min_stock_input.setRange(0.0, 999999.999)
        self.min_stock_input.setDecimals(3)
        form.addRow("Минимальный лимит:", self.min_stock_input)

        self.stock_input = QDoubleSpinBox()
        self.stock_input.setRange(0.0, 999999.999)
        self.stock_input.setDecimals(3)
        stock_label = "Остаток на складе:" if self.product else "Начальный остаток:"
        form.addRow(stock_label, self.stock_input)

        layout.addLayout(form)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton("Сохранить")
        save_btn.setObjectName("primaryButton")
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._on_save)
        buttons.addWidget(cancel_btn)
        buttons.addWidget(save_btn)
        layout.addLayout(buttons)

    def _fill_form(self, product: dict) -> None:
        self.article_input.setText(product["article"])
        self.barcode_input.setText(product["barcode"])
        self.name_input.setText(product["product_name"])
        self.price_input.setValue(float(product["retail_price"]))
        self.min_stock_input.setValue(float(product["min_stock"]))
        self.stock_input.setValue(float(product["stock_qty"]))

        cat_idx = self.category_combo.findData(product["category_id"])
        if cat_idx >= 0:
            self.category_combo.setCurrentIndex(cat_idx)

        unit_idx = self.unit_combo.findData(product["unit_id"])
        if unit_idx >= 0:
            self.unit_combo.setCurrentIndex(unit_idx)

    def _on_save(self) -> None:
        article = self.article_input.text().strip()
        barcode = self.barcode_input.text().strip()
        name = self.name_input.text().strip()

        if not article or not name:
            show_error(self, "Заполните поля «Артикул» и «Наименование».")
            return
        if not re.fullmatch(r"\d{13}", barcode):
            show_error(self, "Штрихкод должен состоять ровно из 13 цифр (EAN-13).")
            return
        if self.category_combo.currentData() is None or self.unit_combo.currentData() is None:
            show_error(self, "Выберите категорию и единицу измерения.")
            return

        self.accept()

    def get_data(self) -> dict:
        return {
            "article": self.article_input.text().strip(),
            "barcode": self.barcode_input.text().strip(),
            "product_name": self.name_input.text().strip(),
            "retail_price": Decimal(f"{self.price_input.value():.2f}"),
            "stock_qty": Decimal(f"{self.stock_input.value():.3f}"),
            "min_stock": Decimal(f"{self.min_stock_input.value():.3f}"),
            "category_id": int(self.category_combo.currentData()),
            "unit_id": int(self.unit_combo.currentData()),
        }


class NumericTableItem(QTableWidgetItem):
    def __init__(self, text: str, sort_value: float):
        super().__init__(text)
        self._sort_value = sort_value

    def __lt__(self, other) -> bool:
        if isinstance(other, NumericTableItem):
            return self._sort_value < other._sort_value
        return super().__lt__(other)


class CatalogTab(QWidget):
    def __init__(self, user: dict, on_catalog_changed=None, parent=None):
        super().__init__(parent)
        self.user = user
        self.is_admin = user.get("role_name") == "Администратор"
        self.on_catalog_changed = on_catalog_changed
        self.products: list[dict] = []
        self.categories: list[dict] = []
        self.units: list[dict] = []
        self.suggestion_map: dict[str, str] = {}

        self._build_ui()
        self.reload_all()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 10)
        layout.setSpacing(10)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по наименованию или артикулу")
        self.search_input.setMinimumWidth(280)
        self.search_input.textChanged.connect(self.load_products)
        toolbar.addWidget(self.search_input)

        self.category_filter = QComboBox()
        self.category_filter.setMinimumWidth(190)
        self.category_filter.currentIndexChanged.connect(self.load_products)
        toolbar.addWidget(self.category_filter)

        toolbar.addStretch()

        self.export_btn = QPushButton("Экспорт")
        self.export_btn.clicked.connect(self._on_export)
        toolbar.addWidget(self.export_btn)

        self.add_btn = QPushButton("Добавить")
        self.edit_btn = QPushButton("Изменить")
        self.delete_btn = QPushButton("Удалить")

        self.add_btn.clicked.connect(self._on_add)
        self.edit_btn.clicked.connect(self._on_edit)
        self.delete_btn.clicked.connect(self._on_delete)

        self.add_btn.setEnabled(self.is_admin)
        self.edit_btn.setEnabled(self.is_admin)
        self.delete_btn.setEnabled(self.is_admin)

        toolbar.addWidget(self.add_btn)
        toolbar.addWidget(self.edit_btn)
        toolbar.addWidget(self.delete_btn)
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Артикул", "Наименование", "Категория", "Цена", "Остаток", "Статус"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(True)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)

        if self.is_admin:
            self.table.doubleClicked.connect(self._on_edit)

        layout.addWidget(self.table)

        self.footer_label = QLabel("")
        self.footer_label.setStyleSheet("color: #6b7280; font-size: 12px;")
        layout.addWidget(self.footer_label)

    def _update_completer(self) -> None:
        try:
            all_products = db.get_products()
        except pymysql.MySQLError:
            return

        labels = []
        self.suggestion_map = {}
        for p in all_products:
            label = f"{p['product_name']} — {p['article']}"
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

    def reload_all(self) -> None:
        try:
            self.categories = db.get_categories()
            self.units = db.get_units()
        except pymysql.MySQLError as exc:
            show_error(self, f"Не удалось загрузить справочники из БД: {exc}")
            return

        current_cat = self.category_filter.currentData()
        self.category_filter.blockSignals(True)
        self.category_filter.clear()
        self.category_filter.addItem("Все категории", None)
        for cat in self.categories:
            self.category_filter.addItem(cat["category_name"], cat["category_id"])
        idx = self.category_filter.findData(current_cat)
        if idx >= 0:
            self.category_filter.setCurrentIndex(idx)
        self.category_filter.blockSignals(False)

        self.load_products()
        self._update_completer()

    def load_products(self) -> None:
        raw_search = self.search_input.text().strip()
        search = self.suggestion_map.get(raw_search, raw_search)
        category_id = self.category_filter.currentData()
        try:
            self.products = db.get_products(search=search, category_id=category_id)
        except pymysql.MySQLError as exc:
            show_error(self, f"Ошибка загрузки каталога товаров: {exc}")
            return

        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(self.products))

        for row, p in enumerate(self.products):
            article_item = QTableWidgetItem(p["article"])
            article_item.setData(Qt.ItemDataRole.UserRole, p["product_id"])

            name_item = QTableWidgetItem(p["product_name"])
            cat_item = QTableWidgetItem(p["category_name"])

            price_item = NumericTableItem(_format_price(p["retail_price"]), float(p["retail_price"]))
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            qty_text = f"{_format_qty(p['stock_qty'])} {p['unit_symbol']}"
            qty_item = NumericTableItem(qty_text, float(p["stock_qty"]))
            qty_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            is_deficit = Decimal(str(p["stock_qty"])) <= Decimal(str(p["min_stock"]))
            status_item = QTableWidgetItem("дефицит" if is_deficit else "")
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if is_deficit:
                status_item.setForeground(QColor("#b91c1c"))

            self.table.setItem(row, 0, article_item)
            self.table.setItem(row, 1, name_item)
            self.table.setItem(row, 2, cat_item)
            self.table.setItem(row, 3, price_item)
            self.table.setItem(row, 4, qty_item)
            self.table.setItem(row, 5, status_item)

        self.table.setSortingEnabled(True)

        if self.is_admin:
            self.footer_label.setText(f"Найдено позиций: {len(self.products)}")
        else:
            self.footer_label.setText(
                "Роль «Продавец»: каталог доступен только для чтения, кнопки изменения деактивированы"
            )

    def _on_export(self) -> None:
        if not self.products:
            show_error(self, "Нет товаров для экспорта.")
            return

        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Экспорт каталога товаров",
            "каталог_товаров.xlsx",
            "Excel (*.xlsx);;CSV (*.csv)",
        )
        if not file_path:
            return

        headers = ["Артикул", "Наименование", "Категория", "Цена", "Остаток", "Статус"]
        export_rows = []
        for p in self.products:
            is_deficit = Decimal(str(p["stock_qty"])) <= Decimal(str(p["min_stock"]))
            export_rows.append(
                [
                    p["article"],
                    p["product_name"],
                    p["category_name"],
                    _format_price(p["retail_price"]),
                    f"{_format_qty(p['stock_qty'])} {p['unit_symbol']}",
                    "дефицит" if is_deficit else "",
                ]
            )

        try:
            if file_path.lower().endswith(".csv") or (
                "CSV" in selected_filter and not file_path.lower().endswith(".xlsx")
            ):
                with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f, delimiter=";")
                    writer.writerow(headers)
                    writer.writerows(export_rows)
            else:
                import openpyxl

                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = "Каталог"
                ws.append(headers)
                for row in export_rows:
                    ws.append(row)
                wb.save(file_path)
            self.footer_label.setText(f"Каталог экспортирован: {file_path}")
        except ImportError:
            show_error(self, "Для экспорта в Excel установите пакет openpyxl или выберите формат CSV.")
        except Exception as exc:
            show_error(self, f"Не удалось сохранить файл: {exc}")

    def _get_selected_product(self) -> dict | None:
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            return None
        row = selected_rows[0].row()
        item = self.table.item(row, 0)
        if not item:
            return None
        product_id = item.data(Qt.ItemDataRole.UserRole)
        for p in self.products:
            if p["product_id"] == product_id:
                return p
        return None

    def _on_add(self) -> None:
        dialog = ProductDialog(self.categories, self.units, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            db.create_product(self.user["employee_id"], dialog.get_data())
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            show_error(self, f"Не удалось добавить товар: {msg}")
            return
        self.load_products()
        self._update_completer()
        if self.on_catalog_changed:
            self.on_catalog_changed()

    def _on_edit(self) -> None:
        product = self._get_selected_product()
        if not product:
            show_error(self, "Выберите товар в таблице для редактирования.")
            return
        dialog = ProductDialog(self.categories, self.units, product=product, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            db.update_product(self.user["employee_id"], product["product_id"], dialog.get_data())
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            show_error(self, f"Не удалось изменить товар: {msg}")
            return
        self.load_products()
        self._update_completer()
        if self.on_catalog_changed:
            self.on_catalog_changed()

    def _on_delete(self) -> None:
        product = self._get_selected_product()
        if not product:
            show_error(self, "Выберите товар в таблице для удаления.")
            return
        if not confirm_action(
            self,
            f"Удалить товар «{product['product_name']}» ({product['article']})? Действие необратимо.",
        ):
            return
        try:
            db.delete_product(self.user["employee_id"], product["product_id"])
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            if exc.args and exc.args[0] == 1451:
                show_error(
                    self,
                    "Невозможно удалить товар: он используется в чеках или накладных поставки.",
                )
            else:
                show_error(self, f"Не удалось удалить товар: {msg}")
            return
        self.load_products()
        self._update_completer()
        if self.on_catalog_changed:
            self.on_catalog_changed()
