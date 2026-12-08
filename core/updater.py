"""
نظام التحديث عبر حزمة تحديث (Update Package Manager)
يدعم استيراد حزم التحديث بصيغة (.zip) التي تحتوي على manifest.json
لإضافة أقسام جديدة أو نماذج تحرير جديدة أو تحديث النماذج الحالية مع أخذ نسخة احتياطية تلقائية.
"""

import json
import os
import zipfile
from dataclasses import dataclass
from datetime import datetime
from typing import List, Tuple

from core.database import DatabaseManager


@dataclass
class UpdateResult:
    success: bool
    version: str
    package_name: str
    notes: str
    categories_added: int = 0
    templates_added: int = 0
    templates_updated: int = 0
    backup_path: str = ""
    error_message: str = ""


def inspect_update_package(zip_path: str) -> Tuple[bool, dict, str]:
    """فحص حزمة التحديث قبل تثبيتها للتحقق من سلامة manifest.json."""
    if not os.path.isfile(zip_path):
        return False, {}, "ملف حزمة التحديث غير موجود."
    if not zipfile.is_zipfile(zip_path):
        return False, {}, "الملف المختار ليس حزمة تحديث صالحة (يجب أن يكون بصيغة ZIP)."

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            if "manifest.json" not in zf.namelist():
                return False, {}, "حزمة التحديث تفتقد إلى ملف التعريف manifest.json."
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
    except Exception as exc:
        return False, {}, f"تعذر قراءة حزمة التحديث: {exc}"

    required = ("version", "package_name")
    for field in required:
        if field not in manifest or not str(manifest[field]).strip():
            return False, {}, f"ملف manifest.json يفتقد الحقل المطلوب: {field}"

    return True, manifest, ""


def apply_update_package(db: DatabaseManager, zip_path: str) -> UpdateResult:
    """تطبيق حزمة التحديث بأمان مع حفظ نسخة احتياطية تلقائية قبل التعديل."""
    ok, manifest, err = inspect_update_package(zip_path)
    if not ok:
        return UpdateResult(
            success=False,
            version="",
            package_name=os.path.basename(zip_path),
            notes="",
            error_message=err,
        )

    # نسخة احتياطية تلقائية قبل التحديث
    backup_dir = os.path.join(os.path.dirname(os.path.abspath(db.db_path)), "backups")
    os.makedirs(backup_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(backup_dir, f"pre_update_{stamp}.db")
    db.backup_database(backup_path)

    version = str(manifest["version"]).strip()
    package_name = str(manifest["package_name"]).strip()
    notes = str(manifest.get("notes", "")).strip()

    categories_payload: List[dict] = list(manifest.get("categories", []))
    templates_payload: List[dict] = list(manifest.get("templates", []))

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            if "categories.json" in zf.namelist():
                categories_payload.extend(
                    json.loads(zf.read("categories.json").decode("utf-8"))
                )
            if "templates.json" in zf.namelist():
                templates_payload.extend(
                    json.loads(zf.read("templates.json").decode("utf-8"))
                )
    except Exception as exc:
        return UpdateResult(
            success=False,
            version=version,
            package_name=package_name,
            notes=notes,
            backup_path=backup_path,
            error_message=f"خطأ أثناء قراءة محتوى الحزمة: {exc}",
        )

    cats_added = 0
    tpls_added = 0
    tpls_updated = 0
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        with db._connect() as conn:
            for cat in categories_payload:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO categories (code, name, icon, direction, description, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cat["code"],
                        cat["name"],
                        cat.get("icon", "📁"),
                        cat.get("direction", "rtl"),
                        cat.get("description", ""),
                        int(cat.get("sort_order", 50)),
                    ),
                )
                if cur.rowcount > 0:
                    cats_added += 1

            for tpl in templates_payload:
                existing = conn.execute(
                    "SELECT id FROM templates WHERE uid = ?", (tpl["uid"],)
                ).fetchone()
                if existing:
                    conn.execute(
                        """
                        UPDATE templates
                        SET category_code=?, title=?, language=?, direction=?, content=?, updated_at=?
                        WHERE uid=?
                        """,
                        (
                            tpl["category_code"],
                            tpl["title"],
                            tpl.get("language", "ar"),
                            tpl.get("direction", "rtl"),
                            tpl["content"],
                            now,
                            tpl["uid"],
                        ),
                    )
                    tpls_updated += 1
                else:
                    conn.execute(
                        """
                        INSERT INTO templates
                        (uid, category_code, title, language, direction, content, is_custom, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, 0, ?)
                        """,
                        (
                            tpl["uid"],
                            tpl["category_code"],
                            tpl["title"],
                            tpl.get("language", "ar"),
                            tpl.get("direction", "rtl"),
                            tpl["content"],
                            now,
                        ),
                    )
                    tpls_added += 1

            conn.execute(
                "INSERT INTO settings (key, value) VALUES ('app_version', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (version,),
            )
            conn.execute(
                """
                INSERT INTO updates_log (version, package_name, notes, items_added, items_updated, applied_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (version, package_name, notes, cats_added + tpls_added, tpls_updated, now),
            )

        return UpdateResult(
            success=True,
            version=version,
            package_name=package_name,
            notes=notes,
            categories_added=cats_added,
            templates_added=tpls_added,
            templates_updated=tpls_updated,
            backup_path=backup_path,
        )
    except Exception as exc:
        # استعادة النسخة الاحتياطية تلقائياً عند حدوث أي خطأ
        db.restore_database(backup_path)
        return UpdateResult(
            success=False,
            version=version,
            package_name=package_name,
            notes=notes,
            backup_path=backup_path,
            error_message=f"فشل تطبيق التحديث وتمت استعادة النسخة الاحتياطية تلقائياً: {exc}",
        )
