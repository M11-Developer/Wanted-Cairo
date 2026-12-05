# WANTED: CAIRO — رخص الطرف الثالث

| المكوّن | الاستخدام | الرخصة |
|---|---|---|
| **Unity Editor 6 + URP + Input System** | محرك اللعبة والحزم (`Packages/manifest.json`) | Unity Companion License (See `Packages` / unity.com/legal) |
| **espeak-ng (npm `espeak-ng@1.0.2`)** | توليد نطق الأصوات العربية (`tools/tts/` — أداة تطوير) | **GPL-3.0** — أداة فقط، لا يُرتبط بثنائي اللعبة؛ مخرجات WAV قابلة للاستبدال (يوصى باستبدالها نصاً/صوتياً لخطوة تجارية) |
| **خطوط Google: Cairo / Tajawal / Almarai** (`@expo-google-fonts/*`) | خطوط الواجهة داخل `Resources/Fonts/` | **SIL Open Font License 1.1** |
| **Blender 5** | توليد النماذج والمعاينات (أداة تطوير فقط) | GPL-3.0 (أداة — النماذج المُصدَّرة ملك للمشروع) |
| **Python: numpy, Pillow, arabic-reshaper, python-bidi, uharfbuzz, freetype-py, tree-sitter** | سكربتات الأصول والتحقق (`tools/`) | BSD / MIT / HPND (كل حسب PyPI) — أدوات تطوير فقط |
| **epub/web fonts التوافق** | لا يُستخدم | — |

## ملاحظات
- **لا توجد أصول GTA** أو مشتقاتها إطلاقاً — كل النماذج والنصوص والأصوات والصور أصلية إجرائية في هذا المشروع.
- أصوات الشخصيات مُولّدة عبر eSpeak-NG (GPL) ثم عُولَجت إجرائياً؛ **يمكنك استبدال أي ملف** في `Assets/Game/Resources/Audio/Voices/` بنفس الاسم بمخرجات ElevenLabs أو تسجيل بشري (خطوة موصى بها للإصدار النهائي).
- المشروع نفسه مرخّص بـ **Apache License 2.0** (ملف `LICENSE`).
- عرض المعاينات: `Docs/previews/*.png` مولّدة داخل المشروع (Cycles CPU) — ملك المشروع.
