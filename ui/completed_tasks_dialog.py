"""
نافذة عرض المهام المنجزة (Completed Tasks & Works Window)
تعرض جميع المهام المكتملة والوثائق المنجزة في نافذة مستقلة مع إمكانية الحفظ باسم وإعادة الإرسال.
"""

from urllib.parse import quote

from PyQt5.QtCore import Qt, QUrl
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
)

from core import OWNER_TITLE
from core.database import DatabaseManager
from core.exporter import export_to_docx


class CompletedTasksDialog(QDialog):
    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self._items = []

        self.setWindowTitle(f"المهام المنجزة — {OWNER_TITLE}")
        self.resize(980, 620)
        self.setLayoutDirection(Qt.RightToLeft)
        self._build_ui()
        self._load_completed()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(10)

        hdr = QLabel("✅ سجل المهام والوثائق المنجزة (مع إمكانية الحفظ باسم وإعادة الإرسال)")
        hdr.setStyleSheet("font-size: 16px; font-weight: 700; color: #4A2C1A;")
        root.addWidget(hdr)

        splitter = QSplitter(Qt.Horizontal)

        self.tbl = QTableWidget(0, 5)
        self.tbl.setHorizontalHeaderLabels(
            ["النوع", "العنوان", "الزبون", "الأتعاب (دج)", "التاريخ"]
        )
        self.tbl.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl.setSelectionBehavior(QTableWidget.SelectRows)
        self.tbl.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl.cellClicked.connect(self._on_select)

        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setPlaceholderText("اختر مهمة منجزة من الجدول لمعاينة تفاصيلها أو حفظها أو إعادة إرسالها...")

        splitter.addWidget(self.tbl)
        splitter.addWidget(self.preview)
        splitter.setSizes([520, 420])
        root.addWidget(splitter, 1)

        btn_row = QHBoxLayout()
        btn_save_docx = QPushButton("💾 حفظ باسم (Word .docx)")
        btn_save_docx.setProperty("btnType", "primary")
        btn_save_docx.clicked.connect(self._save_as_docx)

        btn_save_txt = QPushButton("📄 حفظ باسم (نص .txt)")
        btn_save_txt.setProperty("btnType", "accent")
        btn_save_txt.clicked.connect(self._save_as_txt)

        btn_email = QPushButton("✉️ إعادة الإرسال عبر البريد")
        btn_email.setProperty("btnType", "ai")
        btn_email.clicked.connect(self._resend_email)

        btn_whatsapp = QPushButton("📲 إعادة الإرسال عبر واتساب")
        btn_whatsapp.setProperty("btnType", "primary")
        btn_whatsapp.clicked.connect(self._resend_whatsapp)

        btn_copy = QPushButton("📋 نسخ النص")
        btn_copy.setProperty("btnType", "secondary")
        btn_copy.clicked.connect(self._copy_text)

        btn_close = QPushButton("إغلاق")
        btn_close.setProperty("btnType", "secondary")
        btn_close.clicked.connect(self.accept)

        for b in (btn_save_docx, btn_save_txt, btn_email, btn_whatsapp, btn_copy, btn_close):
            btn_row.addWidget(b)
        root.addLayout(btn_row)

    def _load_completed(self) -> None:
        self._items = []
        # 1) المهام المكتملة من قسم المهام الإضافية
        for t in self.db.list_tasks(status_filter="مكتمل"):
            body = (
                f"عنوان المهمة: {t['title']}\n"
                f"النوع: {t['task_type']}\n"
                f"الزبون: {t['client_name']} — الهاتف: {t['client_phone']}\n"
                f"الأتعاب: {t['fee_da']:,.0f} دج\n"
                f"تاريخ التسليم: {t['due_date']}\n"
                f"----------------------------------------\n"
                f"{t['notes']}"
            )
            self._items.append(
                {
                    "kind": "مهمة مكتملة",
                    "title": t["title"],
                    "client": t["client_name"],
                    "fee": float(t["fee_da"] or 0),
                    "date": t["due_date"] or t["created_at"],
                    "content": body,
                    "direction": "rtl",
                }
            )
        # 2) الوثائق المنجزة والمؤرشفة
        for d in self.db.list_archive():
            self._items.append(
                {
                    "kind": f"وثيقة ({d['ref_number']})",
                    "title": d["title"],
                    "client": d["client_name"],
                    "fee": float(d["fee_da"] or 0),
                    "date": d["created_at"],
                    "content": d["content"],
                    "direction": d.get("direction", "rtl"),
                }
            )

        self.tbl.setRowCount(len(self._items))
        for i, item in enumerate(self._items):
            self.tbl.setItem(i, 0, QTableWidgetItem(item["kind"]))
            self.tbl.setItem(i, 1, QTableWidgetItem(item["title"]))
            self.tbl.setItem(i, 2, QTableWidgetItem(item["client"]))
            self.tbl.setItem(i, 3, QTableWidgetItem(f"{item['fee']:,.0f}"))
            self.tbl.setItem(i, 4, QTableWidgetItem(item["date"]))

    def _current_item(self):
        row = self.tbl.currentRow()
        if 0 <= row < len(self._items):
            return self._items[row]
        return None

    def _on_select(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._items):
            self.preview.setPlainText(self._items[row]["content"])

    def _save_as_docx(self) -> None:
        item = self._current_item()
        if not item:
            QMessageBox.warning(self, "تنبيه", "اختر مهمة منجزة أولاً.")
            return
        safe_name = item["title"].replace("/", "_")
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ المهمة المنجزة باسم (Word)", f"{safe_name}.docx", "Word Documents (*.docx)"
        )
        if path:
            export_to_docx(
                path, item["content"], title=item["title"], direction=item["direction"], office_header=OWNER_TITLE
            )
            QMessageBox.information(self, "تم الحفظ", f"تم حفظ الملف بنجاح:\n{path}")

    def _save_as_txt(self) -> None:
        item = self._current_item()
        if not item:
            QMessageBox.warning(self, "تنبيه", "اختر مهمة منجزة أولاً.")
            return
        safe_name = item["title"].replace("/", "_")
        path, _ = QFileDialog.getSaveFileName(
            self, "حفظ المهمة المنجزة باسم (نص)", f"{safe_name}.txt", "Text Files (*.txt)"
        )
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(item["content"])
            QMessageBox.information(self, "تم الحفظ", f"تم حفظ الملف النصي بنجاح:\n{path}")

    def _resend_email(self) -> None:
        item = self._current_item()
        if not item:
            QMessageBox.warning(self, "تنبيه", "اختر مهمة منجزة أولاً.")
            return
        subject = quote(f"{item['title']} - {OWNER_TITLE}")
        body = quote(item["content"][:1800])
        QDesktopServices.openUrl(QUrl(f"mailto:?subject={subject}&body={body}"))

    def _resend_whatsapp(self) -> None:
        item = self._current_item()
        if not item:
            QMessageBox.warning(self, "تنبيه", "اختر مهمة منجزة أولاً.")
            return
        text = quote(f"*{item['title']}*\n\n{item['content'][:1500]}")
        QDesktopServices.openUrl(QUrl(f"https://wa.me/?text={text}"))

    def _copy_text(self) -> None:
        txt = self.preview.toPlainText().strip()
        if txt:
            QApplication.clipboard().setText(txt)
            QMessageBox.information(self, "تم النسخ", "تم نسخ نص المهمة المنجزة إلى الحافظة.")
