"""
وحدة قاعدة البيانات المحلية (SQLite Database Layer)
تدير: المستخدمين، الأقسام، النماذج، أرشيف التحريرات، المهام الإضافية،
خزينة الملفات والمستندات المخزنة، المكتبة القانونية والاجتهادات القضائية، وسجل التحديثات.
"""

import os
import re
import shutil
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from core import APP_VERSION, OWNER_TITLE
from core.auth import DEFAULT_PASSWORD, DEFAULT_USERNAME, hash_password, verify_password
from core.legal_data import DEFAULT_LEGAL_ITEMS
from core.templates_data import DEFAULT_CATEGORIES, DEFAULT_TEMPLATES


def get_app_data_dir() -> str:
    if os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
        folder = os.path.join(base, "KatibPro")
    else:
        folder = os.path.join(os.path.expanduser("~"), ".katibpro")
    os.makedirs(folder, exist_ok=True)
    return folder


def get_default_db_path() -> str:
    return os.path.join(get_app_data_dir(), "katibpro.db")


def get_vault_dir() -> str:
    folder = os.path.join(get_app_data_dir(), "vault_files")
    os.makedirs(folder, exist_ok=True)
    return folder


class DatabaseManager:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or get_default_db_path()
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._init_schema()
        self._seed_defaults()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    full_name TEXT DEFAULT 'بن عامر محمد — كاتب عمومي معتمد',
                    role TEXT DEFAULT 'admin',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    icon TEXT DEFAULT '📁',
                    direction TEXT DEFAULT 'rtl',
                    description TEXT DEFAULT '',
                    sort_order INTEGER DEFAULT 100
                );

                CREATE TABLE IF NOT EXISTS templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    uid TEXT UNIQUE NOT NULL,
                    category_code TEXT NOT NULL,
                    title TEXT NOT NULL,
                    language TEXT DEFAULT 'ar',
                    direction TEXT DEFAULT 'rtl',
                    content TEXT NOT NULL,
                    is_custom INTEGER DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (category_code) REFERENCES categories(code) ON UPDATE CASCADE
                );

                CREATE TABLE IF NOT EXISTS documents_archive (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ref_number TEXT UNIQUE NOT NULL,
                    title TEXT NOT NULL,
                    category_name TEXT NOT NULL,
                    client_name TEXT NOT NULL,
                    client_phone TEXT DEFAULT '',
                    fee_da REAL DEFAULT 0,
                    direction TEXT DEFAULT 'rtl',
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS custom_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    task_type TEXT DEFAULT 'مهمة إضافية',
                    client_name TEXT DEFAULT '',
                    client_phone TEXT DEFAULT '',
                    status TEXT DEFAULT 'قيد الانتظار',
                    priority TEXT DEFAULT 'متوسطة',
                    fee_da REAL DEFAULT 0,
                    due_date TEXT DEFAULT '',
                    notes TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS stored_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    category TEXT DEFAULT 'مستندات عامة',
                    client_name TEXT DEFAULT '',
                    original_filename TEXT NOT NULL,
                    stored_path TEXT NOT NULL,
                    file_ext TEXT DEFAULT '',
                    file_size INTEGER DEFAULT 0,
                    notes TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS legal_library (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    reference TEXT DEFAULT '',
                    content TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS updates_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    version TEXT NOT NULL,
                    package_name TEXT NOT NULL,
                    notes TEXT DEFAULT '',
                    items_added INTEGER DEFAULT 0,
                    items_updated INTEGER DEFAULT 0,
                    applied_at TEXT NOT NULL
                );
                """
            )

    def _seed_defaults(self) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM users WHERE username = ?", (DEFAULT_USERNAME,)
            ).fetchone()
            if not row:
                salt, digest = hash_password(DEFAULT_PASSWORD)
                conn.execute(
                    """
                    INSERT INTO users (username, password_salt, password_hash, full_name, role, created_at)
                    VALUES (?, ?, ?, ?, 'admin', ?)
                    """,
                    (DEFAULT_USERNAME, salt, digest, OWNER_TITLE, now),
                )

            default_settings = {
                "app_version": APP_VERSION,
                "office_name": OWNER_TITLE,
                "office_address": "الجزائر",
                "office_phone": "",
                "office_accreditation": "",
                "gemini_api_key": "",
            }
            for k, v in default_settings.items():
                conn.execute(
                    "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v)
                )

            for cat in DEFAULT_CATEGORIES:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO categories (code, name, icon, direction, description, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cat["code"],
                        cat["name"],
                        cat["icon"],
                        cat["direction"],
                        cat["description"],
                        cat["sort_order"],
                    ),
                )

            for tpl in DEFAULT_TEMPLATES:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO templates
                    (uid, category_code, title, language, direction, content, is_custom, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, 0, ?)
                    """,
                    (
                        tpl["uid"],
                        tpl["category_code"],
                        tpl["title"],
                        tpl["language"],
                        tpl["direction"],
                        tpl["content"],
                        now,
                    ),
                )

            # تعبئة المكتبة القانونية الافتراضية مرة واحدة إذا كانت فارغة
            legal_cnt = conn.execute("SELECT COUNT(*) FROM legal_library").fetchone()[0]
            if legal_cnt == 0:
                for item in DEFAULT_LEGAL_ITEMS:
                    conn.execute(
                        """
                        INSERT INTO legal_library (category, title, reference, content, updated_at)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (item["category"], item["title"], item["reference"], item["content"], now),
                    )

    # ---------------- المصادقة ----------------
    def authenticate(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username.strip(),)
            ).fetchone()
            if not row:
                return None
            if verify_password(password, row["password_salt"], row["password_hash"]):
                return dict(row)
            return None

    def change_password(self, username: str, old_password: str, new_password: str) -> Tuple[bool, str]:
        if len(new_password) < 6:
            return False, "يجب أن تتكون كلمة المرور الجديدة من 6 أحرف على الأقل."
        user = self.authenticate(username, old_password)
        if not user:
            return False, "كلمة المرور الحالية غير صحيحة."
        salt, digest = hash_password(new_password)
        with self._connect() as conn:
            conn.execute(
                "UPDATE users SET password_salt = ?, password_hash = ? WHERE username = ?",
                (salt, digest, username),
            )
        return True, "تم تحديث كلمة المرور بنجاح."

    # ---------------- الإعدادات ----------------
    def get_settings(self) -> Dict[str, str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
            return {r["key"]: r["value"] for r in rows}

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )

    # ---------------- الأقسام والنماذج ----------------
    def list_categories(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM categories ORDER BY sort_order ASC, id ASC").fetchall()
            return [dict(r) for r in rows]

    def add_category(
        self, code: str, name: str, icon: str = "📁", direction: str = "rtl", description: str = ""
    ) -> Tuple[bool, str]:
        clean_code = re.sub(r"[^a-zA-Z0-9_]", "_", code.strip().lower())
        if not clean_code or not name.strip():
            return False, "يرجى إدخال رمز واسم القسم."
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO categories (code, name, icon, direction, description, sort_order)
                    VALUES (?, ?, ?, ?, ?, 90)
                    """,
                    (clean_code, name.strip(), icon, direction, description.strip()),
                )
            return True, "تمت إضافة القسم بنجاح."
        except sqlite3.IntegrityError:
            return False, "رمز القسم موجود مسبقاً."

    def list_templates(
        self, category_code: Optional[str] = None, search_query: str = ""
    ) -> List[Dict[str, Any]]:
        query = """
            SELECT t.*, c.name AS category_name, c.icon AS category_icon
            FROM templates t
            JOIN categories c ON c.code = t.category_code
            WHERE 1=1
        """
        params: List[Any] = []
        if category_code and category_code != "all":
            query += " AND t.category_code = ?"
            params.append(category_code)
        if search_query.strip():
            like = f"%{search_query.strip()}%"
            query += " AND (t.title LIKE ? OR t.content LIKE ? OR c.name LIKE ?)"
            params.extend([like, like, like])
        query += " ORDER BY c.sort_order ASC, t.id ASC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def get_template(self, template_id: int) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT t.*, c.name AS category_name
                FROM templates t
                JOIN categories c ON c.code = t.category_code
                WHERE t.id = ?
                """,
                (template_id,),
            ).fetchone()
            return dict(row) if row else None

    def save_custom_template(
        self,
        category_code: str,
        title: str,
        content: str,
        language: str = "ar",
        direction: str = "rtl",
        template_id: Optional[int] = None,
    ) -> int:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            if template_id:
                conn.execute(
                    """
                    UPDATE templates
                    SET category_code = ?, title = ?, content = ?, language = ?, direction = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (category_code, title.strip(), content, language, direction, now, template_id),
                )
                return template_id
            uid = f"custom_{int(datetime.now().timestamp() * 1000)}"
            cur = conn.execute(
                """
                INSERT INTO templates (uid, category_code, title, language, direction, content, is_custom, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (uid, category_code, title.strip(), language, direction, content, now),
            )
            return int(cur.lastrowid)

    def delete_template(self, template_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM templates WHERE id = ?", (template_id,))

    # ---------------- أرشيف التحريرات ----------------
    def generate_ref_number(self) -> str:
        year = datetime.now().year
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM documents_archive WHERE ref_number LIKE ?",
                (f"KW-{year}-%",),
            ).fetchone()
            seq = (row["cnt"] if row else 0) + 1
            return f"KW-{year}-{seq:04d}"

    def archive_document(
        self,
        title: str,
        category_name: str,
        client_name: str,
        content: str,
        client_phone: str = "",
        fee_da: float = 0.0,
        direction: str = "rtl",
    ) -> str:
        ref = self.generate_ref_number()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO documents_archive
                (ref_number, title, category_name, client_name, client_phone, fee_da, direction, content, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ref,
                    title.strip() or "وثيقة محررة",
                    category_name.strip() or "عام",
                    client_name.strip() or "زبون غير محدد",
                    client_phone.strip(),
                    float(fee_da or 0.0),
                    direction,
                    content,
                    now,
                ),
            )
        return ref

    def list_archive(self, search_query: str = "") -> List[Dict[str, Any]]:
        query = "SELECT * FROM documents_archive WHERE 1=1"
        params: List[Any] = []
        if search_query.strip():
            like = f"%{search_query.strip()}%"
            query += " AND (ref_number LIKE ? OR title LIKE ? OR client_name LIKE ? OR category_name LIKE ?)"
            params.extend([like, like, like, like])
        query += " ORDER BY id DESC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def delete_archived_document(self, doc_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM documents_archive WHERE id = ?", (doc_id,))

    # ---------------- المهام الإضافية والمنجزة ----------------
    def list_tasks(self, status_filter: str = "الكل") -> List[Dict[str, Any]]:
        query = "SELECT * FROM custom_tasks WHERE 1=1"
        params: List[Any] = []
        if status_filter and status_filter != "الكل":
            query += " AND status = ?"
            params.append(status_filter)
        query += " ORDER BY id DESC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def save_task(
        self,
        title: str,
        task_type: str,
        client_name: str,
        client_phone: str,
        status: str,
        priority: str,
        fee_da: float,
        due_date: str,
        notes: str,
        task_id: Optional[int] = None,
    ) -> int:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            if task_id:
                conn.execute(
                    """
                    UPDATE custom_tasks
                    SET title=?, task_type=?, client_name=?, client_phone=?, status=?,
                        priority=?, fee_da=?, due_date=?, notes=?
                    WHERE id=?
                    """,
                    (
                        title.strip(),
                        task_type.strip(),
                        client_name.strip(),
                        client_phone.strip(),
                        status,
                        priority,
                        float(fee_da or 0.0),
                        due_date.strip(),
                        notes.strip(),
                        task_id,
                    ),
                )
                return task_id
            cur = conn.execute(
                """
                INSERT INTO custom_tasks
                (title, task_type, client_name, client_phone, status, priority, fee_da, due_date, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    title.strip(),
                    task_type.strip() or "مهمة إضافية",
                    client_name.strip(),
                    client_phone.strip(),
                    status,
                    priority,
                    float(fee_da or 0.0),
                    due_date.strip(),
                    notes.strip(),
                    now,
                ),
            )
            return int(cur.lastrowid)

    def delete_task(self, task_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM custom_tasks WHERE id = ?", (task_id,))

    # ---------------- خزينة الملفات والمستندات ----------------
    def store_file(
        self,
        source_path: str,
        title: str,
        category: str = "مستندات عامة",
        client_name: str = "",
        notes: str = "",
    ) -> int:
        if not os.path.isfile(source_path):
            raise FileNotFoundError("الملف المحدد غير موجود.")
        orig_name = os.path.basename(source_path)
        ext = os.path.splitext(orig_name)[1].lower()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        dest_name = f"doc_{stamp}{ext}"
        dest_path = os.path.join(get_vault_dir(), dest_name)
        shutil.copy2(source_path, dest_path)
        size = os.path.getsize(dest_path)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO stored_files
                (title, category, client_name, original_filename, stored_path, file_ext, file_size, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    title.strip() or orig_name,
                    category.strip() or "مستندات عامة",
                    client_name.strip(),
                    orig_name,
                    dest_path,
                    ext,
                    size,
                    notes.strip(),
                    now,
                ),
            )
            return int(cur.lastrowid)

    def list_stored_files(self, search_query: str = "") -> List[Dict[str, Any]]:
        query = "SELECT * FROM stored_files WHERE 1=1"
        params: List[Any] = []
        if search_query.strip():
            like = f"%{search_query.strip()}%"
            query += " AND (title LIKE ? OR category LIKE ? OR client_name LIKE ? OR original_filename LIKE ? OR notes LIKE ?)"
            params.extend([like, like, like, like, like])
        query += " ORDER BY id DESC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def delete_stored_file(self, file_id: int) -> None:
        with self._connect() as conn:
            row = conn.execute("SELECT stored_path FROM stored_files WHERE id = ?", (file_id,)).fetchone()
            if row and row["stored_path"] and os.path.isfile(row["stored_path"]):
                try:
                    os.remove(row["stored_path"])
                except OSError:
                    pass
            conn.execute("DELETE FROM stored_files WHERE id = ?", (file_id,))

    # ---------------- المكتبة القانونية والاجتهادات القضائية ----------------
    def list_legal_items(self, category: str = "الكل", search_query: str = "") -> List[Dict[str, Any]]:
        query = "SELECT * FROM legal_library WHERE 1=1"
        params: List[Any] = []
        if category and category != "الكل":
            query += " AND category = ?"
            params.append(category)
        if search_query.strip():
            like = f"%{search_query.strip()}%"
            query += " AND (title LIKE ? OR reference LIKE ? OR content LIKE ? OR category LIKE ?)"
            params.extend([like, like, like, like])
        query += " ORDER BY id DESC"
        with self._connect() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def save_legal_item(
        self,
        category: str,
        title: str,
        reference: str,
        content: str,
        item_id: Optional[int] = None,
    ) -> int:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            if item_id:
                conn.execute(
                    """
                    UPDATE legal_library
                    SET category=?, title=?, reference=?, content=?, updated_at=?
                    WHERE id=?
                    """,
                    (category.strip(), title.strip(), reference.strip(), content.strip(), now, item_id),
                )
                return item_id
            cur = conn.execute(
                """
                INSERT INTO legal_library (category, title, reference, content, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (category.strip(), title.strip(), reference.strip(), content.strip(), now),
            )
            return int(cur.lastrowid)

    def delete_legal_item(self, item_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM legal_library WHERE id = ?", (item_id,))

    # ---------------- الإحصائيات والنسخ الاحتياطي ----------------
    def get_dashboard_stats(self) -> Dict[str, Any]:
        with self._connect() as conn:
            tpl_cnt = conn.execute("SELECT COUNT(*) FROM templates").fetchone()[0]
            cat_cnt = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
            arch_cnt = conn.execute("SELECT COUNT(*) FROM documents_archive").fetchone()[0]
            arch_rev = conn.execute("SELECT COALESCE(SUM(fee_da), 0) FROM documents_archive").fetchone()[0]
            task_open = conn.execute(
                "SELECT COUNT(*) FROM custom_tasks WHERE status != 'مكتمل'"
            ).fetchone()[0]
            task_done = conn.execute(
                "SELECT COUNT(*) FROM custom_tasks WHERE status = 'مكتمل'"
            ).fetchone()[0]
            task_rev = conn.execute(
                "SELECT COALESCE(SUM(fee_da), 0) FROM custom_tasks WHERE status = 'مكتمل'"
            ).fetchone()[0]
            vault_cnt = conn.execute("SELECT COUNT(*) FROM stored_files").fetchone()[0]
            legal_cnt = conn.execute("SELECT COUNT(*) FROM legal_library").fetchone()[0]
            return {
                "templates_count": tpl_cnt,
                "categories_count": cat_cnt,
                "archive_count": arch_cnt,
                "open_tasks_count": task_open,
                "completed_tasks_count": task_done,
                "vault_files_count": vault_cnt,
                "legal_items_count": legal_cnt,
                "total_revenue_da": float(arch_rev) + float(task_rev),
            }

    def list_updates_log(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM updates_log ORDER BY id DESC").fetchall()
            return [dict(r) for r in rows]

    def backup_database(self, destination_path: str) -> str:
        os.makedirs(os.path.dirname(os.path.abspath(destination_path)), exist_ok=True)
        shutil.copy2(self.db_path, destination_path)
        return destination_path

    def restore_database(self, source_path: str) -> None:
        if not os.path.isfile(source_path):
            raise FileNotFoundError("ملف النسخة الاحتياطية غير موجود.")
        shutil.copy2(source_path, self.db_path)
