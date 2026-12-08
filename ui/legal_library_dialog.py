"""
نافذة المكتبة القانونية والاجتهادات القضائية للمحكمة العليا (Legal Library & Jurisprudence Window)
تضم أزرار تحكم احترافية لتصفح القوانين الجزائرية والاجتهادات القضائية، الإضافة والتعديل،
البحث، الحفظ باسم، والإدراج المباشر في محرر الوثائق.
"""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
)

from core import OWNER_TITLE
from core.database import DatabaseManager
from core.exporter import export_to_docx
from core.legal_data import LEGAL_CATEGORIES


class LegalLibraryDialog(QDialog):
    insert_into_editor = pyqtSignal(str)

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self._items = []
        self._editing_id = None

        self.setWindowTitle(f"المكتبة القانونية والاجتهادات القضائية — {OWNER_TITLE}")
        self.resize(1100, 680)
        self.setLayoutDirection(Qt.RightToLeft)
        self._build_ui()
        self.refresh_list()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(10)

        # شريط العنوان
        header = QFrame()
        header.setObjectName("TopHeader")
        header.setStyleSheet("border-radius: 8px; padding: 10px;")
        hl = QHBoxLayout(header)
        lbl = QLabel("⚖️ المكتبة القانونية الجزائرية واجتهادات المحكمة العليا")
        lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #F6D88C;")
        hl.addWidget(lbl)
        hl.addStretch()
        root.addWidget(header)

        # شريط أزرار الأقسام القانونية السريعة
        cat_bar = QHBoxLayout()
        self.cmb_filter = QComboBox()
        self.cmb_filter.addItem("الكل")
        self.cmb_filter.addItems(LEGAL_CATEGORIES)
        self.cmb_filter.currentTextChanged.connect(self.refresh_list)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 ابحث في المواد القانونية واجتهادات المحكمة العليا...")
        self.txt_search.textChanged.connect(self.refresh_list)

        btn_new = QPushButton("➕ إضافة نص / اجتهاد جديد")
        btn_new.setProperty("btnType", "primary")
        btn_new.clicked.connect(self._clear_form)

        cat_bar.addWidget(QLabel("الفرع القانوني:"))
        cat_bar.addWidget(self.cmb_filter, 1)
        cat_bar.addWidget(self.txt_search, 2)
        cat_bar.addWidget(btn_new)
        root.addLayout(cat_bar)

        # التقسيم: قائمة النصوص | محرر وعارض النص القانوني
        splitter = QSplitter(Qt.Horizontal)

        self.list_items = QListWidget()
        self.list_items.currentRowChanged.connect(self._on_select)

        detail_card = QFrame()
        detail_card.setObjectName("Card")
        d_layout = QVBoxLayout(detail_card)
        d_layout.setContentsMargins(14, 14, 14, 14)

        form = QFormLayout()
        self.cmb_item_cat = QComboBox()
        self.cmb_item_cat.setEditable(True)
        self.cmb_item_cat.addItems(LEGAL_CATEGORIES)

        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("عنوان المادة القانونية أو مبدأ المحكمة العليا")

        self.txt_ref = QLineEdit()
        self.txt_ref.setPlaceholderText("المرجع (مثال: المادة 106 قانون مدني / قرار رقم...)")

        form.addRow("التصنيف القانوني:", self.cmb_item_cat)
        form.addRow("العنوان:", self.txt_title)
        form.addRow("المرجع / رقم القرار:", self.txt_ref)
        d_layout.addLayout(form)

        self.txt_content = QTextEdit()
        self.txt_content.setPlaceholderText("نص المادة القانونية أو حيثيات الاجتهاد القضائي...")
        d_layout.addWidget(self.txt_content, 1)

        # أزرار التحكم الاحترافية للمكتبة القانونية
        btns = QHBoxLayout()
        btn_save = QPushButton("💾 حفظ في المكتبة")
        btn_save.setProperty("btnType", "primary")
        btn_save.clicked.connect(self._save_item)

        btn_insert = QPushButton("📥 إدراج في المحرر الحالي")
        btn_insert.setProperty("btnType", "accent")
        btn_insert.clicked.connect(self._insert_text)

        btn_copy = QPushButton("📋 نسخ")
        btn_copy.setProperty("btnType", "secondary")
        btn_copy.clicked.connect(self._copy_text)

        btn_export = QPushButton("📄 حفظ باسم (Word)")
        btn_export.clicked.connect(self._export_word)

        btn_del = QPushButton("🗑️ حذف")
        btn_del.setProperty("btnType", "danger")
        btn_del.clicked.connect(self._delete_item)

        btn_close = QPushButton("إغلاق")
        btn_close.setProperty("btnType", "secondary")
        btn_close.clicked.connect(self.accept)

        for b in (btn_save, btn_insert, btn_copy, btn_export, btn_del, btn_close):
            btns.addWidget(b)
        d_layout.addLayout(btns)

        splitter.addWidget(self.list_items)
        splitter.addWidget(detail_card)
        splitter.setSizes([380, 680])
        root.addWidget(splitter, 1)

    def refresh_list(self) -> None:
        self._items = self.db.list_legal_items(
            category=self.cmb_filter.currentText(),
            search_query=self.txt_search.text(),
        )
        self.list_items.clear()
        for item in self._items:
            lw = QListWidgetItem(f"⚖️ [{item['category']}] {item['title']}")
            self.list_items.addItem(lw)

    def _on_select(self, row: int) -> None:
        if 0 <= row < len(self._items):
            it = self._items[row]
            self._editing_id = it["id"]
            self.cmb_item_cat.setCurrentText(it["category"])
            self.txt_title.setText(it["title"])
            self.txt_ref.setText(it["reference"])
            self.txt_content.setPlainText(it["content"])

    def _clear_form(self) -> None:
        self._editing_id = None
        self.txt_title.clear()
        self.txt_ref.clear()
        self.txt_content.clear()
        self.txt_title.setFocus()

    def _save_item(self) -> None:
        if not self.txt_title.text().strip() or not self.txt_content.toPlainText().strip():
            QMessageBox.warning(self, "تنبيه", "يرجى إدخال العنوان والنص القانوني.")
            return
        self.db.save_legal_item(
            category=self.cmb_item_cat.currentText(),
            title=self.txt_title.text(),
            reference=self.txt_ref.text(),
            content=self.txt_content.toPlainText(),
            item_id=self._editing_id,
        )
        self.refresh_list()
        QMessageBox.information(self, "تم الحفظ", "تم حفظ النص القانوني في المكتبة بنجاح.")

    def _delete_item(self) -> None:
        if not self._editing_id:
            return
        reply = QMessageBox.question(self, "تأكيد الحذف", "هل تريد حذف هذا النص القانوني من المكتبة؟")
        if reply == QMessageBox.Yes:
            self.db.delete_legal_item(self._editing_id)
            self._clear_form()
            self.refresh_list()

    def _formatted_citation(self) -> str:
        title = self.txt_title.text().strip()
        ref = self.txt_ref.text().strip()
        body = self.txt_content.toPlainText().strip()
        if not body:
            return ""
        header = f"• {title} ({ref}):\n" if ref else f"• {title}:\n"
        return f"{header}{body}\n"

    def _insert_text(self) -> None:
        txt = self._formatted_citation()
        if not txt:
            QMessageBox.warning(self, "تنبيه", "اختر نصاً قانونياً أولاً.")
            return
        self.insert_into_editor.emit(txt)
        QMessageBox.information(self, "تم الإدراج", "تم إدراج النص القانوني في محرر الوثيقة.")

    def _copy_text(self) -> None:
        txt = self._formatted_citation()
        if txt:
            QApplication.clipboard().setText(txt)
            QMessageBox.information(self, "تم النسخ", "تم نسخ النص القانوني إلى الحافظة.")

    def _export_word(self) -> None:
        txt = self._formatted_citation()
        if not txt:
            return
        name = (self.txt_title.text().strip() or "نص_قانوني").replace("/", "_")
        path, _ = QFileDialog.getSaveFileName(self, "حفظ باسم (Word)", f"{name}.docx", "Word (*.docx)")
        if path:
            export_to_docx(path, txt, title=self.txt_title.text().strip(), direction="rtl", office_header=OWNER_TITLE)
            QMessageBox.information(self, "تم الحفظ", f"تم حفظ الملف:\n{path}")
