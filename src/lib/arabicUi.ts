/** Keeps legacy screen labels Arabic until their feature modules are fully migrated. */
const labels: Record<string, string> = {
  "Loading dashboard…": "جارٍ تحميل لوحة البيانات…", "Dashboard unavailable": "لوحة البيانات غير متاحة", Retry: "إعادة المحاولة",
  "Live analytics": "تحليلات مباشرة", "Street Signs dashboard": "لوحة بيانات إشارات المرور", "Refresh": "تحديث", "Upload video": "رفع فيديو",
  "Videos analyzed": "الفيديوهات المحللة", "Complete history": "السجل الكامل", "Frames inspected": "الإطارات المفحوصة", "Saved detections and live frames": "الكشوفات المحفوظة وإطارات البث", "Signs detected": "الإشارات المكتشفة", "Live sessions": "الجلسات المباشرة", "active now": "نشطة الآن",
  Trend: "الاتجاه", "Detections — last 7 days": "الكشوفات خلال الأيام السبعة الأخيرة", Detections: "الكشوفات", "No daily data available.": "لا تتوفر بيانات يومية.",
  Distribution: "التوزيع", "Detected sign classes": "أصناف الإشارات المكتشفة", detections: "كشفًا", "No classified detections.": "لا توجد كشوفات مصنفة.",
  "Detailed analysis": "تحليل مفصل", "Detection volume by class": "عدد الكشوفات حسب الصنف", "View classes": "عرض الأصناف", "Street-sign model class": "صنف نموذج الإشارات", "Quick access": "وصول سريع", "Continue your inspection": "واصل الفحص", "Saved frames": "الإطارات المحفوظة", "Browse every detected street sign": "استعرض جميع إشارات المرور المكتشفة", "Uploaded videos": "الفيديوهات المرفوعة", "View processed video detections": "عرض كشوفات الفيديو المعالج", Open: "فتح", Camera: "الكاميرا", "Live inspection": "فحص مباشر", "active session": "جلسة نشطة", "active sessions": "جلسات نشطة", "Open camera": "فتح الكاميرا",
  "Street-sign videos": "فيديوهات إشارات المرور", "Select a video file first.": "اختر ملف فيديو أولًا.", "Upload failed.": "تعذر رفع الفيديو.", "Processing failed.": "تعذرت المعالجة.", "Delete this video and its processed data?": "هل تريد حذف هذا الفيديو وبياناته المعالجة؟", "Delete failed.": "تعذر الحذف.", "Video file (required)": "ملف الفيديو (مطلوب)", "GPX track file (optional)": "ملف مسار GPX (اختياري)", Uploading: "جارٍ الرفع…", "Process detection": "بدء الكشف", Starting: "جارٍ البدء…", "View detections": "عرض الكشوفات", Delete: "حذف", "Loading image…": "جارٍ تحميل الصورة…", "Saved street-sign frames": "إطارات إشارات المرور المحفوظة", "No labels": "لا توجد تسميات", "Video details": "تفاصيل الفيديو", "Back to videos": "العودة إلى الفيديوهات", Status: "الحالة", "Back to frames": "العودة إلى الإطارات", Classes: "الأصناف", Condition: "الحالة", "Assess condition": "تقييم الحالة", Analyzing: "جارٍ التحليل…", "Live street-sign camera": "كاميرا إشارات المرور المباشرة", "Start camera": "بدء الكاميرا", Stop: "إيقاف", Sessions: "الجلسات", "Camera sessions": "جلسات الكاميرا", "Street-sign users": "مستخدمو إشارات المرور",
  "Saved Frames": "الإطارات المحفوظة", "Loading frames…": "جارٍ تحميل الإطارات…", "No frames yet.": "لا توجد إطارات بعد.", "No preview available.": "لا تتوفر معاينة.", GPS: "نظام تحديد المواقع",
  "Back to street-sign classes": "العودة إلى أصناف إشارات المرور", "Street-sign classes": "أصناف إشارات المرور", "Street-sign model classes only. These are separate from road-damage classes.": "أصناف نموذج إشارات المرور مستقلة عن أصناف أضرار الطرق.", "Model label:": "تسمية النموذج:", Unknown: "غير معروف", "Loading detections…": "جارٍ تحميل الكشوفات…", "No saved detections for this street-sign class.": "لا توجد كشوفات محفوظة لهذا الصنف.",
  "Analyse en direct": "تحليلات مباشرة", "Tableau de bord — dommages routiers": "لوحة بيانات أضرار الطرق", "Actualiser": "تحديث", "Ajouter une vidéo": "إضافة فيديو", "Analyse détaillée": "تحليل مفصل", "Performance par type de dommage": "الأداء حسب نوع الضرر", "Voir les classes": "عرض الأصناف", "Aucun dommage détecté pour le moment.": "لا توجد أضرار مكتشفة حتى الآن.", "Dernières analyses": "أحدث التحليلات", "Vidéos récentes": "الفيديوهات الأخيرة", "Tout voir ←": "عرض الكل ←", "Aucune vidéo récente.": "لا توجد فيديوهات حديثة.", "Inspection en direct": "فحص مباشر", "Ouvrir la caméra": "فتح الكاميرا", "Chargement des indicateurs…": "جارٍ تحميل المؤشرات…", "Chargement impossible": "تعذر التحميل", "Réessayer": "إعادة المحاولة",
  "Détection unifiée": "الكشف الموحّد", "Importer une vidéo": "استيراد فيديو", "Caméra live": "كاميرا مباشرة", "Fichier GPX (optionnel)": "ملف GPX (اختياري)", "Aucune vidéo sélectionnée": "لم يتم اختيار فيديو", "Envoyer et traiter": "إرسال ومعالجة", "Démarrer le direct": "بدء البث المباشر", "Arrêter": "إيقاف", "Suivi du traitement vidéo": "متابعة معالجة الفيديو", "Suivi du live": "متابعة البث المباشر",
  "Visualisez l’activité, les catégories détectées et l’évolution de votre inspection.": "راقب النشاط والأصناف المكتشفة وتطور عمليات الفحص.", "Actualiser les statistiques": "تحديث الإحصاءات", "Video detail": "تفاصيل الفيديو", "Metadata, prediction summary, and saved frames for this upload.": "بيانات الفيديو وملخص التنبؤ والإطارات المحفوظة لهذا الرفع.", "Metadata": "البيانات الوصفية", "Prediction summary": "ملخص التنبؤ", "Processing summary": "ملخص المعالجة", "Saved frames for this upload": "الإطارات المحفوظة لهذا الرفع", "Video frames": "إطارات الفيديو", "This is the raw frame library from uploaded videos and live sessions. It is not grouped by class.": "هذه مكتبة الإطارات الخام من الفيديوهات المرفوعة والجلسات المباشرة، وليست مجمعة حسب الصنف.", "This shows the raw saved frame, its metadata, and the diagnosis panel for that single frame.": "تعرض هذه الصفحة الإطار الخام المحفوظ وبياناته الوصفية ولوحة التشخيص الخاصة به.", Diagnosis: "التشخيص", "Live Camera": "الكاميرا المباشرة", "Capture live frames and send them to the backend over JWT-authenticated WebSocket.": "التقط إطارات مباشرة وأرسلها إلى الخادم عبر اتصال WebSocket موثّق.", Dashboard: "لوحة البيانات", "Back to classes": "العودة إلى الأصناف", "These are the saved detections for this exact damage class only.": "هذه هي الكشوفات المحفوظة لهذا الصنف المحدد من الأضرار فقط.", Map: "الخريطة",
  "Condition assessment": "تقييم الحالة", "Sign type": "نوع الإشارة", "Human repair review": "مراجعة الإصلاح البشري", REQUIRED: "مطلوب", "Not indicated": "غير مطلوب", "Classification result; human verification is recommended before repair decision": "نتيجة تصنيف؛ يوصى بالتحقق البشري قبل اتخاذ قرار الإصلاح.", "damaged (50%)": "متضرر (50٪)", "damaged: 50%": "متضرر: 50٪", "good: 50%": "سليم: 50٪",
  "Camera Sessions": "جلسات الكاميرا", "Browse historical live sessions and the saved frames for each session.": "استعرض الجلسات المباشرة السابقة والإطارات المحفوظة لكل جلسة.", "Monitor detections, sign categories and live inspection activity at a glance.": "راقب الكشوفات وأصناف الإشارات ونشاط الفحص المباشر بنظرة واحدة.", "1. Select a video. 2. Optionally select its GPX track. 3. Upload. 4. Press Process on the uploaded video.": "1. اختر فيديو. 2. أرفق مسار GPX اختياريًا. 3. ارفع الفيديو. 4. اضغط بدء المعالجة للفيديو المرفوع.", "Each second, the current camera frame and the latest GPS position are sent to the authenticated detection session.": "كل ثانية، يُرسل إطار الكاميرا الحالي وآخر موقع GPS إلى جلسة الكشف الموثّقة.",
};

function translate(value: string) {
  const clean = value.trim();
  if (labels[clean]) return value.replace(clean, labels[clean]);
  return value
    .replace(/\bInter-stationnement\b/gi, "توقف بيني")
    .replace(/\bdamaged\b/gi, "متضرر")
    .replace(/\bgood\b/gi, "سليم");
}

export function startArabicUi() {
  const apply = () => {
    document.querySelectorAll<HTMLElement>("body *").forEach((element) => {
      if (element.children.length) return;
      element.childNodes.forEach((node) => {
        if (node.nodeType !== Node.TEXT_NODE) return;
        const next = translate(node.textContent ?? "");
        if (next !== node.textContent) node.textContent = next;
      });
      ["placeholder", "title", "aria-label", "alt"].forEach((attribute) => {
        const value = element.getAttribute(attribute);
        const next = value ? translate(value) : value;
        if (next && next !== value) element.setAttribute(attribute, next);
      });
    });
  };
  new MutationObserver(apply).observe(document.body, { childList: true, subtree: true, characterData: true });
  apply();
}
