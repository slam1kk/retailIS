import re
import pymysql
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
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

class CategoryDialog(QDialog):
    def __init__(self, category: dict | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Редактирование категории" if category else "Новая категория")
        self.setFixedWidth(360)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_input = QLineEdit(category["category_name"] if category else "")
        form.addRow("Название:", self.name_input)

        self.code_input = QLineEdit(category.get("okpd2_code") or "" if category else "")
        form.addRow("Код ОКПД 2:", self.code_input)
        layout.addLayout(form)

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

    def _on_save(self) -> None:
        if not self.name_input.text().strip():
            show_error(self, "Введите название категории.")
            return
        self.accept()

    def get_data(self) -> tuple[str, str]:
        return self.name_input.text().strip(), self.code_input.text().strip()

class SupplierDialog(QDialog):
    def __init__(self, supplier: dict | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Редактирование поставщика" if supplier else "Новый поставщик")
        self.setFixedWidth(400)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_input = QLineEdit(supplier["supplier_name"] if supplier else "")
        form.addRow("Наименование:", self.name_input)

        self.inn_input = QLineEdit(supplier.get("inn") or "" if supplier else "")
        self.inn_input.setMaxLength(12)
        form.addRow("ИНН:", self.inn_input)

        self.phone_input = QLineEdit(supplier.get("phone") or "" if supplier else "")
        form.addRow("Телефон:", self.phone_input)

        self.address_input = QLineEdit(supplier.get("address") or "" if supplier else "")
        form.addRow("Адрес:", self.address_input)
        layout.addLayout(form)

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

    def _on_save(self) -> None:
        if not self.name_input.text().strip():
            show_error(self, "Введите наименование поставщика.")
            return
        inn = self.inn_input.text().strip()
        if inn and not re.fullmatch(r"\d{10}|\d{12}", inn):
            show_error(self, "ИНН должен содержать 10 или 12 цифр.")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            "supplier_name": self.name_input.text().strip(),
            "inn": self.inn_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "address": self.address_input.text().strip(),
        }

class EmployeeDialog(QDialog):
    def __init__(self, roles: list[dict], employee: dict | None = None, parent=None):
        super().__init__(parent)
        self.employee = employee
        self.setWindowTitle("Редактирование сотрудника" if employee else "Новый сотрудник")
        self.setFixedWidth(400)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_input = QLineEdit(employee["full_name"] if employee else "")
        form.addRow("ФИО:", self.name_input)

        self.position_input = QLineEdit(employee["position"] if employee else "")
        form.addRow("Должность:", self.position_input)

        self.phone_input = QLineEdit(employee.get("phone") or "" if employee else "")
        form.addRow("Телефон:", self.phone_input)

        self.login_input = QLineEdit(employee["login"] if employee else "")
        form.addRow("Логин:", self.login_input)

        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        if employee:
            self.pass_input.setPlaceholderText("Оставьте пустым, чтобы не менять")
        form.addRow("Пароль:", self.pass_input)

        self.role_combo = QComboBox()
        for r in roles:
            self.role_combo.addItem(r["role_name"], r["role_id"])
        if employee:
            idx = self.role_combo.findData(employee["role_id"])
            if idx >= 0:
                self.role_combo.setCurrentIndex(idx)
        form.addRow("Роль:", self.role_combo)
        layout.addLayout(form)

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

    def _on_save(self) -> None:
        if (
            not self.name_input.text().strip()
            or not self.position_input.text().strip()
            or not self.login_input.text().strip()
        ):
            show_error(self, "Заполните ФИО, должность и логин.")
            return
        if not self.employee and not self.pass_input.text():
            show_error(self, "Укажите пароль для нового сотрудника.")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            "full_name": self.name_input.text().strip(),
            "position": self.position_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "login": self.login_input.text().strip(),
            "password": self.pass_input.text(),
            "role_id": int(self.role_combo.currentData()),
        }

class ReferencesTab(QWidget):
    def __init__(self, user: dict, on_categories_changed=None, parent=None):
        super().__init__(parent)
        self.user = user
        self.on_categories_changed = on_categories_changed
        self.current_section = "employees"
        self.rows: list[dict] = []

        self._build_ui()
        self._switch_section("employees")

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        section_bar = QHBoxLayout()
        self.cat_tab_btn = QPushButton("Категории")
        self.sup_tab_btn = QPushButton("Поставщики")
        self.emp_tab_btn = QPushButton("Сотрудники")

        self.cat_tab_btn.setCheckable(True)
        self.sup_tab_btn.setCheckable(True)
        self.emp_tab_btn.setCheckable(True)

        self.cat_tab_btn.clicked.connect(lambda: self._switch_section("categories"))
        self.sup_tab_btn.clicked.connect(lambda: self._switch_section("suppliers"))
        self.emp_tab_btn.clicked.connect(lambda: self._switch_section("employees"))

        section_bar.addWidget(self.cat_tab_btn)
        section_bar.addWidget(self.sup_tab_btn)
        section_bar.addWidget(self.emp_tab_btn)
        section_bar.addStretch()
        root.addLayout(section_bar)

        actions = QHBoxLayout()
        add_btn = QPushButton("Добавить")
        edit_btn = QPushButton("Изменить")
        del_btn = QPushButton("Удалить")
        add_btn.clicked.connect(self._on_add)
        edit_btn.clicked.connect(self._on_edit)
        del_btn.clicked.connect(self._on_delete)
        actions.addWidget(add_btn)
        actions.addWidget(edit_btn)
        actions.addWidget(del_btn)
        actions.addStretch()
        root.addLayout(actions)

        self.table = QTableWidget(0, 0)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.doubleClicked.connect(self._on_edit)
        root.addWidget(self.table)

        self.hint_label = QLabel("")
        self.hint_label.setStyleSheet("color: #6b7280; font-size: 12px;")
        root.addWidget(self.hint_label)

    def _switch_section(self, section: str) -> None:
        self.current_section = section
        self.cat_tab_btn.setChecked(section == "categories")
        self.sup_tab_btn.setChecked(section == "suppliers")
        self.emp_tab_btn.setChecked(section == "employees")
        self.load_section()

    def load_section(self) -> None:
        try:
            if self.current_section == "categories":
                self.rows = db.get_categories()
                self._fill_table(
                    ["Название", "Код ОКПД 2"],
                    [(r["category_name"], r.get("okpd2_code") or "") for r in self.rows],
                    "category_id",
                )
                self.hint_label.setText(f"Категорий: {len(self.rows)}")
            elif self.current_section == "suppliers":
                self.rows = db.get_suppliers()
                self._fill_table(
                    ["Наименование", "ИНН", "Телефон", "Адрес"],
                    [
                        (
                            r["supplier_name"],
                            r.get("inn") or "",
                            r.get("phone") or "",
                            r.get("address") or "",
                        )
                        for r in self.rows
                    ],
                    "supplier_id",
                )
                self.hint_label.setText(f"Поставщиков: {len(self.rows)}")
            else:
                self.rows = db.get_employees()
                self._fill_table(
                    ["ФИО", "Должность", "Телефон", "Логин", "Роль"],
                    [
                        (
                            r["full_name"],
                            r["position"],
                            r.get("phone") or "",
                            r["login"],
                            r["role_name"],
                        )
                        for r in self.rows
                    ],
                    "employee_id",
                )
                self.hint_label.setText("Пароли хранятся в виде хэша и в интерфейсе не отображаются")
        except pymysql.MySQLError as exc:
            show_error(self, f"Ошибка загрузки справочника: {exc}")

    def _fill_table(self, headers: list[str], data: list[tuple], id_key: str) -> None:
        self.table.clear()
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setRowCount(len(data))

        for row_idx, values in enumerate(data):
            for col_idx, val in enumerate(values):
                item = QTableWidgetItem(str(val))
                if col_idx == 0:
                    item.setData(Qt.ItemDataRole.UserRole, self.rows[row_idx][id_key])
                self.table.setItem(row_idx, col_idx, item)

        header = self.table.horizontalHeader()
        for col in range(len(headers)):
            mode = QHeaderView.ResizeMode.Stretch if col == 0 else QHeaderView.ResizeMode.ResizeToContents
            header.setSectionResizeMode(col, mode)

    def _get_selected_row(self) -> dict | None:
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            return None
        item = self.table.item(selected[0].row(), 0)
        if not item:
            return None
        row_id = item.data(Qt.ItemDataRole.UserRole)
        key = {
            "categories": "category_id",
            "suppliers": "supplier_id",
            "employees": "employee_id",
        }[self.current_section]
        return next((r for r in self.rows if r[key] == row_id), None)

    def _on_add(self) -> None:
        try:
            if self.current_section == "categories":
                dlg = CategoryDialog(parent=self)
                if dlg.exec() == QDialog.DialogCode.Accepted:
                    name, code = dlg.get_data()
                    db.create_category(self.user["employee_id"], name, code)
                    if self.on_categories_changed:
                        self.on_categories_changed()
            elif self.current_section == "suppliers":
                dlg = SupplierDialog(parent=self)
                if dlg.exec() == QDialog.DialogCode.Accepted:
                    db.create_supplier(self.user["employee_id"], dlg.get_data())
            else:
                roles = db.get_roles()
                dlg = EmployeeDialog(roles, parent=self)
                if dlg.exec() == QDialog.DialogCode.Accepted:
                    db.create_employee(self.user["employee_id"], dlg.get_data())
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            show_error(self, f"Не удалось добавить запись: {msg}")
            return
        self.load_section()

    def _on_edit(self) -> None:
        row = self._get_selected_row()
        if not row:
            show_error(self, "Выберите запись для редактирования.")
            return
        try:
            if self.current_section == "categories":
                dlg = CategoryDialog(category=row, parent=self)
                if dlg.exec() == QDialog.DialogCode.Accepted:
                    name, code = dlg.get_data()
                    db.update_category(self.user["employee_id"], row["category_id"], name, code)
                    if self.on_categories_changed:
                        self.on_categories_changed()
            elif self.current_section == "suppliers":
                dlg = SupplierDialog(supplier=row, parent=self)
                if dlg.exec() == QDialog.DialogCode.Accepted:
                    db.update_supplier(self.user["employee_id"], row["supplier_id"], dlg.get_data())
            else:
                roles = db.get_roles()
                dlg = EmployeeDialog(roles, employee=row, parent=self)
                if dlg.exec() == QDialog.DialogCode.Accepted:
                    db.update_employee(self.user["employee_id"], row["employee_id"], dlg.get_data())
        except pymysql.MySQLError as exc:
            msg = exc.args[1] if len(exc.args) > 1 else str(exc)
            show_error(self, f"Не удалось изменить запись: {msg}")
            return
        self.load_section()

    def _on_delete(self) -> None:
        row = self._get_selected_row()
        if not row:
            show_error(self, "Выберите запись для удаления.")
            return

        if self.current_section == "employees" and row["employee_id"] == self.user["employee_id"]:
            show_error(self, "Нельзя удалить текущего авторизованного пользователя.")
            return

        name_key = {
            "categories": "category_name",
            "suppliers": "supplier_name",
            "employees": "full_name",
        }[self.current_section]

        if not confirm_action(self, f"Удалить запись «{row[name_key]}»? Действие необратимо."):
            return

        try:
            if self.current_section == "categories":
                db.delete_category(self.user["employee_id"], row["category_id"])
                if self.on_categories_changed:
                    self.on_categories_changed()
            elif self.current_section == "suppliers":
                db.delete_supplier(self.user["employee_id"], row["supplier_id"])
            else:
                db.delete_employee(self.user["employee_id"], row["employee_id"])
        except pymysql.MySQLError as exc:
            if exc.args and exc.args[0] == 1451:
                show_error(self, "Невозможно удалить запись: на нее ссылаются другие данные в БД.")
            else:
                msg = exc.args[1] if len(exc.args) > 1 else str(exc)
                show_error(self, f"Не удалось удалить запись: {msg}")
            return
        self.load_section()
