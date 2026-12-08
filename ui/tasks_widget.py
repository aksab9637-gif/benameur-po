"""
مساحة المهام الإضافية والخدمات المخصصة (Custom Tasks & Office Services Space)
مع زر لحفظ المهمة باسم (Save As) وزر لعرض المهام المنجزة في نافذة جديدة.
"""

from datetime import datetime

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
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

from core import OWNER_TITLE
from core.database import DatabaseManager
from core.exporter import export_to_docx


class TasksWidget(QWidget):
    data_changed = pyqtSignal()
    open_completed_window = pyqtSignal()

    def __init__(self, db: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db
        self.editing_task_id = None
        self._build_ui()
        self.refresh_tasks()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(12)

        form_card = QFrame()
        form_card.setObjectName("Card")
        form_card.setFixedWidth(360)
        f_layout = QVBoxLayout(form_card)
        f_layout.setContentsMargins(14, 14, 14, 14)

        hdr = QLabel("➕ إضافة أو تعديل مهمة إضافية")
        hdr.setStyleSheet("font-size: 15px; font-weight: 700; color: #4A2C1A;")
        f_layout.addWidget(hdr)

        form = QFormLayout()
        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("مثال: إعداد ملف سجل تجاري / ترجمة وثيقة")

        self.cmb_type = QComboBox()
        self.cmb_type.setEditable(True)
        self.cmb_type.addItems(
            [
                "تحرير خاص",
                "ملف إداري / تسجيل إلكتروني",
                "ترجمة ومراجعة",
                "متابعة قضائية",
                "طباعة وتنسيق بحوث",
                "خدمة أخرى",
            ]
        )

        self.txt_client = QLineEdit()
        self.txt_client.setPlaceholderText("اسم الزبون")

        self.txt_phone = QLineEdit()
        self.txt_phone.setPlaceholderText("رقم الهاتف")

        self.cmb_status = QComboBox()
        self.cmb_status.addItems(["قيد الانتظار", "قيد الإنجاز", "مكتمل", "ملغى"])

        self.cmb_priority = QComboBox()
        self.cmb_priority.addItems(["عادية", "متوسطة", "مستعجلة"])

        self.spin_fee = QDoubleSpinBox()
        self.spin_fee.setRange(0, 10000000)
        self.spin_fee.setDecimals(0)
        self.spin_fee.setSuffix(" دج")

        self.txt_due = QLineEdit(datetime.now().strftime("%Y-%m-%d"))

        self.txt_notes = QTextEdit()
        self.txt_notes.setMaximumHeight(90)
        self.txt_notes.setPlaceholderText("تفاصيل وملاحظات المهمة...")

        form.addRow("عنوان المهمة:", self.txt_title)
        form.addRow("نوع المهمة:", self.cmb_type)
        form.addRow("الزبون:", self.txt_client)
        form.addRow("الهاتف:", self.txt_phone)
        form.addRow("الحالة:", self.cmb_status)
        form.addRow("الأولوية:", self.cmb_priority)
        form.addRow("الأتعاب:", self.spin_fee)
        form.addRow("تاريخ التسليم:", self.txt_due)
        form.addRow("ملاحظات:", self.txt_notes)
        f_layout.addLayout(form)

        btn_row = QHBoxLayout()
        btn_save = QPushButton("💾 حفظ المهمة")
        btn_save.setProperty("btnType", "primary")
        btn_save.clicked.connect(self._save_task)

        btn_save_as = QPushButton("📄 حفظ باسم")
        btn_save_as.setProperty("btnType", "accent")
        btn_save_as.clicked.connect(self._save_task_as)

        btn_clear = QPushButton("جديد")
        btn_clear.setProperty("btnType", "secondary")
        btn_clear.clicked.connect(self._clear_form)

        btn_row.addWidget(btn_save, 2)
        btn_row.addWidget(btn_save_as, 2)
        btn_row.addWidget(btn_clear, 1)
        f_layout.addLayout(btn_row)
        f_layout.addStretch()

        table_card = QFrame()
        table_card.setObjectName("Card")
        t_layout = QVBoxLayout(table_card)
        t_layout.setContentsMargins(14, 14, 14, 14)

        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("تصفية حسب الحالة:"))
        self.cmb_filter = QComboBox()
        self.cmb_filter.addItems(["الكل", "قيد الانتظار", "قيد الإنجاز", "مكتمل", "ملغى"])
        self.cmb_filter.currentTextChanged.connect(self.refresh_tasks)
        top_row.addWidget(self.cmb_filter)

        btn_completed_win = QPushButton("✅ عرض المهام المنجزة (نافذة جديدة)")
        btn_completed_win.setProperty("btnType", "primary")
        btn_completed_win.clicked.connect(self.open_completed_window.emit)
        top_row.addWidget(btn_completed_win)
        top_row.addStretch()

        btn_del = QPushButton("🗑️ حذف المهمة المحددة")
        btn_del.setProperty("btnType", "danger")
        btn_del.clicked.connect(self._delete_selected)
        top_row.addWidget(btn_del)
        t_layout.addLayout(top_row)

        self.tbl_tasks = QTableWidget(0, 7)
        self.tbl_tasks.setHorizontalHeaderLabels(
            ["العنوان", "النوع", "الزبون", "الحالة", "الأولوية", "الأتعاب (دج)", "تاريخ التسليم"]
        )
        self.tbl_tasks.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_tasks.setSelectionBehavior(QTableWidget.SelectRows)
        self.tbl_tasks.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_tasks.cellClicked.connect(self._on_row_clicked)
        t_layout.addWidget(self.tbl_tasks, 1)

        root.addWidget(form_card)
        root.addWidget(table_card, 1)

    def refresh_tasks(self) -> None:
        self._tasks = self.db.list_tasks(self.cmb_filter.currentText())
        self.tbl_tasks.setRowCount(len(self._tasks))
        for i, t in enumerate(self._tasks):
            self.tbl_tasks.setItem(i, 0, QTableWidgetItem(t["title"]))
            self.tbl_tasks.setItem(i, 1, QTableWidgetItem(t["task_type"]))
            self.tbl_tasks.setItem(i, 2, QTableWidgetItem(t["client_name"]))
            self.tbl_tasks.setItem(i, 3, QTableWidgetItem(t["status"]))
            self.tbl_tasks.setItem(i, 4, QTableWidgetItem(t["priority"]))
            self.tbl_tasks.setItem(i, 5, QTableWidgetItem(f"{t['fee_da']:,.0f}"))
            self.tbl_tasks.setItem(i, 6, QTableWidgetItem(t["due_date"]))

    def _on_row_clicked(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._tasks):
            t = self._tasks[row]
            self.editing_task_id = t["id"]
            self.txt_title.setText(t["title"])
            self.cmb_type.setCurrentText(t["task_type"])
            self.txt_client.setText(t["client_name"])
            self.txt_phone.setText(t["client_phone"])
            self.cmb_status.setCurrentText(t["status"])
            self.cmb_priority.setCurrentText(t["priority"])
            self.spin_fee.setValue(float(t["fee_da"] or 0))
            self.txt_due.setText(t["due_date"])
            self.txt_notes.setPlainText(t["notes"])

    def _save_task(self) -> None:
        if not self.txt_title.text().strip():
            QMessageBox.warning(self, "تنبيه", "يرجى إدخال عنوان المهمة.")
            return
        self.db.save_task(
            title=self.txt_title.text(),
            task_type=self.cmb_type.currentText(),
            client_name=self.txt_client.text(),
            client_phone=self.txt_phone.text(),
            status=self.cmb_status.currentText(),
            priority=self.cmb_priority.currentText(),
            fee_da=self.spin_fee.value(),
            due_date=self.txt_due.text(),
            notes=self.txt_notes.toPlainText(),
            task_id=self.editing_task_id,
        )
        self._clear_form()
        self.refresh_tasks()
        self.data_changed.emit()

    def _save_task_as(self) -> None:
        title = self.txt_title.text().strip() or "مهمة_مكتب"
        body = (
            f"عنوان المهمة: {title}\n"
            f"نوع المهمة: {self.cmb_type.currentText()}\n"
            f"الزبون: {self.txt_client.text().strip()} — الهاتف: {self.txt_phone.text().strip()}\n"
            f"الحالة: {self.cmb_status.currentText()} — الأولوية: {self.cmb_priority.currentText()}\n"
            f"الأتعاب: {self.spin_fee.value():,.0f} دج\n"
            f"تاريخ التسليم: {self.txt_due.text().strip()}\n"
            f"--------------------------------------------------\n"
            f"{self.txt_notes.toPlainText().strip()}"
        )
        path, sel = QFileDialog.getSaveFileName(
            self,
            "حفظ المهمة باسم",
            f"{title.replace('/', '_')}.docx",
            "Word Document (*.docx);;Text File (*.txt)",
        )
        if not path:
            return
        if path.lower().endswith(".txt") or "Text" in sel:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body)
        else:
            export_to_docx(path, body, title=title, direction="rtl", office_header=OWNER_TITLE)
        QMessageBox.information(self, "تم الحفظ باسم", f"تم حفظ المهمة بنجاح:\n{path}")

    def _clear_form(self) -> None:
        self.editing_task_id = None
        self.txt_title.clear()
        self.txt_client.clear()
        self.txt_phone.clear()
        self.spin_fee.setValue(0)
        self.txt_notes.clear()
        self.cmb_status.setCurrentIndex(0)

    def _delete_selected(self) -> None:
        row = self.tbl_tasks.currentRow()
        if row < 0 or row >= len(self._tasks):
            return
        reply = QMessageBox.question(self, "تأكيد الحذف", "هل تريد حذف هذه المهمة نهائياً؟")
        if reply == QMessageBox.Yes:
            self.db.delete_task(self._tasks[row]["id"])
            self._clear_form()
            self.refresh_tasks()
            self.data_changed.emit()
