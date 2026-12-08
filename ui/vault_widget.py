"""
خزينة الملفات والمستندات (Document & File Vault Widget)
تتيح تخزين أي ملفات أو مستندات (PDF, Word, صور، إلخ) داخل البرنامج وإظهارها أو فتحها أو حفظ نسخة منها عند الحاجة.
"""

import os
import shutil

from PyQt5.QtCore import Qt, QUrl, pyqtSignal
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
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
    QWidget,
)

from core.database import DatabaseManager


class VaultWidget(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self._files = []
        self._selected_source = ""
        self._build_ui()
        self.refresh_files()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(12)

        # لوحة إضافة ملف جديد للخزينة
        form_card = QFrame()
        form_card.setObjectName("Card")
        form_card.setFixedWidth(340)
        f_layout = QVBoxLayout(form_card)
        f_layout.setContentsMargins(14, 14, 14, 14)

        hdr = QLabel("🗄️ تخزين ملف أو مستند جديد")
        hdr.setStyleSheet("font-size: 15px; font-weight: 700; color: #4A2C1A;")
        f_layout.addWidget(hdr)

        form = QFormLayout()
        self.txt_file_path = QLineEdit()
        self.txt_file_path.setReadOnly(True)
        self.txt_file_path.setPlaceholderText("اختر ملفاً من جهازك...")

        btn_pick = QPushButton("📂 استعراض واختيار ملف")
        btn_pick.setProperty("btnType", "accent")
        btn_pick.clicked.connect(self._pick_file)

        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("عنوان المستند (مثال: نسخة عقد ملكية)")

        self.cmb_cat = QComboBox()
        self.cmb_cat.setEditable(True)
        self.cmb_cat.addItems(
            [
                "وثائق زبائن",
                "ملفات قضائية",
                "عقود ومحررات مصورة",
                "فواتير ووصلات",
                "وثائق إدارية",
                "مستندات قانونية (PDF/Word)",
            ]
        )

        self.txt_client = QLineEdit()
        self.txt_client.setPlaceholderText("اسم الزبون أو المعني")

        self.txt_notes = QTextEdit()
        self.txt_notes.setMaximumHeight(90)
        self.txt_notes.setPlaceholderText("ملاحظات حول الملف...")

        form.addRow("الملف:", self.txt_file_path)
        form.addRow("", btn_pick)
        form.addRow("العنوان:", self.txt_title)
        form.addRow("التصنيف:", self.cmb_cat)
        form.addRow("الزبون:", self.txt_client)
        form.addRow("ملاحظات:", self.txt_notes)
        f_layout.addLayout(form)

        btn_store = QPushButton("💾 تخزين المستند في البرنامج")
        btn_store.setProperty("btnType", "primary")
        btn_store.setMinimumHeight(40)
        btn_store.clicked.connect(self._store_file)
        f_layout.addWidget(btn_store)
        f_layout.addStretch()

        # جدول المستندات المخزنة
        table_card = QFrame()
        table_card.setObjectName("Card")
        t_layout = QVBoxLayout(table_card)
        t_layout.setContentsMargins(14, 14, 14, 14)

        top = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 ابحث في الملفات المخزنة بالاسم أو الزبون أو التصنيف...")
        self.txt_search.textChanged.connect(self.refresh_files)

        btn_open = QPushButton("👁️ إظهار / فتح الملف")
        btn_open.setProperty("btnType", "primary")
        btn_open.clicked.connect(self._open_selected)

        btn_save_as = QPushButton("💾 حفظ نسخة باسم")
        btn_save_as.setProperty("btnType", "accent")
        btn_save_as.clicked.connect(self._save_copy_as)

        btn_del = QPushButton("🗑️ حذف")
        btn_del.setProperty("btnType", "danger")
        btn_del.clicked.connect(self._delete_selected)

        top.addWidget(self.txt_search, 3)
        top.addWidget(btn_open)
        top.addWidget(btn_save_as)
        top.addWidget(btn_del)
        t_layout.addLayout(top)

        self.tbl = QTableWidget(0, 6)
        self.tbl.setHorizontalHeaderLabels(
            ["العنوان", "التصنيف", "الزبون", "اسم الملف الأصلي", "الحجم (KB)", "تاريخ التخزين"]
        )
        self.tbl.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl.setSelectionBehavior(QTableWidget.SelectRows)
        self.tbl.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl.cellDoubleClicked.connect(lambda _r, _c: self._open_selected())
        t_layout.addWidget(self.tbl, 1)

        root.addWidget(form_card)
        root.addWidget(table_card, 1)

    def _pick_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "اختيار ملف أو مستند للتخزين",
            "",
            "جميع الملفات (*.*);;مستندات PDF (*.pdf);;ملفات Word (*.docx *.doc);;صور (*.png *.jpg *.jpeg)",
        )
        if path:
            self._selected_source = path
            self.txt_file_path.setText(os.path.basename(path))
            if not self.txt_title.text().strip():
                self.txt_title.setText(os.path.splitext(os.path.basename(path))[0])

    def _store_file(self) -> None:
        if not self._selected_source:
            QMessageBox.warning(self, "تنبيه", "يرجى اختيار ملف من جهازك أولاً.")
            return
        try:
            self.db.store_file(
                source_path=self._selected_source,
                title=self.txt_title.text(),
                category=self.cmb_cat.currentText(),
                client_name=self.txt_client.text(),
                notes=self.txt_notes.toPlainText(),
            )
        except Exception as exc:
            QMessageBox.critical(self, "خطأ", f"تعذر تخزين الملف: {exc}")
            return

        self._selected_source = ""
        self.txt_file_path.clear()
        self.txt_title.clear()
        self.txt_client.clear()
        self.txt_notes.clear()
        self.refresh_files()
        self.data_changed.emit()
        QMessageBox.information(self, "تم التخزين", "تم حفظ المستند بأمان داخل خزينة البرنامج.")

    def refresh_files(self) -> None:
        self._files = self.db.list_stored_files(self.txt_search.text())
        self.tbl.setRowCount(len(self._files))
        for i, f in enumerate(self._files):
            size_kb = max(1, int((f["file_size"] or 0) / 1024))
            self.tbl.setItem(i, 0, QTableWidgetItem(f["title"]))
            self.tbl.setItem(i, 1, QTableWidgetItem(f["category"]))
            self.tbl.setItem(i, 2, QTableWidgetItem(f["client_name"]))
            self.tbl.setItem(i, 3, QTableWidgetItem(f["original_filename"]))
            self.tbl.setItem(i, 4, QTableWidgetItem(f"{size_kb:,}"))
            self.tbl.setItem(i, 5, QTableWidgetItem(f["created_at"]))

    def _selected_item(self):
        row = self.tbl.currentRow()
        if 0 <= row < len(self._files):
            return self._files[row]
        return None

    def _open_selected(self) -> None:
        item = self._selected_item()
        if not item:
            return
        path = item["stored_path"]
        if not os.path.isfile(path):
            QMessageBox.warning(self, "تنبيه", "لم يتم العثور على الملف الفعلي على القرص.")
            return
        if os.name == "nt":
            os.startfile(path)
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _save_copy_as(self) -> None:
        item = self._selected_item()
        if not item:
            return
        dest, _ = QFileDialog.getSaveFileName(
            self, "حفظ نسخة باسم", item["original_filename"], "جميع الملفات (*.*)"
        )
        if dest:
            shutil.copy2(item["stored_path"], dest)
            QMessageBox.information(self, "تم الحفظ", f"تم حفظ نسخة من الملف في:\n{dest}")

    def _delete_selected(self) -> None:
        item = self._selected_item()
        if not item:
            return
        reply = QMessageBox.question(self, "تأكيد الحذف", "هل تريد حذف هذا الملف من خزينة البرنامج نهائياً؟")
        if reply == QMessageBox.Yes:
            self.db.delete_stored_file(item["id"])
            self.refresh_files()
            self.data_changed.emit()
