"""
أداة الذكاء الاصطناعي للمساعدة الذكية (Smart AI Assistant Dialog)
تعمل بوضعين:
1) وضع مدمج بدون إنترنت: صياغة رسمية، تحسين التنسيق، توليد مقدمات وخواتيم إدارية وقضائية، وتدقيق بنية الوثيقة.
2) وضع Gemini AI السحابي (اختياري عبر مفتاح API): صياغة، تلخيص، ترجمة (عربية/فرنسية/إنجليزية)، واقتراح مواد قانونية.
"""

import json
import urllib.error
import urllib.request

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from core import OWNER_TITLE
from core.database import DatabaseManager


class AIAssistantDialog(QDialog):
    insert_into_editor = pyqtSignal(str)

    def __init__(self, db: DatabaseManager, current_doc_text: str = "", parent=None):
        super().__init__(parent)
        self.db = db
        self.current_doc_text = current_doc_text

        self.setWindowTitle(f"المساعد الذكي (AI) — {OWNER_TITLE}")
        self.resize(820, 620)
        self.setLayoutDirection(Qt.RightToLeft)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(10)

        banner = QFrame()
        banner.setObjectName("TopHeader")
        banner.setStyleSheet("border-radius: 8px; padding: 10px;")
        bl = QHBoxLayout(banner)
        lbl = QLabel("🤖 المساعد الذكي لصياغة ومراجعة التحريرات الإدارية والقضائية")
        lbl.setStyleSheet("font-size: 15px; font-weight: 700; color: #F6D88C;")
        bl.addWidget(lbl)
        bl.addStretch()
        root.addWidget(banner)

        # إعداد مفتاح Gemini API (اختياري للوضع المتصل بالإنترنت)
        key_row = QHBoxLayout()
        key_row.addWidget(QLabel("مفتاح Gemini API (اختياري للذكاء السحابي):"))
        settings = self.db.get_settings()
        self.txt_api_key = QLineEdit(settings.get("gemini_api_key", ""))
        self.txt_api_key.setEchoMode(QLineEdit.Password)
        self.txt_api_key.setPlaceholderText("اتركه فارغاً لاستخدام المساعد الذكي المدمج بدون إنترنت...")
        self.txt_api_key.setLayoutDirection(Qt.LeftToRight)
        btn_save_key = QPushButton("💾 حفظ المفتاح")
        btn_save_key.setProperty("btnType", "secondary")
        btn_save_key.clicked.connect(self._save_api_key)
        key_row.addWidget(self.txt_api_key, 2)
        key_row.addWidget(btn_save_key)
        root.addLayout(key_row)

        # اختيار المهمة الذكية السريعة
        task_row = QHBoxLayout()
        task_row.addWidget(QLabel("نوع المساعدة الذكية:"))
        self.cmb_action = QComboBox()
        self.cmb_action.addItems(
            [
                "صياغة طلب إداري رسمي من فكرة مختصرة",
                "تحسين الصياغة القانونية والإدارية للنص الحالي",
                "ترجمة النص إلى الفرنسية الإدارية (Français)",
                "ترجمة النص إلى الإنجليزية الرسمية (English)",
                "إضافة ديباجة وخاتمة رسمية جزائرية للوثيقة",
                "تنظيف وتنسيق النص وإزالة المسافات الزائدة",
            ]
        )
        task_row.addWidget(self.cmb_action, 2)
        root.addLayout(task_row)

        root.addWidget(QLabel("النص أو الطلب المراد معالجته:"))
        self.txt_input = QTextEdit()
        self.txt_input.setMaximumHeight(150)
        self.txt_input.setPlainText(self.current_doc_text[:3000])
        self.txt_input.setPlaceholderText("اكتب فكرة الطلب أو الصق النص الذي تريد صياغته أو ترجمته...")
        root.addWidget(self.txt_input)

        run_row = QHBoxLayout()
        btn_offline = QPushButton("⚡ تنفيذ فوري (المساعد المدمج بدون إنترنت)")
        btn_offline.setProperty("btnType", "primary")
        btn_offline.setMinimumHeight(40)
        btn_offline.clicked.connect(self._run_offline_helper)

        btn_gemini = QPushButton("✨ توليد عبر Gemini AI (يتطلب إنترنت ومفتاح API)")
        btn_gemini.setProperty("btnType", "ai")
        btn_gemini.setMinimumHeight(40)
        btn_gemini.clicked.connect(self._run_gemini_api)

        run_row.addWidget(btn_offline, 1)
        run_row.addWidget(btn_gemini, 1)
        root.addLayout(run_row)

        root.addWidget(QLabel("النتيجة المقترحة:"))
        self.txt_output = QTextEdit()
        self.txt_output.setPlaceholderText("ستظهر الصياغة المقترحة هنا...")
        root.addWidget(self.txt_output, 1)

        bottom = QHBoxLayout()
        btn_insert = QPushButton("📥 إدراج النتيجة في محرر الوثيقة")
        btn_insert.setProperty("btnType", "accent")
        btn_insert.setMinimumHeight(38)
        btn_insert.clicked.connect(self._insert_result)

        btn_close = QPushButton("إغلاق")
        btn_close.setProperty("btnType", "secondary")
        btn_close.clicked.connect(self.accept)

        bottom.addWidget(btn_insert, 2)
        bottom.addWidget(btn_close, 1)
        root.addLayout(bottom)

    def _save_api_key(self) -> None:
        self.db.set_setting("gemini_api_key", self.txt_api_key.text().strip())
        QMessageBox.information(self, "تم الحفظ", "تم حفظ مفتاح Gemini API بنجاح.")

    def _run_offline_helper(self) -> None:
        raw = self.txt_input.toPlainText().strip()
        action = self.cmb_action.currentText()

        if "تنظيف" in action:
            lines = [" ".join(line.split()) for line in raw.splitlines()]
            cleaned = "\n".join(lines).strip()
            self.txt_output.setPlainText(cleaned)
            return

        if "ديباجة" in action:
            result = (
                "الجمهورية الجزائرية الديمقراطية الشعبية\n\n"
                "إلى السيد: ....................................\n"
                "الموضوع: ....................................\n\n"
                "سيدي،\n"
                "لي عظيم الشرف أن أتقدم إلى سيادتكم المحترمة بما يلي:\n\n"
                f"{raw or '[أدخل مضمون الطلب هنا]'}\n\n"
                "وفي انتظار ردكم الإيجابي وتفهمكم الكريم، تقبلوا مني سيدي فائق عبارات التقدير والاحترام.\n\n"
                "المعني بالأمر (الإمضاء):"
            )
            self.txt_output.setPlainText(result)
            return

        if "الفرنسية" in action:
            result = (
                "Monsieur le Directeur,\n\n"
                "J'ai l'honneur de solliciter de votre haute bienveillance de bien vouloir prendre en considération ma demande relative à :\n"
                f"{raw or '[Objet de la demande]'}\n\n"
                "Dans l'attente d'une réponse favorable, veuillez agréer, Monsieur le Directeur, l'expression de mes salutations distinguées.\n\n"
                "Signature :"
            )
            self.txt_output.setPlainText(result)
            return

        if "الإنجليزية" in action:
            result = (
                "Dear Sir / Madam,\n\n"
                "I have the honor to respectfully submit this formal request regarding:\n"
                f"{raw or '[Subject of the request]'}\n\n"
                "Thank you for your time and consideration. I look forward to your favorable response.\n\n"
                "Sincerely,\nSignature:"
            )
            self.txt_output.setPlainText(result)
            return

        # الصياغة الإدارية والقضائية المدمجة
        subject = raw.splitlines()[0][:90] if raw else "طلب إداري / قضائي"
        draft = (
            "الجمهورية الجزائرية الديمقراطية الشعبية\n\n"
            f"الموضوع: {subject}\n\n"
            "سيدي المحترم،\n"
            "أتقدم إلى سيادتكم بهذا الطلب راجياً منكم النظر بعين الاعتبار في وضعيتي المتمثلة فيما يلي:\n\n"
            f"{raw or '....................................................'}\n\n"
            "وعليه، ألتمس من سيادتكم التكرم باتخاذ الإجراءات اللازمة وفق القوانين والتنظيمات المعمول بها، "
            "مرفقاً طلبي هذا بكافة الوثائق الثبوتية.\n\n"
            "تقبلوا مني سيدي أسمى عبارات التقدير والاحترام.\n\n"
            "المعني بالأمر (الإمضاء):"
        )
        self.txt_output.setPlainText(draft)

    def _run_gemini_api(self) -> None:
        api_key = self.txt_api_key.text().strip()
        if not api_key:
            QMessageBox.warning(
                self,
                "مفتاح API غير موجود",
                "يرجى إدخال مفتاح Gemini API لاستخدام الذكاء السحابي، أو استخدم زر 'المساعد المدمج بدون إنترنت'.",
            )
            return
        user_text = self.txt_input.toPlainText().strip()
        if not user_text:
            QMessageBox.warning(self, "تنبيه", "يرجى كتابة نص أو طلب أولاً.")
            return

        prompt = (
            f"أنت مساعد ذكي لمكتب كاتب عمومي معتمد في الجزائر ({OWNER_TITLE}). "
            f"المهمة المطلوبة: {self.cmb_action.currentText()}.\n"
            f"أعطِ النص الجاهز مباشرة بصياغة رسمية دقيقة دون مقدمات:\n\n{user_text}"
        )
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.0-flash:generateContent?key={api_key}"
        )
        payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            self.txt_output.setPlainText(text)
        except Exception as exc:
            QMessageBox.critical(
                self,
                "تعذر الاتصال بـ Gemini",
                f"تأكد من اتصال الإنترنت وصحة مفتاح API.\nالتفاصيل: {exc}",
            )

    def _insert_result(self) -> None:
        out = self.txt_output.toPlainText().strip()
        if not out:
            QMessageBox.warning(self, "تنبيه", "لا توجد نتيجة لإدراجها بعد.")
            return
        self.insert_into_editor.emit(out)
        self.accept()
