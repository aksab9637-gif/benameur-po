"""
مكتبة التحريرات الذكية والمحرر (Smart Document Library & Editor Widget)
تدعم: ضبط صفحة الكتابة بدقة للعربية (RTL) وللفرنسية والإنجليزية (LTR)،
زر الحفظ باسم (Word / PDF / TXT)، الحفظ في الأرشيف، الطباعة،
وربط مباشر مع المساعد الذكي (AI) والمكتبة القانونية.
"""

from datetime import datetime
from typing import Dict, Optional

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QTextBlockFormat
from PyQt5.QtPrintSupport import QPrintDialog, QPrinter
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core import OWNER_TITLE
from core.database import DatabaseManager
from core.exporter import export_to_docx, extract_placeholders, fill_placeholders


class SaveArchiveDialog(QDialog):
    def __init__(self, default_title: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("حفظ الوثيقة في أرشيف المكتب")
        self.setFixedWidth(420)
        self.setLayoutDirection(Qt.RightToLeft)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.txt_title = QLineEdit(default_title)
        self.txt_client = QLineEdit()
        self.txt_client.setPlaceholderText("اسم ولقب الزبون")
        self.txt_phone = QLineEdit()
        self.txt_phone.setPlaceholderText("رقم الهاتف (اختياري)")
        self.spin_fee = QDoubleSpinBox()
        self.spin_fee.setRange(0, 10000000)
        self.spin_fee.setSuffix(" دج")
        self.spin_fee.setDecimals(0)
        self.spin_fee.setValue(500)

        form.addRow("عنوان الوثيقة:", self.txt_title)
        form.addRow("اسم الزبون:", self.txt_client)
        form.addRow("هاتف الزبون:", self.txt_phone)
        form.addRow("أتعاب التحرير:", self.spin_fee)
        layout.addLayout(form)

        row = QHBoxLayout()
        btn_ok = QPushButton("💾 حفظ في الأرشيف")
        btn_ok.setProperty("btnType", "primary")
        btn_ok.clicked.connect(self.accept)
        btn_cancel = QPushButton("إلغاء")
        btn_cancel.setProperty("btnType", "secondary")
        btn_cancel.clicked.connect(self.reject)
        row.addWidget(btn_ok)
        row.addWidget(btn_cancel)
        layout.addLayout(row)


class LibraryWidget(QWidget):
    data_changed = pyqtSignal()
    request_ai_assistant = pyqtSignal(str)
    request_legal_library = pyqtSignal()

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self.current_template: Optional[dict] = None
        self.current_direction = "rtl"
        self.raw_template_text = ""
        self.placeholder_inputs: Dict[str, QLineEdit] = {}

        self._build_ui()
        self.refresh_categories_and_templates()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        # الشريط الأول: أزرار التحرير والحفظ باسم والذكاء الاصطناعي والمكتبة القانونية
        toolbar = QFrame()
        toolbar.setObjectName("Card")
        tb_v = QVBoxLayout(toolbar)
        tb_v.setContentsMargins(10, 8, 10, 8)
        tb_v.setSpacing(6)

        row1 = QHBoxLayout()
        row1.setSpacing(6)

        btn_new_tpl = QPushButton("➕ نموذج جديد")
        btn_new_tpl.setProperty("btnType", "primary")
        btn_new_tpl.clicked.connect(self._create_new_template)

        btn_save_tpl = QPushButton("📝 حفظ في المكتبة")
        btn_save_tpl.clicked.connect(self._save_current_as_template)

        btn_save_as = QPushButton("💾 حفظ باسم (Save As)")
        btn_save_as.setProperty("btnType", "accent")
        btn_save_as.clicked.connect(self._save_as_file)

        btn_archive = QPushButton("🗂️ حفظ في الأرشيف")
        btn_archive.clicked.connect(self._save_to_archive)

        btn_print = QPushButton("🖨️ طباعة")
        btn_print.setProperty("btnType", "primary")
        btn_print.clicked.connect(self._print_document)

        btn_ai = QPushButton("🤖 المساعد الذكي")
        btn_ai.setProperty("btnType", "ai")
        btn_ai.clicked.connect(lambda: self.request_ai_assistant.emit(self.editor.toPlainText()))

        btn_legal = QPushButton("⚖️ المكتبة القانونية")
        btn_legal.setProperty("btnType", "ai")
        btn_legal.clicked.connect(self.request_legal_library.emit)

        for b in (btn_new_tpl, btn_save_tpl, btn_save_as, btn_archive, btn_print, btn_ai, btn_legal):
            row1.addWidget(b)
        row1.addStretch()

        # الشريط الثاني: ضبط اتجاه صفحة الكتابة حسب اللغة (عربية RTL / فرنسية وإنجليزية LTR)
        row2 = QHBoxLayout()
        row2.setSpacing(8)

        lbl_lang = QLabel("ضبط اتجاه صفحة الكتابة:")
        lbl_lang.setStyleSheet("font-weight: 700; color: #4A2C1A;")

        self.btn_ar_rtl = QPushButton("🇩🇿 العربية (يمين ◄ يسار RTL)")
        self.btn_ar_rtl.setProperty("btnType", "primary")
        self.btn_ar_rtl.clicked.connect(lambda: self._set_editor_direction("rtl"))

        self.btn_fr_en_ltr = QPushButton("🇫🇷 Français / 🇬🇧 English (يسار ► يمين LTR)")
        self.btn_fr_en_ltr.setProperty("btnType", "secondary")
        self.btn_fr_en_ltr.clicked.connect(lambda: self._set_editor_direction("ltr"))

        btn_add_cat = QPushButton("📁 إضافة قسم جديد")
        btn_add_cat.setProperty("btnType", "secondary")
        btn_add_cat.clicked.connect(self._add_new_category)

        btn_pdf = QPushButton("📕 تصدير PDF")
        btn_pdf.setProperty("btnType", "secondary")
        btn_pdf.clicked.connect(self._export_pdf)

        row2.addWidget(lbl_lang)
        row2.addWidget(self.btn_ar_rtl)
        row2.addWidget(self.btn_fr_en_ltr)
        row2.addStretch()
        row2.addWidget(btn_pdf)
        row2.addWidget(btn_add_cat)

        tb_v.addLayout(row1)
        tb_v.addLayout(row2)
        root.addWidget(toolbar)

        # التقسيم الرئيسي
        splitter = QSplitter(Qt.Horizontal)

        # 1) العمود الأيمن: الأقسام والبحث
        left_panel = QFrame()
        left_panel.setObjectName("Card")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(10, 10, 10, 10)
        left_layout.setSpacing(8)

        left_layout.addWidget(QLabel("تصفية حسب القسم:"))
        self.cmb_category = QComboBox()
        self.cmb_category.currentIndexChanged.connect(self._load_templates_list)
        left_layout.addWidget(self.cmb_category)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 ابحث في التحريرات والعقود...")
        self.txt_search.textChanged.connect(self._load_templates_list)
        left_layout.addWidget(self.txt_search)

        self.list_templates = QListWidget()
        self.list_templates.currentItemChanged.connect(self._on_template_selected)
        left_layout.addWidget(self.list_templates, 1)

        btn_del_tpl = QPushButton("🗑️ حذف النموذج المحدد")
        btn_del_tpl.setProperty("btnType", "danger")
        btn_del_tpl.clicked.connect(self._delete_selected_template)
        left_layout.addWidget(btn_del_tpl)

        # 2) العمود الأوسط: صفحة الكتابة
        center_panel = QFrame()
        center_panel.setObjectName("Card")
        center_layout = QVBoxLayout(center_panel)
        center_layout.setContentsMargins(12, 10, 12, 10)
        center_layout.setSpacing(8)

        title_row = QHBoxLayout()
        title_row.addWidget(QLabel("عنوان الوثيقة:"))
        self.txt_doc_title = QLineEdit()
        self.txt_doc_title.setPlaceholderText("عنوان التحرير أو العقد...")
        title_row.addWidget(self.txt_doc_title, 1)
        center_layout.addLayout(title_row)

        self.editor = QTextEdit()
        self.editor.setFont(QFont("Traditional Arabic", 15))
        self.editor.setPlaceholderText(
            "اختر نموذجاً من القائمة اليمنى لبدء التحرير، أو اضغط على 'نموذج جديد' للكتابة الحرة..."
        )
        center_layout.addWidget(self.editor, 1)

        # 3) العمود الأيسر: الحقول الذكية
        right_panel = QFrame()
        right_panel.setObjectName("Card")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(10, 10, 10, 10)
        right_layout.setSpacing(8)

        lbl_fields = QLabel("⚡ ملء الحقول التلقائي")
        lbl_fields.setStyleSheet("font-size: 14px; font-weight: 700; color: #4A2C1A;")
        right_layout.addWidget(lbl_fields)

        self.fields_scroll = QScrollArea()
        self.fields_scroll.setWidgetResizable(True)
        self.fields_container = QWidget()
        self.fields_form = QFormLayout(self.fields_container)
        self.fields_scroll.setWidget(self.fields_container)
        right_layout.addWidget(self.fields_scroll, 1)

        btn_apply_fields = QPushButton("✨ تطبيق البيانات على الوثيقة")
        btn_apply_fields.setProperty("btnType", "primary")
        btn_apply_fields.clicked.connect(self._apply_placeholders)
        right_layout.addWidget(btn_apply_fields)

        btn_reset_fields = QPushButton("↺ إعادة النص الأصلي للنموذج")
        btn_reset_fields.setProperty("btnType", "secondary")
        btn_reset_fields.clicked.connect(self._reset_to_raw_template)
        right_layout.addWidget(btn_reset_fields)

        splitter.addWidget(left_panel)
        splitter.addWidget(center_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([270, 580, 270])
        root.addWidget(splitter, 1)

    def refresh_categories_and_templates(self) -> None:
        current_code = self.cmb_category.currentData()
        self.cmb_category.blockSignals(True)
        self.cmb_category.clear()
        self.cmb_category.addItem("📚 جميع الأقسام", "all")
        for cat in self.db.list_categories():
            self.cmb_category.addItem(f"{cat['icon']} {cat['name']}", cat["code"])
        if current_code:
            idx = self.cmb_category.findData(current_code)
            if idx >= 0:
                self.cmb_category.setCurrentIndex(idx)
        self.cmb_category.blockSignals(False)
        self._load_templates_list()

    def _load_templates_list(self) -> None:
        cat_code = self.cmb_category.currentData() or "all"
        query = self.txt_search.text()
        templates = self.db.list_templates(category_code=cat_code, search_query=query)
        self.list_templates.clear()
        for tpl in templates:
            item = QListWidgetItem(f"{tpl['category_icon']}  {tpl['title']}")
            item.setData(Qt.UserRole, tpl["id"])
            self.list_templates.addItem(item)

    def _on_template_selected(self, current: QListWidgetItem, _previous) -> None:
        if not current:
            return
        tpl_id = current.data(Qt.UserRole)
        tpl = self.db.get_template(tpl_id)
        if not tpl:
            return
        self.current_template = tpl
        self.raw_template_text = tpl["content"]
        self.txt_doc_title.setText(tpl["title"])
        self.editor.setPlainText(tpl["content"])
        self._set_editor_direction(tpl.get("direction", "rtl"))
        self._rebuild_placeholder_form(tpl["content"])

    def open_document_content(self, title: str, content: str, direction: str = "rtl") -> None:
        self.current_template = None
        self.raw_template_text = content
        self.txt_doc_title.setText(title)
        self.editor.setPlainText(content)
        self._set_editor_direction(direction)
        self._rebuild_placeholder_form(content)

    def append_text_from_tool(self, text: str) -> None:
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.End)
        if self.editor.toPlainText().strip():
            cursor.insertText("\n\n")
        cursor.insertText(text)
        self.editor.setTextCursor(cursor)

    def _set_editor_direction(self, direction: str) -> None:
        """ضبط صفحة الكتابة بالكامل (العربية RTL من اليمين إلى اليسار، والفرنسية/الإنجليزية LTR من اليسار إلى اليمين)."""
        self.current_direction = direction
        opt = self.editor.document().defaultTextOption()
        fmt = QTextBlockFormat()

        if direction == "ltr":
            opt.setTextDirection(Qt.LeftToRight)
            opt.setAlignment(Qt.AlignLeft)
            fmt.setLayoutDirection(Qt.LeftToRight)
            fmt.setAlignment(Qt.AlignLeft)
            self.editor.setLayoutDirection(Qt.LeftToRight)
            self.editor.setFont(QFont("Calibri", 12))
            self.btn_fr_en_ltr.setProperty("btnType", "primary")
            self.btn_ar_rtl.setProperty("btnType", "secondary")
        else:
            opt.setTextDirection(Qt.RightToLeft)
            opt.setAlignment(Qt.AlignRight)
            fmt.setLayoutDirection(Qt.RightToLeft)
            fmt.setAlignment(Qt.AlignRight)
            self.editor.setLayoutDirection(Qt.RightToLeft)
            self.editor.setFont(QFont("Traditional Arabic", 15))
            self.btn_ar_rtl.setProperty("btnType", "primary")
            self.btn_fr_en_ltr.setProperty("btnType", "secondary")

        self.editor.document().setDefaultTextOption(opt)
        cursor = self.editor.textCursor()
        cursor.select(cursor.Document)
        cursor.mergeBlockFormat(fmt)
        cursor.clearSelection()
        self.editor.setTextCursor(cursor)

        for b in (self.btn_ar_rtl, self.btn_fr_en_ltr):
            b.style().unpolish(b)
            b.style().polish(b)

    def _rebuild_placeholder_form(self, content: str) -> None:
        while self.fields_form.count():
            child = self.fields_form.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.placeholder_inputs.clear()

        keys = extract_placeholders(content)
        today_str = datetime.now().strftime("%Y/%m/%d")
        for key in keys:
            inp = QLineEdit()
            if key in ("التاريخ", "Date"):
                inp.setText(today_str)
            inp.setPlaceholderText(key.replace("_", " "))
            self.fields_form.addRow(key.replace("_", " ") + ":", inp)
            self.placeholder_inputs[key] = inp

    def _apply_placeholders(self) -> None:
        if not self.raw_template_text:
            self.raw_template_text = self.editor.toPlainText()
        values = {k: w.text() for k, w in self.placeholder_inputs.items()}
        filled = fill_placeholders(self.raw_template_text, values)
        self.editor.setPlainText(filled)
        self._set_editor_direction(self.current_direction)

    def _reset_to_raw_template(self) -> None:
        if self.raw_template_text:
            self.editor.setPlainText(self.raw_template_text)
            self._set_editor_direction(self.current_direction)

    def _create_new_template(self) -> None:
        self.current_template = None
        self.raw_template_text = ""
        self.txt_doc_title.clear()
        self.editor.clear()
        self._rebuild_placeholder_form("")
        self.txt_doc_title.setFocus()

    def _save_current_as_template(self) -> None:
        title = self.txt_doc_title.text().strip()
        content = self.editor.toPlainText().strip()
        if not title or not content:
            QMessageBox.warning(self, "تنبيه", "يرجى إدخال عنوان ونص النموذج قبل الحفظ.")
            return

        cats = self.db.list_categories()
        cat_names = [f"{c['icon']} {c['name']}" for c in cats]
        default_idx = 0
        if self.current_template:
            for i, c in enumerate(cats):
                if c["code"] == self.current_template["category_code"]:
                    default_idx = i
                    break

        chosen, ok = QInputDialog.getItem(
            self, "حفظ في المكتبة", "اختر القسم المناسب للنموذج:", cat_names, default_idx, False
        )
        if not ok:
            return
        cat_code = cats[cat_names.index(chosen)]["code"]
        lang = "fr" if self.current_direction == "ltr" else "ar"

        tpl_id = self.current_template["id"] if self.current_template else None
        self.db.save_custom_template(
            category_code=cat_code,
            title=title,
            content=content,
            language=lang,
            direction=self.current_direction,
            template_id=tpl_id,
        )
        self.raw_template_text = content
        self._load_templates_list()
        self.data_changed.emit()
        QMessageBox.information(self, "تم الحفظ", "تم حفظ النموذج في مكتبة المكتب بنجاح.")

    def _save_as_file(self) -> None:
        """حفظ باسم بصيغة Word أو PDF أو ملف نصي في أي مجلد يختاره المستخدم."""
        content = self.editor.toPlainText().strip()
        if not content:
            QMessageBox.warning(self, "تنبيه", "لا يوجد نص لحفظه.")
            return
        default_name = (self.txt_doc_title.text().strip() or "وثيقة_بن_عامر_محمد").replace("/", "_")
        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "حفظ الوثيقة باسم (Save As)",
            f"{default_name}.docx",
            "Word Document (*.docx);;PDF Document (*.pdf);;Text File (*.txt)",
        )
        if not path:
            return

        if path.lower().endswith(".pdf") or "PDF" in selected_filter:
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            printer.setOutputFileName(path)
            self.editor.document().print_(printer)
        elif path.lower().endswith(".txt") or "Text" in selected_filter:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(content)
        else:
            if not path.lower().endswith(".docx"):
                path += ".docx"
            export_to_docx(
                output_path=path,
                content=content,
                title=self.txt_doc_title.text().strip(),
                direction=self.current_direction,
                office_header=OWNER_TITLE,
            )
        QMessageBox.information(self, "تم الحفظ باسم", f"تم حفظ الملف بنجاح في:\n{path}")

    def _delete_selected_template(self) -> None:
        item = self.list_templates.currentItem()
        if not item:
            return
        tpl_id = item.data(Qt.UserRole)
        reply = QMessageBox.question(self, "تأكيد الحذف", "هل أنت متأكد من حذف هذا النموذج من المكتبة؟")
        if reply == QMessageBox.Yes:
            self.db.delete_template(tpl_id)
            self._create_new_template()
            self._load_templates_list()
            self.data_changed.emit()

    def _add_new_category(self) -> None:
        name, ok = QInputDialog.getText(
            self, "إضافة قسم جديد", "أدخل اسم القسم الجديد:"
        )
        if not ok or not name.strip():
            return
        code = f"cat_{int(datetime.now().timestamp())}"
        success, msg = self.db.add_category(code=code, name=name.strip(), icon="📂")
        if success:
            self.refresh_categories_and_templates()
            self.data_changed.emit()
            QMessageBox.information(self, "تمت الإضافة", msg)
        else:
            QMessageBox.warning(self, "تنبيه", msg)

    def _save_to_archive(self) -> None:
        content = self.editor.toPlainText().strip()
        if not content:
            QMessageBox.warning(self, "تنبيه", "الوثيقة فارغة، لا يمكن حفظها في الأرشيف.")
            return
        dlg = SaveArchiveDialog(self.txt_doc_title.text().strip() or "تحرير جديد", self)
        if dlg.exec_() == QDialog.Accepted:
            cat_name = (
                self.current_template["category_name"]
                if self.current_template
                else "تحرير مخصص"
            )
            ref = self.db.archive_document(
                title=dlg.txt_title.text(),
                category_name=cat_name,
                client_name=dlg.txt_client.text(),
                client_phone=dlg.txt_phone.text(),
                fee_da=dlg.spin_fee.value(),
                direction=self.current_direction,
                content=content,
            )
            self.data_changed.emit()
            QMessageBox.information(
                self, "تم الأرشفة", f"تم حفظ الوثيقة في أرشيف المكتب بنجاح.\nالرقم المرجعي: {ref}"
            )

    def _export_pdf(self) -> None:
        content = self.editor.toPlainText().strip()
        if not content:
            QMessageBox.warning(self, "تنبيه", "لا يوجد نص لتصديره.")
            return
        default_name = (self.txt_doc_title.text().strip() or "وثيقة_بن_عامر_محمد").replace("/", "_")
        path, _ = QFileDialog.getSaveFileName(
            self, "تصدير إلى PDF", f"{default_name}.pdf", "PDF Files (*.pdf)"
        )
        if not path:
            return
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(path)
        self.editor.document().print_(printer)
        QMessageBox.information(self, "تم التصدير", f"تم تصدير ملف PDF بنجاح:\n{path}")

    def _print_document(self) -> None:
        printer = QPrinter(QPrinter.HighResolution)
        dialog = QPrintDialog(printer, self)
        if dialog.exec_() == QDialog.Accepted:
            self.editor.document().print_(printer)
