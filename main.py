"""
نقطة الدخول الرئيسية لبرنامج كاتب برو (KatibPro)
نظام تسيير مكتب كاتب عمومي معتمد
"""

import sys

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QDialog

from core.database import DatabaseManager
from ui.login_dialog import LoginDialog
from ui.main_window import MainWindow
from ui.styles import MAIN_STYLESHEET


def main() -> int:
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyleSheet(MAIN_STYLESHEET)

    db = DatabaseManager()

    login = LoginDialog(db)
    if login.exec_() != QDialog.Accepted or not login.authenticated_user:
        return 0

    window = MainWindow(db, login.authenticated_user)
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
