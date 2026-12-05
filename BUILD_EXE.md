# الحصول على WiFiSense.exe دون تثبيت Python على حاسوبك

هذا المجلد يحتوي مشروع البناء. لا يحتوي ملف EXE النهائي بعد؛ يتم إنشاؤه تلقائياً على Windows عبر GitHub Actions.

1. افتح https://github.com/new وأنشئ مستودعاً جديداً باسم WiFiSense.
2. اختر Add file ثم Upload files، وارفع كل محتويات هذا المجلد، بما فيها المجلد المخفي `.github/workflows`.
3. اضغط Commit changes.
4. افتح تبويب Actions في المستودع.
5. اختر Build WiFiSense.exe ثم Run workflow إذا لم يبدأ البناء تلقائياً.
6. بعد نجاح البناء، افتح نتيجة التشغيل، ثم قسم Artifacts وحمّل WiFiSense-Windows.zip.
7. فك ضغطه وشغّل WiFiSense.exe بالنقر المزدوج.

ملاحظة: Python وPyInstaller يُستخدمان داخل جهاز بناء GitHub فقط، وليس على حاسوبك. يتطلب ذلك حساب GitHub واتصال إنترنت. لا ترفع ملفات شخصية أو بيانات جلسات CSV إلى المستودع.
