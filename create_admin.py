"""
سكربت لإنشاء حساب إدارة جديد. شغّله مرة واحدة عند إعداد النظام لأول مرة،
أو أي وقت تريد إضافة مسؤول جديد.

الاستخدام:
    python create_admin.py
"""
import getpass
from werkzeug.security import generate_password_hash

from database import get_db, init_db, now_iso

init_db()

username = input("اسم المستخدم للإدارة: ").strip()
password = getpass.getpass("كلمة المرور (لن تظهر أثناء الكتابة): ").strip()
confirm = getpass.getpass("أعد كتابة كلمة المرور: ").strip()

if not username or not password:
    print("❌ اسم المستخدم وكلمة المرور مطلوبان.")
    raise SystemExit(1)

if password != confirm:
    print("❌ كلمتا المرور غير متطابقتين.")
    raise SystemExit(1)

conn = get_db()
existing = conn.execute("SELECT id FROM admins WHERE username = ?", (username,)).fetchone()
if existing:
    print(f"❌ اسم المستخدم '{username}' موجود بالفعل.")
    raise SystemExit(1)

conn.execute(
    "INSERT INTO admins (username, password_hash, created_at) VALUES (?, ?, ?)",
    (username, generate_password_hash(password), now_iso()),
)
conn.commit()
conn.close()

print(f"✅ تم إنشاء حساب الإدارة '{username}' بنجاح.")
