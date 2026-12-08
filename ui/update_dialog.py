"""
نافذة نظام التحديث عبر حزمة تحديث (Update Package Dialog)
تسمح للكاتب العمومي باستيراد حزمة تحديث (.zip) ومعاينتها وتثبيتها مع حفظ سجل التحديثات.
"""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
)

from core.database import DatabaseManager
from core.updater import apply_update_package, inspect_update_package


class UpdateDialog(QDialog):
    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self.selected_zip = ""
        self.updated_successfully = False

        self.setWindowTitle("تحديث البرنامج عبر حزمة تحديث")
        self.setMinimumSize(640, 480)
        self.setLayoutDirection(Qt.RightToLeft)
        self._build_ui()
        self._load_history()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        settings = self.db.get_settings()
        self.lbl_ver = QLabel(f"الإصدار المثبت حالياً: {settings.get('app_version', '1.0.0')}")
        self.lbl_ver.setStyleSheet("font-size: 15px; font-weight: 700; color: #0F2942;")
        layout.addWidget(self.lbl_ver)

        info = QLabel(
            "يمكنك تحديث مكتبة النماذج والأقسام ومكونات البرنامج عبر اختيار ملف حزمة تحديث (.zip). "
            "يقوم البرنامج تلقائياً بأخذ نسخة احتياطية لبياناتك قبل تطبيق أي تحديث."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        pick_row = QHBoxLayout()
        self.txt_path = QLineEdit()
        self.txt_path.setReadOnly(True)
        self.txt_path.setPlaceholderText("اختر ملف حزمة التحديث (.zip)...")
        btn_browse = QPushButton("📂 اختيار حزمة تحديث")
        btn_browse.clicked.connect(self._browse_package)
        pick_row.addWidget(self.txt_path, 3)
        pick_row.addWidget(btn_browse, 1)
        layout.addLayout(pick_row)

        self.txt_preview = QTextEdit()
        self.txt_preview.setReadOnly(True)
        self.txt_preview.setMaximumHeight(120)
        self.txt_preview.setPlaceholderText("ستظهر هنا تفاصيل حزمة التحديث بعد اختيارها...")
        layout.addWidget(self.txt_preview)

        action_row = QHBoxLayout()
        self.btn_apply = QPushButton("⬇️ تثبيت حزمة التحديث الآن")
        self.btn_apply.setProperty("btnType", "primary")
        self.btn_apply.setEnabled(False)
        self.btn_apply.clicked.connect(self._apply_update)

        btn_close = QPushButton("إغلاق")
        btn_close.setProperty("btnType", "secondary")
        btn_close.clicked.connect(self.accept)

        action_row.addWidget(self.btn_apply, 2)
        action_row.addWidget(btn_close, 1)
        layout.addLayout(action_row)

        layout.addWidget(QLabel("سجل التحديثات المثبتة سابقاً:"))
        self.tbl_history = QTableWidget(0, 5)
        self.tbl_history.setHorizontalHeaderLabels(
            ["الإصدار", "اسم الحزمة", "عناصر مضافة", "عناصر محدثة", "تاريخ التثبيت"]
        )
        self.tbl_history.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_history.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.tbl_history)

    def _browse_package(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "اختيار حزمة تحديث", "", "حزم التحديث (*.zip)"
        )
        if not path:
            return
        ok, manifest, err = inspect_update_package(path)
        if not ok:
            QMessageBox.warning(self, "حزمة غير صالحة", err)
            self.btn_apply.setEnabled(False)
            self.txt_preview.clear()
            return

        self.selected_zip = path
        self.txt_path.setText(path)
        self.btn_apply.setEnabled(True)
        cats_n = len(manifest.get("categories", []))
        tpls_n = len(manifest.get("templates", []))
        self.txt_preview.setPlainText(
            f"اسم الحزمة: {manifest.get('package_name')}\n"
            f"رقم الإصدار الجديد: {manifest.get('version')}\n"
            f"ملاحظات التحديث: {manifest.get('notes', 'لا توجد ملاحظات')}\n"
            f"محتوى الحزمة المدمج: {cats_n} قسم، {tpls_n} نموذج (بالإضافة إلى الملفات المرفقة إن وجدت)."
        )

    def _apply_update(self) -> None:
        if not self.selected_zip:
            return
        res = apply_update_package(self.db, self.selected_zip)
        if not res.success:
            QMessageBox.critical(self, "فشل التحديث", res.error_message)
            return

        self.updated_successfully = True
        self.lbl_ver.setText(f"الإصدار المثبت حالياً: {res.version}")
        self._load_history()
        QMessageBox.information(
            self,
            "تم التحديث بنجاح",
            f"تم تثبيت حزمة التحديث ({res.package_name} - الإصدار {res.version}) بنجاح!\n\n"
            f"• أقسام جديدة مضافة: {res.categories_added}\n"
            f"• نماذج جديدة مضافة: {res.templates_added}\n"
            f"• نماذج تم تحديثها: {res.templates_updated}\n"
            f"• تم حفظ نسخة احتياطية تلقائية قبل التحديث.",
        )

    def _load_history(self) -> None:
        rows = self.db.list_updates_log()
        self.tbl_history.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self.tbl_history.setItem(i, 0, QTableWidgetItem(str(r["version"])))
            self.tbl_history.setItem(i, 1, QTableWidgetItem(str(r["package_name"])))
            self.tbl_history.setItem(i, 2, QTableWidgetItem(str(r["items_added"])))
            self.tbl_history.setItem(i, 3, QTableWidgetItem(str(r["items_updated"])))
            self.tbl_history.setItem(i, 4, QTableWidgetItem(str(r["applied_at"])))
