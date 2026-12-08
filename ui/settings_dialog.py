"""
نافذة إعدادات المكتب والأمان والنسخ الاحتياطي (Settings, Security & Backup Dialog)
"""

from datetime import datetime

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from core.database import DatabaseManager


class SettingsDialog(QDialog):
    def __init__(self, db: DatabaseManager, current_username: str, parent=None):
        super().__init__(parent)
        self.db = db
        self.current_username = current_username

        self.setWindowTitle("إعدادات المكتب والأمان والنسخ الاحتياطي")
        self.setMinimumWidth(520)
        self.setLayoutDirection(Qt.RightToLeft)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(14)

        settings = self.db.get_settings()

        # 1) بيانات المكتب
        grp_office = QGroupBox("بيانات مكتب الكاتب العمومي (تظهر في ترويسة التصدير)")
        f_office = QFormLayout(grp_office)
        self.txt_office_name = QLineEdit(settings.get("office_name", ""))
        self.txt_office_addr = QLineEdit(settings.get("office_address", ""))
        self.txt_office_phone = QLineEdit(settings.get("office_phone", ""))
        self.txt_office_acc = QLineEdit(settings.get("office_accreditation", ""))

        f_office.addRow("اسم المكتب:", self.txt_office_name)
        f_office.addRow("العنوان:", self.txt_office_addr)
        f_office.addRow("الهاتف:", self.txt_office_phone)
        f_office.addRow("رقم الاعتماد:", self.txt_office_acc)

        btn_save_office = QPushButton("💾 حفظ بيانات المكتب")
        btn_save_office.setProperty("btnType", "primary")
        btn_save_office.clicked.connect(self._save_office)
        f_office.addRow(btn_save_office)
        root.addWidget(grp_office)

        # 2) تغيير كلمة المرور
        grp_pass = QGroupBox(f"تغيير كلمة السر للحساب ({self.current_username})")
        f_pass = QFormLayout(grp_pass)
        self.txt_old_pass = QLineEdit()
        self.txt_old_pass.setEchoMode(QLineEdit.Password)
        self.txt_new_pass = QLineEdit()
        self.txt_new_pass.setEchoMode(QLineEdit.Password)

        f_pass.addRow("كلمة السر الحالية:", self.txt_old_pass)
        f_pass.addRow("كلمة السر الجديدة:", self.txt_new_pass)

        btn_pass = QPushButton("🔐 تحديث كلمة السر")
        btn_pass.clicked.connect(self._change_password)
        f_pass.addRow(btn_pass)
        root.addWidget(grp_pass)

        # 3) النسخ الاحتياطي والاستعادة
        grp_backup = QGroupBox("النسخ الاحتياطي لقاعدة البيانات")
        b_row = QHBoxLayout(grp_backup)
        btn_backup = QPushButton("📤 تصدير نسخة احتياطية")
        btn_backup.setProperty("btnType", "accent")
        btn_backup.clicked.connect(self._export_backup)

        btn_restore = QPushButton("📥 استعادة نسخة احتياطية")
        btn_restore.setProperty("btnType", "danger")
        btn_restore.clicked.connect(self._restore_backup)

        b_row.addWidget(btn_backup)
        b_row.addWidget(btn_restore)
        root.addWidget(grp_backup)

        btn_close = QPushButton("إغلاق")
        btn_close.setProperty("btnType", "secondary")
        btn_close.clicked.connect(self.accept)
        root.addWidget(btn_close)

    def _save_office(self) -> None:
        self.db.set_setting("office_name", self.txt_office_name.text().strip())
        self.db.set_setting("office_address", self.txt_office_addr.text().strip())
        self.db.set_setting("office_phone", self.txt_office_phone.text().strip())
        self.db.set_setting("office_accreditation", self.txt_office_acc.text().strip())
        QMessageBox.information(self, "تم الحفظ", "تم حفظ بيانات المكتب بنجاح.")

    def _change_password(self) -> None:
        ok, msg = self.db.change_password(
            self.current_username, self.txt_old_pass.text(), self.txt_new_pass.text()
        )
        if ok:
            self.txt_old_pass.clear()
            self.txt_new_pass.clear()
            QMessageBox.information(self, "تم التحديث", msg)
        else:
            QMessageBox.warning(self, "خطأ", msg)

    def _export_backup(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M")
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ النسخة الاحتياطية", f"KatibPro_Backup_{stamp}.db", "Database Files (*.db)"
        )
        if path:
            self.db.backup_database(path)
            QMessageBox.information(self, "تم النسخ الاحتياطي", f"تم حفظ النسخة الاحتياطية في:\n{path}")

    def _restore_backup(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "استعادة نسخة احتياطية", "", "Database Files (*.db)"
        )
        if not path:
            return
        reply = QMessageBox.question(
            self,
            "تأكيد الاستعادة",
            "ستقوم هذه العملية باستبدال البيانات الحالية بالنسخة الاحتياطية. هل تريد المتابعة؟",
        )
        if reply == QMessageBox.Yes:
            self.db.restore_database(path)
            QMessageBox.information(
                self, "تمت الاستعادة", "تمت استعادة النسخة الاحتياطية بنجاح. يرجى إعادة تشغيل البرنامج."
            )
