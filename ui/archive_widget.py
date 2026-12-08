"""
أرشيف التحريرات والزبائن (Client & Document Archive Widget)
"""

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.database import DatabaseManager
from core.exporter import export_to_docx


class ArchiveWidget(QWidget):
    open_in_editor = pyqtSignal(str, str, str)
    data_changed = pyqtSignal()

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self._docs = []
        self._build_ui()
        self.refresh_archive()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 14, 14, 14)

        top = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 بحث بالرقم المرجعي، اسم الزبون، أو عنوان الوثيقة...")
        self.txt_search.textChanged.connect(self.refresh_archive)

        btn_open = QPushButton("📝 فتح في المحرر")
        btn_open.setProperty("btnType", "primary")
        btn_open.clicked.connect(self._open_selected)

        btn_export = QPushButton("📄 تصدير Word")
        btn_export.clicked.connect(self._export_selected)

        btn_del = QPushButton("🗑️ حذف")
        btn_del.setProperty("btnType", "danger")
        btn_del.clicked.connect(self._delete_selected)

        top.addWidget(self.txt_search, 3)
        top.addWidget(btn_open)
        top.addWidget(btn_export)
        top.addWidget(btn_del)
        layout.addLayout(top)

        self.tbl = QTableWidget(0, 6)
        self.tbl.setHorizontalHeaderLabels(
            ["الرقم المرجعي", "عنوان الوثيقة", "القسم", "اسم الزبون", "الأتعاب (دج)", "تاريخ التحرير"]
        )
        self.tbl.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl.setSelectionBehavior(QTableWidget.SelectRows)
        self.tbl.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.tbl, 1)

        root.addWidget(card, 1)

    def refresh_archive(self) -> None:
        self._docs = self.db.list_archive(self.txt_search.text())
        self.tbl.setRowCount(len(self._docs))
        for i, d in enumerate(self._docs):
            self.tbl.setItem(i, 0, QTableWidgetItem(d["ref_number"]))
            self.tbl.setItem(i, 1, QTableWidgetItem(d["title"]))
            self.tbl.setItem(i, 2, QTableWidgetItem(d["category_name"]))
            self.tbl.setItem(i, 3, QTableWidgetItem(d["client_name"]))
            self.tbl.setItem(i, 4, QTableWidgetItem(f"{d['fee_da']:,.0f}"))
            self.tbl.setItem(i, 5, QTableWidgetItem(d["created_at"]))

    def _selected_doc(self):
        row = self.tbl.currentRow()
        if 0 <= row < len(self._docs):
            return self._docs[row]
        return None

    def _open_selected(self) -> None:
        doc = self._selected_doc()
        if doc:
            self.open_in_editor.emit(doc["title"], doc["content"], doc["direction"])

    def _export_selected(self) -> None:
        doc = self._selected_doc()
        if not doc:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "تصدير إلى Word", f"{doc['ref_number']}.docx", "Word Documents (*.docx)"
        )
        if path:
            export_to_docx(path, doc["content"], title=doc["title"], direction=doc["direction"])
            QMessageBox.information(self, "تم التصدير", f"تم حفظ الملف:\n{path}")

    def _delete_selected(self) -> None:
        doc = self._selected_doc()
        if not doc:
            return
        reply = QMessageBox.question(self, "تأكيد الحذف", "هل تريد حذف هذه الوثيقة من الأرشيف؟")
        if reply == QMessageBox.Yes:
            self.db.delete_archived_document(doc["id"])
            self.refresh_archive()
            self.data_changed.emit()
