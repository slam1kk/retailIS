import sys
from PyQt6.QtWidgets import QApplication
import config
from ui.login_window import LoginWindow
from ui.main_window import MainWindow
from ui.styles import APP_QSS

def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(config.APP_TITLE)
    app.setStyleSheet(APP_QSS)

    while True:
        login_dialog = LoginWindow()
        if login_dialog.exec() != LoginWindow.DialogCode.Accepted or not login_dialog.user:
            return 0
        
        window = MainWindow(user=login_dialog.user)
        window.show()
        app.exec()

        if not window.logout_requested:
            return 0
        
if __name__ == "__main__":
    sys.exit(main())
