import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { forgotPassword, getAuthSession, login, resetPassword, saveAuthSession, signup, uploadImageFile } from "../../../lib/auth";
import { AuthCard, AuthNotice, type AuthBanner } from "./AuthCard";

type LoginLocationState = { email?: string; message?: string; from?: string };
type SignupForm = { name: string; email: string; password: string; confirmPassword: string; phoneNumber: string; region: string };

const regions = ["تونس", "أريانة", "بن عروس", "منوبة", "نابل", "زغوان", "بنزرت", "باجة", "جندوبة", "الكاف", "سليانة", "سوسة", "المنستير", "المهدية", "صفاقس", "القيروان", "القصرين", "سيدي بوزيد", "قابس", "مدنين", "تطاوين", "قفصة", "توزر", "قبلي"] as const;
const initialSignupForm: SignupForm = { name: "", email: "", password: "", confirmPassword: "", phoneNumber: "", region: "تونس" };

function isAuthenticated() { return Boolean(getAuthSession()?.accessToken); }
function validateSignup(form: SignupForm): string | null {
  if (!form.name.trim()) return "الاسم مطلوب.";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) return "صيغة البريد الإلكتروني غير صحيحة.";
  if (form.password.length < 6 || !/\d/.test(form.password)) return "كلمة المرور يجب أن تحتوي على 6 أحرف ورقم واحد على الأقل.";
  if (!/^\d{8,15}$/.test(form.phoneNumber.trim())) return "رقم الهاتف يجب أن يحتوي على 8 إلى 15 رقمًا.";
  if (form.password !== form.confirmPassword) return "كلمتا المرور غير متطابقتين.";
  return null;
}

export function WelcomeScreen() {
  if (isAuthenticated()) return <Navigate to="/app" replace />;
  return <div className="authPage"><AuthCard title="مرحبا بك في VCU" subtitle="ابدأ من هنا للوصول إلى لوحة المشروع وإدارة حسابك."><div className="authActions"><Link className="btn authPrimary" to="/login">تسجيل الدخول</Link><Link className="btn secondary authSecondary" to="/signup">إنشاء حساب</Link></div></AuthCard></div>;
}

export function LoginScreen() {
  const navigate = useNavigate(); const location = useLocation(); const state = (location.state as LoginLocationState | null) ?? null;
  const [email, setEmail] = useState(state?.email ?? ""); const [password, setPassword] = useState(""); const [banner, setBanner] = useState<AuthBanner | null>(state?.message ? { kind: "info", message: state.message } : null); const [busy, setBusy] = useState(false);
  if (isAuthenticated()) return <Navigate to="/app" replace />;
  async function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); setBusy(true); setBanner(null); try { saveAuthSession(await login({ email, password })); navigate(state?.from ?? "/app", { replace: true }); } catch (error) { setBanner({ kind: "error", message: error instanceof Error ? error.message : "تعذّر تسجيل الدخول، حاول مرة أخرى." }); } finally { setBusy(false); } }
  return <div className="authPage"><AuthCard title="تسجيل الدخول" subtitle="استخدم بياناتك للدخول إلى الشاشة الرئيسية للمشروع." backTo="/"><AuthNotice banner={banner} /><form className="authForm" onSubmit={submit}><label className="field"><span>البريد الإلكتروني</span><input type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" required /></label><label className="field"><span>كلمة المرور</span><input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" required /></label><div className="authLinksRow"><Link className="textLink" to="/forgot-password">نسيت كلمة المرور؟</Link><Link className="textLink" to="/signup">إنشاء حساب</Link></div><button type="submit" className="btn authSubmit" disabled={busy}>{busy ? "جارٍ الدخول..." : "دخول"}</button></form></AuthCard></div>;
}

export function SignupScreen() {
  const navigate = useNavigate(); const [form, setForm] = useState(initialSignupForm); const [imageFile, setImageFile] = useState<File | null>(null); const [banner, setBanner] = useState<AuthBanner | null>(null); const [busy, setBusy] = useState(false);
  if (isAuthenticated()) return <Navigate to="/app" replace />;
  const update = <K extends keyof SignupForm>(key: K, value: SignupForm[K]) => setForm((current) => ({ ...current, [key]: value }));
  async function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); const error = validateSignup(form); if (error) return setBanner({ kind: "error", message: error }); if (!imageFile) return setBanner({ kind: "error", message: "اختر صورة من جهازك قبل إنشاء الحساب." }); setBusy(true); setBanner(null); try { const uploaded = await uploadImageFile(imageFile); if (!uploaded.url) throw new Error("تم رفع الصورة لكن لم يُرجع الخادم رابطًا صالحًا."); await signup({ name: form.name, email: form.email, password: form.password, phoneNumber: form.phoneNumber, region: form.region, role: "Controleur", image: uploaded.url }); saveAuthSession(await login({ email: form.email, password: form.password })); navigate("/app", { replace: true }); } catch (reason) { setBanner({ kind: "error", message: reason instanceof Error ? reason.message : "تعذّر إنشاء الحساب، حاول مرة أخرى." }); } finally { setBusy(false); } }
  return <div className="authPage"><AuthCard title="إنشاء حساب" subtitle="أنشئ حسابًا جديدًا للوصول إلى لوحة المشروع." backTo="/login"><AuthNotice banner={banner} /><form className="authForm authFormGrid" onSubmit={submit}><label className="field"><span>الاسم</span><input value={form.name} onChange={(e) => update("name", e.target.value)} autoComplete="name" required /></label><label className="field"><span>البريد الإلكتروني</span><input type="email" value={form.email} onChange={(e) => update("email", e.target.value)} autoComplete="email" required /></label><label className="field"><span>كلمة المرور</span><input type="password" value={form.password} onChange={(e) => update("password", e.target.value)} autoComplete="new-password" required /></label><label className="field"><span>تأكيد كلمة المرور</span><input type="password" value={form.confirmPassword} onChange={(e) => update("confirmPassword", e.target.value)} autoComplete="new-password" required /></label><label className="field"><span>رقم الهاتف</span><input type="tel" value={form.phoneNumber} onChange={(e) => update("phoneNumber", e.target.value)} autoComplete="tel" required /></label><label className="field"><span>المنطقة</span><select value={form.region} onChange={(e) => update("region", e.target.value)}>{regions.map((region) => <option key={region}>{region}</option>)}</select></label><label className="field authSubmitFull"><span>صورة الحساب من الجهاز</span><input type="file" accept="image/*" onChange={(e) => setImageFile(e.target.files?.[0] ?? null)} required />{imageFile ? <div className="itemMeta">{imageFile.name}</div> : null}</label><button type="submit" className="btn authSubmit authSubmitFull" disabled={busy}>{busy ? "جارٍ إنشاء الحساب..." : "إنشاء حساب"}</button></form></AuthCard></div>;
}

export function ForgotPasswordScreen() {
  const [email, setEmail] = useState(""); const [banner, setBanner] = useState<AuthBanner | null>(null); const [busy, setBusy] = useState(false);
  if (isAuthenticated()) return <Navigate to="/app" replace />;
  async function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); setBusy(true); setBanner(null); try { const response = await forgotPassword({ email }); setBanner({ kind: "success", message: response.message ?? "إذا كان هذا البريد موجودًا فسيصل رابط إعادة التعيين خلال دقائق." }); } catch (error) { setBanner({ kind: "error", message: error instanceof Error ? error.message : "تعذّر إرسال طلب إعادة التعيين." }); } finally { setBusy(false); } }
  return <div className="authPage"><AuthCard title="استعادة كلمة المرور" subtitle="أدخل البريد الإلكتروني المرتبط بالحساب وسنرسل لك رابط إعادة التعيين إذا كان موجودًا." backTo="/login"><AuthNotice banner={banner} /><form className="authForm" onSubmit={submit}><label className="field"><span>البريد الإلكتروني</span><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required /></label><button type="submit" className="btn authSubmit" disabled={busy}>{busy ? "جارٍ الإرسال..." : "إرسال رابط الاستعادة"}</button></form></AuthCard></div>;
}

export function ResetPasswordScreen() {
  const navigate = useNavigate(); const [searchParams] = useSearchParams(); const resetToken = searchParams.get("token") ?? ""; const [password, setPassword] = useState(""); const [confirmPassword, setConfirmPassword] = useState(""); const [banner, setBanner] = useState<AuthBanner | null>(null); const [busy, setBusy] = useState(false);
  if (isAuthenticated()) return <Navigate to="/app" replace />;
  async function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); if (!resetToken) return setBanner({ kind: "error", message: "رابط إعادة التعيين لا يحتوي على رمز صالح." }); if (password !== confirmPassword) return setBanner({ kind: "error", message: "كلمتا المرور غير متطابقتين." }); setBusy(true); setBanner(null); try { await resetPassword({ resetToken, newPassword: password }); navigate("/login", { replace: true, state: { message: "تم تحديث كلمة المرور بنجاح. يمكنك تسجيل الدخول الآن." } }); } catch (error) { setBanner({ kind: "error", message: error instanceof Error ? error.message : "تعذّر تحديث كلمة المرور." }); } finally { setBusy(false); } }
  return <div className="authPage"><AuthCard title="إعادة تعيين كلمة المرور" subtitle="هذه الصفحة هي الوجهة التي يفتحها رابط البريد الإلكتروني بعد طلب استعادة كلمة المرور." backTo="/login"><AuthNotice banner={banner} /><form className="authForm" onSubmit={submit}><label className="field"><span>رمز التعيين من البريد</span><input value={resetToken} readOnly /></label><label className="field"><span>كلمة المرور الجديدة</span><input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required /></label><label className="field"><span>تأكيد كلمة المرور</span><input type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} autoComplete="new-password" required /></label><button type="submit" className="btn authSubmit" disabled={busy}>{busy ? "جارٍ الحفظ..." : "حفظ كلمة المرور الجديدة"}</button></form></AuthCard></div>;
}
