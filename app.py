"""
كودك — Backend حقيقي
=====================
Flask + SQLite. يستبدل التخزين المؤقت في المتصفح وإرسال تيليجرام المباشر من الواجهة
بخادم فعلي يملك قاعدة بيانات دائمة ولوحة تحكم محمية بتسجيل دخول.

للتشغيل محليًا:
    pip install -r requirements.txt
    python create_admin.py      # ينشئ أول حساب إدارة (مرة واحدة)
    python app.py

للنشر: راجع ملف README.md المرفق (خطوات Render خطوة بخطوة).
"""
import os
from functools import wraps

from flask import Flask, request, jsonify, session, redirect, url_for, render_template, g

from database import get_db, init_db, now_iso

app = Flask(__name__)

# مفتاح الجلسة: في الإنتاج يجب ضبطه كمتغيّر بيئة SECRET_KEY (راجع README)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")

# الأصل المسموح له بالوصول للـ API (رابط الموقع/الواجهة الأمامية على GitHub Pages مثلًا)
# اضبطه كمتغيّر بيئة ALLOWED_ORIGIN في الإنتاج بدل "*"
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = ALLOWED_ORIGIN
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


with app.app_context():
    init_db()


# ---------------------------------------------------------------------------
# حماية صفحات الإدارة
# ---------------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


# ---------------------------------------------------------------------------
# API عام — يستخدمه الموقع/التطبيق مباشرة (بدون الحاجة لتوكن مكشوف كما في تيليجرام)
# ---------------------------------------------------------------------------
@app.route("/api/requests", methods=["POST", "OPTIONS"])
def create_request():
    if request.method == "OPTIONS":
        return "", 204

    data = request.get_json(silent=True) or {}
    required = ["request_type", "name", "phone", "city"]
    missing = [f for f in required if not str(data.get(f, "")).strip()]
    if missing:
        return jsonify({"error": "حقول ناقصة", "missing": missing}), 400

    if data["request_type"] not in ("customer", "merchant"):
        return jsonify({"error": "request_type يجب أن يكون customer أو merchant"}), 400

    conn = get_db()
    cur = conn.execute(
        """INSERT INTO requests (request_type, name, phone, city, category, details, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, 'new', ?)""",
        (
            data["request_type"],
            data["name"].strip(),
            data["phone"].strip(),
            data["city"].strip(),
            (data.get("category") or "").strip(),
            (data.get("details") or "").strip(),
            now_iso(),
        ),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()

    return jsonify({"id": new_id, "status": "new"}), 201


@app.route("/api/requests/count", methods=["GET"])
def requests_count():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) AS c FROM requests").fetchone()["c"]
    conn.close()
    return jsonify({"count": total})


# ---------------------------------------------------------------------------
# تسجيل الدخول للإدارة
# ---------------------------------------------------------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db()
        admin = conn.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
        conn.close()

        from werkzeug.security import check_password_hash

        if admin and check_password_hash(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            next_url = request.args.get("next") or url_for("dashboard")
            return redirect(next_url)
        error = "اسم المستخدم أو كلمة المرور غير صحيحة"

    return render_template("login.html", error=error)


@app.route("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# لوحة التحكم
# ---------------------------------------------------------------------------
@app.route("/admin")
@login_required
def dashboard():
    status_filter = request.args.get("status", "")
    type_filter = request.args.get("type", "")

    query = "SELECT * FROM requests WHERE 1=1"
    params = []
    if status_filter:
        query += " AND status = ?"
        params.append(status_filter)
    if type_filter:
        query += " AND request_type = ?"
        params.append(type_filter)
    query += " ORDER BY id DESC"

    conn = get_db()
    rows = conn.execute(query, params).fetchall()
    stats = conn.execute(
        """SELECT
             COUNT(*) AS total,
             SUM(CASE WHEN status='new' THEN 1 ELSE 0 END) AS new_count,
             SUM(CASE WHEN status='contacted' THEN 1 ELSE 0 END) AS contacted_count,
             SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) AS completed_count
           FROM requests"""
    ).fetchone()
    conn.close()

    return render_template(
        "dashboard.html",
        requests=rows,
        stats=stats,
        status_filter=status_filter,
        type_filter=type_filter,
        admin_username=session.get("admin_username"),
    )


@app.route("/admin/requests/<int:req_id>/status", methods=["POST"])
@login_required
def update_status(req_id):
    new_status = request.form.get("status")
    if new_status not in ("new", "contacted", "completed", "cancelled"):
        return jsonify({"error": "حالة غير صالحة"}), 400

    conn = get_db()
    conn.execute("UPDATE requests SET status = ? WHERE id = ?", (new_status, req_id))
    conn.commit()
    conn.close()
    return redirect(request.referrer or url_for("dashboard"))


@app.route("/")
def index():
    return redirect(url_for("login"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
