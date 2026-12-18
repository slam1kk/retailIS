from PyQt6.QtWidgets import QMessageBox, QWidget

# Окно уведомления об ошибке
def show_error(parent: QWidget | None, text: str, title: str = "Ошибка") -> None:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Critical)
    box.setWindowTitle(title)
    box.setText(text)
    ok_btn = box.addButton("ОК", QMessageBox.ButtonRole.AcceptRole)
    box.setDefaultButton(ok_btn)
    box.exec()

# Модальное окно подтверждения операции
def confirm_action(parent: QWidget | None, text: str, title: str = "Подтверждение") -> bool:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(title)
    box.setText(text)
    yes_btn = box.addButton("Подтвердить", QMessageBox.ButtonRole.AcceptRole)
    no_btn = box.addButton("Отмена", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(no_btn)
    box.exec()
    return box.clickedButton() == yes_btn
