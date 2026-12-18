import csv
from decimal import Decimal
import pymysql
from PyQt6.QtCore import QDate, Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDateEdit,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import db
from ui.dialogs import show_error

def _format_qty(val) -> str:
    d = Decimal(str(val))
    if d == d.to_integral_value():
        return str(int(d))
    return f"{d.normalize():.3f}".rstrip("0").rstrip(".")

def _format_money(val) -> str:
    return f"{Decimal(str(val)):,.2f} ₽".replace(",", " ").replace(".", ",")

class ReportWorker(QThread):
    step = pyqtSignal(str)
    finished_ok = pyqtSignal(list)
    failed = pyqtSignal(str)

    def __init__(self, report_type: str, date_from: str, date_to: str):
        super().__init__()
        self.report_type = report_type
        self.date_from = date_from
        self.date_to = date_to
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            self.step.emit("Открытие транзакции (режим чтения)...")
            if self._cancelled:
                return
            self.msleep(150)

            self.step.emit("Выполнение SQL-запроса...")
            if self.report_type == "revenue":
                rows = db.get_revenue_report(self.date_from, self.date_to)
            elif self.report_type == "top":
                rows = db.get_top_products_report(self.date_from, self.date_to)
            else:
                rows = db.get_deficit_report()

            if self._cancelled:
                return

            self.step.emit("Агрегация данных...")
            self.msleep(120)
            if self._cancelled:
                return

            self.finished_ok.emit(rows)
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            self.failed.emit(msg)
        except Exception as exc:
            self.failed.emit(str(exc))

class ReportProgressDialog(QDialog):
    def __init__(self, title: str, worker: ReportWorker, parent=None):
        super().__init__(parent)
        self.worker = worker
        self.result_rows: list[dict] | None = None
        self.error_message: str | None = None

        self.setWindowTitle(title)
        self.setFixedSize(440, 260)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        heading = QLabel(title)
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(heading)

        bar = QProgressBar()
        bar.setRange(0, 0)
        layout.addWidget(bar)

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        layout.addWidget(self.log_box)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("Отменить")
        cancel_btn.clicked.connect(self._on_cancel)
        btn_row.addWidget(cancel_btn)
        layout.addLayout(btn_row)

        self.worker.step.connect(self._append_log)
        self.worker.finished_ok.connect(self._on_finished)
        self.worker.failed.connect(self._on_failed)
        self.worker.start()

    def _append_log(self, text: str) -> None:
        self.log_box.appendPlainText(text)

    def _on_finished(self, rows: list) -> None:
        self.result_rows = rows
        self.accept()

    def _on_failed(self, msg: str) -> None:
        self.error_message = msg
        self.reject()

    def _on_cancel(self) -> None:
        self.worker.cancel()
        self.worker.wait(1000)
        self.reject()

class AnalyticsTab(QWidget):
    def __init__(self, user: dict, parent=None):
        super().__init__(parent)
        self.user = user
        self.current_report_name = ""
        self.current_headers: list[str] = []
        self.current_export_rows: list[list[str]] = []

        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        top_bar = QHBoxLayout()
        top_bar.setSpacing(8)

        top_bar.addWidget(QLabel("С"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("dd.MM.yyyy")
        self.date_from.setDate(QDate.currentDate().addDays(-30))
        top_bar.addWidget(self.date_from)

        top_bar.addWidget(QLabel("по"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("dd.MM.yyyy")
        self.date_to.setDate(QDate.currentDate())
        top_bar.addWidget(self.date_to)

        rev_btn = QPushButton("Выручка за период")
        rev_btn.setObjectName("primaryButton")
        rev_btn.clicked.connect(lambda: self._run_report("revenue", "Выручка за период"))
        top_bar.addWidget(rev_btn)

        top_btn = QPushButton("Востребованные товары")
        top_btn.setObjectName("primaryButton")
        top_btn.clicked.connect(lambda: self._run_report("top", "Востребованные товары"))
        top_bar.addWidget(top_btn)

        def_btn = QPushButton("Контроль дефицита")
        def_btn.setObjectName("primaryButton")
        def_btn.clicked.connect(lambda: self._run_report("deficit", "Контроль дефицита"))
        top_bar.addWidget(def_btn)

        top_bar.addStretch()
        root.addLayout(top_bar)

        self.table = QTableWidget(0, 0)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        root.addWidget(self.table)

        bottom_bar = QHBoxLayout()
        export_btn = QPushButton("Экспорт в Excel/CSV")
        export_btn.clicked.connect(self._on_export)
        bottom_bar.addWidget(export_btn)

        self.status_label = QLabel("Выберите отчет")
        self.status_label.setStyleSheet("color: #6b7280; font-size: 12px;")
        bottom_bar.addWidget(self.status_label)
        bottom_bar.addStretch()
        root.addLayout(bottom_bar)

    def _run_report(self, report_type: str, title: str) -> None:
        d_from = self.date_from.date().toString("yyyy-MM-dd")
        d_to = self.date_to.date().toString("yyyy-MM-dd")

        if report_type != "deficit" and self.date_from.date() > self.date_to.date():
            show_error(self, "Дата начала периода не может быть позже даты окончания.")
            return

        worker = ReportWorker(report_type, d_from, d_to)
        dialog = ReportProgressDialog(title, worker, parent=self)
        result = dialog.exec()
        worker.wait()

        if dialog.error_message:
            show_error(self, f"Ошибка формирования отчета: {dialog.error_message}")
            return
        if result != QDialog.DialogCode.Accepted or dialog.result_rows is None:
            return

        self.current_report_name = title
        rows = dialog.result_rows

        if report_type == "revenue":
            self._render_revenue(rows)
        elif report_type == "top":
            self._render_top(rows)
        else:
            self._render_deficit(rows)

        self.status_label.setText(f"{title}. Извлечено строк: {self.table.rowCount()}")

    def _setup_columns(self, headers: list[str]) -> None:
        self.current_headers = headers
        self.current_export_rows = []
        self.table.clear()
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        header = self.table.horizontalHeader()
        for col in range(len(headers)):
            mode = QHeaderView.ResizeMode.Stretch if col == 0 else QHeaderView.ResizeMode.ResizeToContents
            header.setSectionResizeMode(col, mode)

    def _render_revenue(self, rows: list[dict]) -> None:
        self._setup_columns(["Дата", "Чеков", "Выручка", "Средний чек"])
        total_receipts = 0
        total_revenue = Decimal("0.00")

        display_rows = []
        for r in rows:
            dt_str = r["sale_date"].strftime("%d.%m.%Y") if r["sale_date"] else ""
            cnt = int(r["receipts_count"])
            rev = Decimal(str(r["revenue"]))
            avg = Decimal(str(r["avg_receipt"]))
            total_receipts += cnt
            total_revenue += rev
            display_rows.append([dt_str, str(cnt), _format_money(rev), _format_money(avg)])

        if rows:
            overall_avg = (total_revenue / total_receipts).quantize(Decimal("0.01")) if total_receipts else Decimal("0.00")
            display_rows.append(
                ["ИТОГО", str(total_receipts), _format_money(total_revenue), _format_money(overall_avg)]
            )

        self.table.setRowCount(len(display_rows))
        for r_idx, values in enumerate(display_rows):
            is_total = rows and r_idx == len(display_rows) - 1
            for c_idx, val in enumerate(values):
                item = QTableWidgetItem(val)
                if c_idx > 0:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if is_total:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                self.table.setItem(r_idx, c_idx, item)
            self.current_export_rows.append(values)

    def _render_top(self, rows: list[dict]) -> None:
        self._setup_columns(["Товар", "Артикул", "Продано", "Выручка"])
        self.table.setRowCount(len(rows))

        for r_idx, r in enumerate(rows):
            sold_str = f"{_format_qty(r['sold_qty'])} {r['unit_symbol']}"
            rev_str = _format_money(r["revenue"])
            values = [r["product_name"], r["article"], sold_str, rev_str]
            for c_idx, val in enumerate(values):
                item = QTableWidgetItem(val)
                if c_idx >= 2:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r_idx, c_idx, item)
            self.current_export_rows.append(values)

    def _render_deficit(self, rows: list[dict]) -> None:
        self._setup_columns(["Наименование", "Артикул", "Категория", "Остаток", "Лимит"])
        self.table.setRowCount(len(rows))

        for r_idx, r in enumerate(rows):
            stock_str = f"{_format_qty(r['stock_qty'])} {r['unit_symbol']}"
            min_str = f"{_format_qty(r['min_stock'])} {r['unit_symbol']}"
            values = [r["product_name"], r["article"], r["category_name"], stock_str, min_str]
            for c_idx, val in enumerate(values):
                item = QTableWidgetItem(val)
                if c_idx >= 3:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r_idx, c_idx, item)
            self.current_export_rows.append(values)

    def _on_export(self) -> None:
        if not self.current_headers or not self.current_export_rows:
            show_error(self, "Сначала сформируйте отчет для экспорта.")
            return

        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Сохранить отчет",
            "report.xlsx",
            "Excel (*.xlsx);;CSV (*.csv)",
        )
        if not file_path:
            return

        try:
            if file_path.lower().endswith(".csv") or "CSV" in selected_filter and not file_path.lower().endswith(".xlsx"):
                with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f, delimiter=";")
                    writer.writerow(self.current_headers)
                    writer.writerows(self.current_export_rows)
            else:
                import openpyxl

                wb = openpyxl.Workbook()
                ws = wb.active
                ws.title = "Отчет"
                ws.append(self.current_headers)
                for row in self.current_export_rows:
                    ws.append(row)
                wb.save(file_path)
            self.status_label.setText(f"Отчет сохранен: {file_path}")
        except ImportError:
            show_error(self, "Для экспорта в Excel установите пакет openpyxl или выберите формат CSV.")
        except Exception as exc:
            show_error(self, f"Не удалось сохранить файл: {exc}")
