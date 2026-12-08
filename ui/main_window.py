"""
النافذة الرئيسية الفاخرة لبرنامج تسيير مكتب الكاتب العمومي المعتمد
مكتب الأستاذ بن عامر محمد — كاتب عمومي معتمد
"""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from core import APP_NAME, OWNER_TITLE
from core.database import DatabaseManager
from ui.ai_assistant_dialog import AIAssistantDialog
from ui.archive_widget import ArchiveWidget
from ui.completed_tasks_dialog import CompletedTasksDialog
from ui.legal_library_dialog import LegalLibraryDialog
from ui.library_widget import LibraryWidget
from ui.settings_dialog import SettingsDialog
from ui.tasks_widget import TasksWidget
from ui.update_dialog import UpdateDialog
from ui.vault_widget import VaultWidget


class MainWindow(QMainWindow):
    def __init__(self, db: DatabaseManager, user: dict):
        super().__init__()
        self.db = db
        self.user = user
        self.nav_buttons = []

        self.setWindowTitle(f"{OWNER_TITLE}  |  {APP_NAME}")
        self.resize(1366, 840)
        self.setLayoutDirection(Qt.RightToLeft)

        self._build_ui()
        self.refresh_dashboard()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_v = QVBoxLayout(central)
        main_v.setContentsMargins(0, 0, 0, 0)
        main_v.setSpacing(0)

        # 1) الشريط العلوي الخشبي باسم الأستاذ بن عامر محمد
        header = QFrame()
        header.setObjectName("TopHeader")
        header.setFixedHeight(70)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(18, 8, 18, 8)
        h_layout.setSpacing(10)

        brand_box = QVBoxLayout()
        brand_box.setSpacing(2)
        self.lbl_owner = QLabel(f"⚖️  {OWNER_TITLE}")
        self.lbl_owner.setFont(QFont("Segoe UI", 15, QFont.Bold))
        self.lbl_owner.setStyleSheet("color: #F6D88C;")

        self.lbl_brand = QLabel(f"{APP_NAME} — الواجهة المكتبية الاحترافية")
        self.lbl_brand.setStyleSheet("color: #EFE0CC; font-size: 12px;")
        brand_box.addWidget(self.lbl_owner)
        brand_box.addWidget(self.lbl_brand)

        self.lbl_version = QLabel("")
        self.lbl_version.setStyleSheet(
            "background-color: #C68B2C; color: white; padding: 4px 10px; border-radius: 12px; font-weight: 700;"
        )

        btn_ai_top = QPushButton("🤖 المساعد الذكي")
        btn_ai_top.setProperty("btnType", "ai")
        btn_ai_top.clicked.connect(lambda: self._open_ai_assistant(self.library_page.editor.toPlainText()))

        btn_legal_top = QPushButton("⚖️ المكتبة القانونية")
        btn_legal_top.setProperty("btnType", "accent")
        btn_legal_top.clicked.connect(self._open_legal_library)

        btn_done_top = QPushButton("✅ المهام المنجزة")
        btn_done_top.setProperty("btnType", "primary")
        btn_done_top.clicked.connect(self._open_completed_tasks)

        btn_update = QPushButton("⬇️ حزمة تحديث")
        btn_update.clicked.connect(self._open_update_dialog)

        btn_settings = QPushButton("⚙️ الإعدادات")
        btn_settings.clicked.connect(self._open_settings_dialog)

        h_layout.addLayout(brand_box)
        h_layout.addWidget(self.lbl_version)
        h_layout.addStretch()
        h_layout.addWidget(btn_ai_top)
        h_layout.addWidget(btn_legal_top)
        h_layout.addWidget(btn_done_top)
        h_layout.addWidget(btn_update)
        h_layout.addWidget(btn_settings)
        main_v.addWidget(header)

        # 2) شريط المؤشرات السريعة
        kpi_bar = QFrame()
        kpi_bar.setStyleSheet("background-color: #EDE1D1; border-bottom: 1.5px solid #D4BFA3;")
        kpi_layout = QHBoxLayout(kpi_bar)
        kpi_layout.setContentsMargins(16, 7, 16, 7)
        kpi_layout.setSpacing(10)

        self.kpi_templates = self._make_kpi_label()
        self.kpi_archive = self._make_kpi_label()
        self.kpi_vault = self._make_kpi_label()
        self.kpi_tasks = self._make_kpi_label()
        self.kpi_revenue = self._make_kpi_label()

        for lbl in (
            self.kpi_templates,
            self.kpi_archive,
            self.kpi_vault,
            self.kpi_tasks,
            self.kpi_revenue,
        ):
            kpi_layout.addWidget(lbl)
        main_v.addWidget(kpi_bar)

        # 3) الجسم الرئيسي
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        side = QFrame()
        side.setObjectName("SideNav")
        side.setFixedWidth(258)
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(10, 10, 10, 10)
        side_layout.setSpacing(4)

        self.pages = QStackedWidget()
        self.library_page = LibraryWidget(self.db)
        self.tasks_page = TasksWidget(self.db)
        self.archive_page = ArchiveWidget(self.db)
        self.vault_page = VaultWidget(self.db)

        self.library_page.data_changed.connect(self._on_data_changed)
        self.library_page.request_ai_assistant.connect(self._open_ai_assistant)
        self.library_page.request_legal_library.connect(self._open_legal_library)
        self.tasks_page.data_changed.connect(self._on_data_changed)
        self.tasks_page.open_completed_window.connect(self._open_completed_tasks)
        self.archive_page.data_changed.connect(self._on_data_changed)
        self.archive_page.open_in_editor.connect(self._open_archived_in_editor)
        self.vault_page.data_changed.connect(self._on_data_changed)

        self.pages.addWidget(self.library_page)  # 0
        self.pages.addWidget(self.tasks_page)    # 1
        self.pages.addWidget(self.archive_page)  # 2
        self.pages.addWidget(self.vault_page)    # 3

        nav_items = [
            ("📚 جميع التحريرات والنماذج", lambda: self._open_library_category("all")),
            ("📄 طلبات إدارية (عربية)", lambda: self._open_library_category("admin_ar")),
            ("⚖️ طلبات قضائية متنوعة", lambda: self._open_library_category("judicial_req")),
            ("📜 عرائض ومذكرات جوابية", lambda: self._open_library_category("petitions")),
            ("🛡️ شكاوى إدارية وقضائية", lambda: self._open_library_category("complaints")),
            ("🤝 عقود مختلفة (بيع/إيجار...)", lambda: self._open_library_category("contracts")),
            ("🧾 فواتير (عربية وفرنسية)", lambda: self._open_library_category("invoices")),
            ("🌐 طلبات إدارية (فرنسية)", lambda: self._open_library_category("admin_fr")),
            ("🗄️ خزينة الملفات والمستندات", lambda: self._switch_page(3)),
            ("➕ مساحة المهام الإضافية", lambda: self._switch_page(1)),
            ("🗂️ أرشيف الوثائق والزبائن", lambda: self._switch_page(2)),
        ]

        for idx, (label, callback) in enumerate(nav_items):
            btn = QPushButton(label)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, b=btn, cb=callback: self._activate_nav(b, cb))
            side_layout.addWidget(btn)
            self.nav_buttons.append(btn)
            if idx == 0:
                btn.setProperty("active", "true")

        side_layout.addStretch()

        btn_side_legal = QPushButton("⚖️ المكتبة القانونية والاجتهادات")
        btn_side_legal.clicked.connect(self._open_legal_library)
        side_layout.addWidget(btn_side_legal)

        btn_side_done = QPushButton("✅ نافذة المهام المنجزة")
        btn_side_done.clicked.connect(self._open_completed_tasks)
        side_layout.addWidget(btn_side_done)

        btn_side_exit = QPushButton("🚪 إغلاق البرنامج")
        btn_side_exit.clicked.connect(self.close)
        side_layout.addWidget(btn_side_exit)

        body.addWidget(side)
        body.addWidget(self.pages, 1)
        main_v.addLayout(body, 1)

        status = QStatusBar()
        status.showMessage(f"{OWNER_TITLE}  —  المستخدم الحالي: {self.user['username']}  —  جاهز للعمل.")
        self.setStatusBar(status)

    def _make_kpi_label(self) -> QLabel:
        lbl = QLabel()
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet(
            "background-color: #FFFDF9; border: 1px solid #D4BFA3; border-radius: 8px; "
            "padding: 7px 10px; font-weight: 700; color: #3B2314;"
        )
        return lbl

    def _activate_nav(self, active_btn: QPushButton, callback) -> None:
        for b in self.nav_buttons:
            b.setProperty("active", "true" if b is active_btn else "false")
            b.style().unpolish(b)
            b.style().polish(b)
        callback()

    def _open_library_category(self, cat_code: str) -> None:
        self.pages.setCurrentIndex(0)
        idx = self.library_page.cmb_category.findData(cat_code)
        if idx >= 0:
            self.library_page.cmb_category.setCurrentIndex(idx)

    def _switch_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        if index == 1:
            self.tasks_page.refresh_tasks()
        elif index == 2:
            self.archive_page.refresh_archive()
        elif index == 3:
            self.vault_page.refresh_files()

    def _open_archived_in_editor(self, title: str, content: str, direction: str) -> None:
        self.pages.setCurrentIndex(0)
        self.library_page.open_document_content(title, content, direction)

    def _open_completed_tasks(self) -> None:
        dlg = CompletedTasksDialog(self.db, self)
        dlg.exec_()

    def _open_legal_library(self) -> None:
        dlg = LegalLibraryDialog(self.db, self)
        dlg.insert_into_editor.connect(self._insert_text_to_editor)
        dlg.exec_()
        self.refresh_dashboard()

    def _open_ai_assistant(self, current_text: str = "") -> None:
        dlg = AIAssistantDialog(self.db, current_text, self)
        dlg.insert_into_editor.connect(self._insert_text_to_editor)
        dlg.exec_()

    def _insert_text_to_editor(self, text: str) -> None:
        self.pages.setCurrentIndex(0)
        self.library_page.append_text_from_tool(text)

    def _on_data_changed(self) -> None:
        self.refresh_dashboard()
        self.archive_page.refresh_archive()
        self.vault_page.refresh_files()

    def refresh_dashboard(self) -> None:
        stats = self.db.get_dashboard_stats()
        settings = self.db.get_settings()
        self.lbl_version.setText(f"الإصدار {settings.get('app_version', '2.0.0')}")
        self.kpi_templates.setText(f"📚 النماذج: {stats['templates_count']}")
        self.kpi_archive.setText(f"🗂️ الأرشيف: {stats['archive_count']}")
        self.kpi_vault.setText(f"🗄️ خزينة الملفات: {stats['vault_files_count']}")
        self.kpi_tasks.setText(
            f"✅ المنجزة: {stats['completed_tasks_count']} | قيد الإنجاز: {stats['open_tasks_count']}"
        )
        self.kpi_revenue.setText(f"💰 المداخيل: {stats['total_revenue_da']:,.0f} دج")

    def _open_update_dialog(self) -> None:
        dlg = UpdateDialog(self.db, self)
        dlg.exec_()
        if dlg.updated_successfully:
            self.library_page.refresh_categories_and_templates()
            self.refresh_dashboard()

    def _open_settings_dialog(self) -> None:
        dlg = SettingsDialog(self.db, self.user["username"], self)
        dlg.exec_()
        self.refresh_dashboard()
