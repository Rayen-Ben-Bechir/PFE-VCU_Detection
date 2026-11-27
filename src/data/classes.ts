export type ClassItem = {
  id: number;
  /** Model label (keep exactly as in YOLO training names) */
  name: string;
  /** Arabic display label (UI) */
  ar: string;
};

export const roadDamageClasses: ClassItem[] = [
  { id: 0, name: "pothole", ar: "حفرة" },
  { id: 1, name: "crack", ar: "تشقّق" },
  { id: 2, name: "manhole", ar: "غطاء بالوعة" },
];

export const streetSignClasses: ClassItem[] = [
  { id: 0, name: "Att-STOP", ar: "تحذير: قف" },
  { id: 9, name: "Att-rond point", ar: "تحذير: دوّار" },
  { id: 13, name: "Att-succession de virages", ar: "تحذير: تعاقب منعطفات" },
  { id: 20, name: "Indic-passage pietons", ar: "إرشاد: ممرّ مشاة" },
  { id: 22, name: "Inter-arret et stationnement", ar: "منع: ممنوع التوقّف والوقوف" },
  { id: 27, name: "Inter-sens", ar: "منع: ممنوع الدخول / اتجاه ممنوع" },
  { id: 28, name: "Inter-stationnement", ar: "منع: ممنوع الوقوف" },
  { id: 32, name: "Inter-vitesse limitee a -30km-h-", ar: "منع: تحديد السرعة 30 كم/س" },
  { id: 40, name: "Oblig-continuez tout droit ou tournez a droite", ar: "إلزام: تابع إلى الأمام أو انعطف يميناً" },

  { id: 1, name: "Att-cedez le passage", ar: "تحذير: أفسِح الطريق / أولوية للغير" },
  { id: 2, name: "Att-danger", ar: "تحذير: خطر" },
  { id: 3, name: "Att-eboulement", ar: "تحذير: تساقط صخور / انهيار" },
  { id: 4, name: "Att-intersection ou vous etes prioritaire", ar: "تحذير: تقاطع وأنت صاحب الأولوية" },
  { id: 5, name: "Att-passage animaux sauvages", ar: "تحذير: عبور حيوانات برّية" },
  { id: 6, name: "Att-passage enfants", ar: "تحذير: عبور أطفال" },
  { id: 7, name: "Att-passage pietons", ar: "تحذير: عبور مشاة" },
  { id: 8, name: "Att-ralentisseurs", ar: "تحذير: مطبّات / مهدّئات سرعة" },
  { id: 10, name: "Att-route a double voie", ar: "تحذير: طريق باتجاهين" },
  { id: 11, name: "Att-route glissante", ar: "تحذير: طريق زلِق" },
  { id: 12, name: "Att-route prioritaire", ar: "تحذير: طريق ذو أولوية" },
  { id: 14, name: "Att-travaux", ar: "تحذير: أشغال / أعمال طريق" },
  { id: 15, name: "Att-virage a droite", ar: "تحذير: منعطف إلى اليمين" },
  { id: 16, name: "Att-virage a gauche", ar: "تحذير: منعطف إلى اليسار" },

  { id: 17, name: "Indic-autoroute", ar: "إرشاد: طريق سيّار" },
  { id: 18, name: "Indic-circulation a sens unique", ar: "إرشاد: اتجاه واحد" },
  { id: 19, name: "Indic-parking", ar: "إرشاد: موقف سيارات" },
  { id: 21, name: "Indic-station bus", ar: "إرشاد: موقف/محطّة حافلات" },

  { id: 23, name: "Inter-de depasser", ar: "منع: ممنوع التجاوز" },
  { id: 24, name: "Inter-de faire demi-tour", ar: "منع: ممنوع الاستدارة للخلف" },
  { id: 25, name: "Inter-de tourner a droite", ar: "منع: ممنوع الانعطاف يميناً" },
  { id: 26, name: "Inter-de tourner a gauche", ar: "منع: ممنوع الانعطاف يساراً" },
  
  { id: 29, name: "Inter-vitesse limitee a -100km-h-", ar: "منع: تحديد السرعة 100 كم/س" },
  { id: 30, name: "Inter-vitesse limitee a -120km-h-", ar: "منع: تحديد السرعة 120 كم/س" },
  { id: 31, name: "Inter-vitesse limitee a -20km-h-", ar: "منع: تحديد السرعة 20 كم/س" },
  { id: 33, name: "Inter-vitesse limitee a -40km-h-", ar: "منع: تحديد السرعة 40 كم/س" },
  { id: 34, name: "Inter-vitesse limitee a -50km-h-", ar: "منع: تحديد السرعة 50 كم/س" },
  { id: 35, name: "Inter-vitesse limitee a -60km-h-", ar: "منع: تحديد السرعة 60 كم/س" },
  { id: 36, name: "Inter-vitesse limitee a -80km-h-", ar: "منع: تحديد السرعة 80 كم/س" },

  { id: 37, name: "Oblig-continuez a droite", ar: "إلزام: اتّجه إلى اليمين" },
  { id: 38, name: "Oblig-continuez a gauche", ar: "إلزام: اتّجه إلى اليسار" },
  { id: 39, name: "Oblig-continuez tout droit", ar: "إلزام: تابع إلى الأمام" },
  { id: 41, name: "Oblig-continuez tout droit ou tournez a gauche", ar: "إلزام: تابع إلى الأمام أو انعطف يساراً" },
  { id: 42, name: "Oblig-tournez a droite", ar: "إلزام: انعطف يميناً" },
  { id: 43, name: "Oblig-tournez a gauche", ar: "إلزام: انعطف يساراً" },
  { id: 44, name: "Oblig-tournez le rond point", ar: "إلزام: اسلك الدوّار" },
];