"""
نافذة الدخول الآمن المطوّرة (Large Executive Secure Login Dialog)
خانات واسعة ومريحة لاسم المستخدم وكلمة السر مع هوية مكتب الأستاذ بن عامر محمد.
"""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from core import APP_NAME, OWNER_TITLE
from core.database import DatabaseManager


class LoginDialog(QDialog):
    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self.authenticated_user = None
        self.failed_attempts = 0

        self.setWindowTitle(f"الدخول الآمن — {OWNER_TITLE}")
        self.setMinimumSize(540, 500)
        self.resize(560, 510)
        self.setLayoutDirection(Qt.RightToLeft)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        # الترويسة الخشبية الفخمة
        banner = QFrame()
        banner.setObjectName("TopHeader")
        banner.setStyleSheet("border-radius: 12px; padding: 18px;")
        b_layout = QVBoxLayout(banner)
        b_layout.setSpacing(6)

        lbl_owner = QLabel(f"⚖️  {OWNER_TITLE}")
        lbl_owner.setAlignment(Qt.AlignCenter)
        lbl_owner.setFont(QFont("Segoe UI", 17, QFont.Bold))
        lbl_owner.setStyleSheet("color: #F6D88C;")

        title = QLabel(f"🔐 {APP_NAME}")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))

        subtitle = QLabel("واجهة الدخول الآمن لتسيير مكتب الكاتب العمومي")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #E8D5BC; font-size: 13px;")

        b_layout.addWidget(lbl_owner)
        b_layout.addWidget(title)
        b_layout.addWidget(subtitle)
        root.addWidget(banner)

        # بطاقة إدخال البيانات بخانات كبيرة وواضحة
        card = QFrame()
        card.setObjectName("Card")
        form = QVBoxLayout(card)
        form.setContentsMargins(26, 22, 26, 22)
        form.setSpacing(12)

        lbl_user = QLabel("👤 اسم المستخدم:")
        lbl_user.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.input_user = QLineEdit()
        self.input_user.setMinimumHeight(46)
        self.input_user.setFont(QFont("Segoe UI", 14))
        self.input_user.setPlaceholderText("أدخل اسم المستخدم هنا...")
        self.input_user.setLayoutDirection(Qt.LeftToRight)

        lbl_pass = QLabel("🔑 كلمة السر:")
        lbl_pass.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.input_pass = QLineEdit()
        self.input_pass.setMinimumHeight(46)
        self.input_pass.setFont(QFont("Segoe UI", 14))
        self.input_pass.setPlaceholderText("أدخل كلمة السر هنا...")
        self.input_pass.setEchoMode(QLineEdit.Password)
        self.input_pass.setLayoutDirection(Qt.LeftToRight)

        self.chk_show_pass = QCheckBox("إظهار كلمة السر أثناء الكتابة")
        self.chk_show_pass.setFont(QFont("Segoe UI", 11))
        self.chk_show_pass.toggled.connect(self._toggle_password_visibility)

        self.lbl_error = QLabel("")
        self.lbl_error.setStyleSheet("color: #B91C1C; font-weight: 700; font-size: 13px;")
        self.lbl_error.setAlignment(Qt.AlignCenter)
        self.lbl_error.setWordWrap(True)

        form.addWidget(lbl_user)
        form.addWidget(self.input_user)
        form.addWidget(lbl_pass)
        form.addWidget(self.input_pass)
        form.addWidget(self.chk_show_pass)
        form.addWidget(self.lbl_error)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        btn_login = QPushButton("🔓 تسجيل الدخول إلى المكتب")
        btn_login.setProperty("btnType", "primary")
        btn_login.setMinimumHeight(48)
        btn_login.setFont(QFont("Segoe UI", 13, QFont.Bold))
        btn_login.setDefault(True)
        btn_login.clicked.connect(self._handle_login)

        btn_exit = QPushButton("✖ خروج")
        btn_exit.setProperty("btnType", "secondary")
        btn_exit.setMinimumHeight(48)
        btn_exit.setFont(QFont("Segoe UI", 12, QFont.Bold))
        btn_exit.clicked.connect(self.reject)

        btn_row.addWidget(btn_login, 3)
        btn_row.addWidget(btn_exit, 1)
        form.addLayout(btn_row)

        root.addWidget(card)
        self.input_user.setFocus()

    def _toggle_password_visibility(self, checked: bool) -> None:
        self.input_pass.setEchoMode(QLineEdit.Normal if checked else QLineEdit.Password)

    def _handle_login(self) -> None:
        username = self.input_user.text().strip()
        password = self.input_pass.text()

        if not username or not password:
            self.lbl_error.setText("يرجى إدخال اسم المستخدم وكلمة السر.")
            return

        user = self.db.authenticate(username, password)
        if user:
            self.authenticated_user = user
            self.accept()
        else:
            self.failed_attempts += 1
            self.lbl_error.setText(
                f"بيانات الدخول غير صحيحة (محاولة {self.failed_attempts}). تحقق من اسم المستخدم وكلمة السر."
            )
            self.input_pass.clear()
            self.input_pass.setFocus()
