# كودك — Backend حقيقي

نظام خلفي فعلي (Flask + SQLite) يستبدل التخزين المؤقت في المتصفح وتوكن تيليجرام
المكشوف، بقاعدة بيانات دائمة + تسجيل دخول آمن + لوحة تحكم لإدارة الطلبات.

## 1) التشغيل محليًا (لتجربته على جهازك قبل النشر)

```bash
cd backend
pip install -r requirements.txt --break-system-packages   # أو داخل بيئة افتراضية عادية
python create_admin.py     # ينشئ أول حساب دخول للوحة التحكم (مرة واحدة فقط)
python app.py
```

بعدها افتح: `http://127.0.0.1:5000/admin` وسجّل الدخول بالحساب الذي أنشأته.

## 2) النشر المجاني على Render (موصى به — الأسهل)

1. أنشئ حسابًا في **render.com** (مجاني)
2. ارفع مجلد `backend` هذا كمستودع على GitHub (مستودع منفصل عن ملفات الموقع)
3. في Render: **New +** → **Web Service** → اربط المستودع
4. الإعدادات:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
5. أضف متغيرات بيئة (Environment Variables) من تبويب **Environment**:
   - `SECRET_KEY` = أي نص عشوائي طويل وسري
   - `ALLOWED_ORIGIN` = رابط موقعك (مثال: `https://username.github.io`)
6. اضغط **Deploy** — سيعطيك رابطًا مثل `https://kawdak-backend.onrender.com`

⚠️ **مهم**: قاعدة بيانات SQLite على الخطة المجانية من Render لا تكون دائمة بين
عمليات إعادة النشر (تُمسح أحيانًا). لاستخدام حقيقي طويل الأمد، أضف قرصًا دائمًا
(Persistent Disk، متوفر برسوم بسيطة) أو انتقل لاحقًا لقاعدة PostgreSQL مُدارة
(Render يوفرها مجانًا لفترة محدودة ثم برسوم رمزية).

## 3) إنشاء حساب إدارة على السيرفر بعد النشر

من تبويب **Shell** في لوحة Render لخدمتك:
```bash
python create_admin.py
```

## 4) ربط الموقع/التطبيق بهذا الـ Backend

في ملف `index.html` استبدل دالة إرسال تيليجرام المباشرة بطلب لهذا الـ API:

```javascript
const API_BASE = "https://kawdak-backend.onrender.com"; // ضع رابطك هنا

async function sendRequestToBackend(payload) {
  const res = await fetch(API_BASE + "/api/requests", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  return res.json();
}
```

و لجلب عدد الطلبات الحقيقي بدل التخزين المحلي:
```javascript
const res = await fetch(API_BASE + "/api/requests/count");
const data = await res.json();
// data.count
```

## ما الذي تغيّر فعليًا مقارنة بالنسخة السابقة؟

| قبل | بعد |
|---|---|
| توكن تيليجرام مكشوف في كود الواجهة | لا توجد أي أسرار في كود الواجهة |
| لا قاعدة بيانات، فقط رسائل تيليجرام | قاعدة بيانات SQL حقيقية يمكن الاستعلام عنها وتصديرها |
| لا يوجد نظام إدارة | لوحة تحكم محمية بتسجيل دخول لعرض/تحديث حالة كل طلب |
| لا صلاحيات | حسابات إدارة منفصلة بكلمات مرور مشفّرة (لا تُخزَّن كنص صريح) |

## حدود هذه النسخة (بصراحة)

- SQLite مناسب للبداية وحتى آلاف السجلات، لكن مع نمو حقيقي كبير يُفضّل الانتقال
  إلى PostgreSQL — قاعدة الكود هنا بسيطة بما يكفي لتسهيل ذلك لاحقًا.
- لا يوجد حاليًا نظام صلاحيات متعدد المستويات (مسؤول واحد بنفس الصلاحيات) — يمكن
  إضافته لاحقًا (مثال: صلاحية "مشاهدة فقط" مقابل "تعديل كامل").
- لا يوجد تنبيه فوري (إشعار) عند وصول طلب جديد؛ يمكن إضافة ذلك عبر webhook
  لتيليجرام أو بريد إلكتروني إذا احتجته.
