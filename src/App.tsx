import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Link, Navigate, Route, Routes, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import {
  forgotPassword,
  getAuthSession,
  login,
  isAdminSession,
  refreshSession,
  resetPassword,
  saveAuthSession,
  signup,
  uploadImageFile,
} from "./lib/auth";
import Home from "./pages/Home";
import UnifiedDetection from "./pages/UnifiedDetection";
import Classes from "./pages/Classes";
import Detections from "./pages/Detections";
import Profile from "./pages/Profile";
import ChangePassword from "./pages/ChangePassword";
import RoadDamageDashboard from "./pages/RoadDamageDashboard";
import RoadDamageUpload from "./pages/RoadDamageUpload";
import RoadDamageCamera from "./pages/RoadDamageCamera";
import RoadDamageCameraSessions from "./pages/RoadDamageCameraSessions";
import RoadDamageVideoDetail from "./pages/RoadDamageVideoDetail";
import RoadDamageFrames from "./pages/RoadDamageFrames";
import RoadDamageFrameDetail from "./pages/RoadDamageFrameDetail";
import RoadDamageAdminUsers from "./pages/RoadDamageAdminUsers";
import { StreetSignsAdmin, StreetSignsCamera, StreetSignsDashboard, StreetSignsFrameDetail, StreetSignsFrames, StreetSignsSessions, StreetSignsVideoDetail, StreetSignsVideos } from "./pages/StreetSigns";
import { StreetSignClassDetections, StreetSignClasses } from "./pages/StreetSignClasses";
import AppShell from "./ui/AppShell";

type BannerState = {
  kind: "success" | "error" | "info";
  message: string;
};

type LoginLocationState = {
  email?: string;
  message?: string;
  from?: string;
};

type SignupFormState = {
  name: string;
  email: string;
  password: string;
  confirmPassword: string;
  phoneNumber: string;
  region: string;
};

function validateSignupForm(form: SignupFormState): string[] {
  const errors: string[] = [];
  const trimmedName = form.name.trim();
  const trimmedEmail = form.email.trim();
  const trimmedPassword = form.password;
  const trimmedPhone = form.phoneNumber.trim();

  if (!trimmedName) {
    errors.push("name should not be empty");
  }
  if (typeof form.name !== "string") {
    errors.push("name must be a string");
  }

  if (!trimmedEmail) {
    errors.push("email should not be empty");
  }
  if (trimmedEmail && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
    errors.push("Invalid email format");
  }

  if (!trimmedPassword) {
    errors.push("password should not be empty");
  }
  if (typeof form.password !== "string") {
    errors.push("password must be a string");
  }
  if (trimmedPassword.length > 0 && trimmedPassword.length < 6) {
    errors.push("password must be longer than or equal to 6 characters");
  }
  if (trimmedPassword && !/\d/.test(trimmedPassword)) {
    errors.push("Password must contain at least one number");
  }

  if (!trimmedPhone) {
    errors.push("phoneNumber should not be empty");
  }
  if (typeof form.phoneNumber !== "string") {
    errors.push("phoneNumber must be a string");
  }
  if (trimmedPhone && !/^\d{8,15}$/.test(trimmedPhone)) {
    errors.push("Phone number must be valid and contain 8-15 digits");
  }

  return errors;
}

const REGIONS = [
  "Tunis",
  "Ariana",
  "Ben Arous",
  "Manouba",
  "Nabeul",
  "Zaghouan",
  "Bizerte",
  "Beja",
  "Jendouba",
  "Kef",
  "Siliana",
  "Sousse",
  "Monastir",
  "Mahdia",
  "Sfax",
  "Kairouan",
  "Kasserine",
  "Sidi Bouzid",
  "Gabes",
  "Mednine",
  "Tataouine",
  "Gafsa",
  "Tozeur",
  "Kebili",
] as const;

const defaultSignupForm: SignupFormState = {
  name: "",
  email: "",
  password: "",
  confirmPassword: "",
  phoneNumber: "",
  region: "Tunis",
};

function getSession() {
  return getAuthSession();
}

function AuthNotice({ banner }: { banner: BannerState | null }) {
  if (!banner) {
    return null;
  }

  return <div className={`authBanner ${banner.kind}`}>{banner.message}</div>;
}

function AuthCard({
  title,
  subtitle,
  backTo,
  children,
}: {
  title: string;
  subtitle: string;
  backTo?: string;
  children: ReactNode;
}) {
  return (
    <section className="authCard">
      <div className="authHeaderRow">
        <div className="authKicker">VCU</div>
        {backTo ? (
          <Link className="textLink authBackButton" to={backTo}>
            رجوع
          </Link>
        ) : null}
      </div>
      <h1 className="authTitle">{title}</h1>
      <p className="authSubtitle">{subtitle}</p>
      {children}
    </section>
  );
}

function WelcomeScreen() {
  if (getSession()?.accessToken) {
    return <Navigate to="/app" replace />;
  }

  return (
    <div className="authPage">
      <AuthCard title="مرحبا بك في VCU" subtitle="ابدأ من هنا للوصول إلى لوحة المشروع وإدارة حسابك.">
        <div className="authActions">
          <Link className="btn authPrimary" to="/login">
            تسجيل الدخول
          </Link>
          <Link className="btn secondary authSecondary" to="/signup">
            إنشاء حساب
          </Link>
        </div>
      </AuthCard>
    </div>
  );
}

function LoginScreen() {
  const navigate = useNavigate();
  const location = useLocation();
  const session = getSession();
  const state = (location.state as LoginLocationState | null) ?? null;
  const [email, setEmail] = useState(state?.email ?? "");
  const [password, setPassword] = useState("");
  const [banner, setBanner] = useState<BannerState | null>(state?.message ? { kind: "info", message: state.message } : null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (state?.email) {
      setEmail(state.email);
    }
    if (state?.message) {
      setBanner({ kind: "info", message: state.message });
    }
  }, [state?.email, state?.message]);

  if (session?.accessToken) {
    return <Navigate to="/app" replace />;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setBanner(null);

    try {
      const response = await login({ email, password });
      saveAuthSession(response);
      navigate(state?.from ?? "/app", { replace: true });
    } catch (error) {
      setBanner({
        kind: "error",
        message: error instanceof Error ? error.message : "تعذّر تسجيل الدخول، حاول مرة أخرى.",
      });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="authPage">
      <AuthCard title="تسجيل الدخول" subtitle="استخدم بياناتك للدخول إلى الشاشة الرئيسية للمشروع." backTo="/">
        <AuthNotice banner={banner} />
        <form className="authForm" onSubmit={handleSubmit}>
          <label className="field">
            <span>البريد الإلكتروني</span>
            <input
              type="email"
              name="email"
              placeholder="name@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="email"
              required
            />
          </label>

          <label className="field">
            <span>كلمة المرور</span>
            <input
              type="password"
              name="password"
              placeholder="أدخل كلمة المرور"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
              required
            />
          </label>

          <div className="authLinksRow">
            <Link className="textLink" to="/forgot-password">
              نسيت كلمة المرور؟
            </Link>
            <Link className="textLink" to="/signup">
              الانتقال إلى إنشاء حساب
            </Link>
          </div>

          <button type="submit" className="btn authSubmit" disabled={isSubmitting}>
            {isSubmitting ? "جارٍ الدخول..." : "دخول"}
          </button>
        </form>
      </AuthCard>
    </div>
  );
}

function SignupScreen() {
  const navigate = useNavigate();
  const session = getSession();
  const [form, setForm] = useState<SignupFormState>(defaultSignupForm);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [banner, setBanner] = useState<BannerState | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (session?.accessToken) {
    return <Navigate to="/app" replace />;
  }

  function updateField<K extends keyof SignupFormState>(key: K, value: SignupFormState[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const validationErrors = validateSignupForm(form);
    if (validationErrors.length > 0) {
      setBanner({
        kind: "error",
        message: validationErrors.join("\n"),
      });
      return;
    }

    if (form.password !== form.confirmPassword) {
      setBanner({ kind: "error", message: "كلمتا المرور غير متطابقتين." });
      return;
    }

    if (!imageFile) {
      setBanner({ kind: "error", message: "اختر صورة من جهازك قبل إنشاء الحساب." });
      return;
    }

    setIsSubmitting(true);
    setBanner(null);

    try {
      const uploadedImage = await uploadImageFile(imageFile);
      const imageUrl = uploadedImage.url;

      if (!imageUrl) {
        throw new Error("تم رفع الصورة لكن لم يُرجع الخادم رابطًا صالحًا.");
      }

      await signup({
        name: form.name,
        email: form.email,
        password: form.password,
        phoneNumber: form.phoneNumber,
        region: form.region,
        role: "Controleur",
        image: imageUrl,
      });

      const response = await login({ email: form.email, password: form.password });
      saveAuthSession(response);

      navigate("/app", {
        replace: true,
        state: {
          message: "تم إنشاء الحساب وتسجيل الدخول بنجاح.",
        },
      });
    } catch (error) {
      setBanner({
        kind: "error",
        message: error instanceof Error ? error.message : "تعذّر إنشاء الحساب، حاول مرة أخرى.",
      });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="authPage">
      <AuthCard title="إنشاء حساب" subtitle="أنشئ حسابًا جديدًا للوصول إلى لوحة المشروع." backTo="/login">
        <AuthNotice banner={banner} />
        <form className="authForm authFormGrid" onSubmit={handleSubmit}>
          <label className="field">
            <span>الاسم</span>
            <input
              type="text"
              name="name"
              placeholder="الاسم الكامل"
              value={form.name}
              onChange={(event) => updateField("name", event.target.value)}
              autoComplete="name"
              required
            />
          </label>

          <label className="field">
            <span>البريد الإلكتروني</span>
            <input
              type="email"
              name="email"
              placeholder="name@example.com"
              value={form.email}
              onChange={(event) => updateField("email", event.target.value)}
              autoComplete="email"
              required
            />
          </label>

          <label className="field">
            <span>كلمة المرور</span>
            <input
              type="password"
              name="password"
              placeholder="أنشئ كلمة مرور"
              value={form.password}
              onChange={(event) => updateField("password", event.target.value)}
              autoComplete="new-password"
              required
            />
          </label>

          <label className="field">
            <span>تأكيد كلمة المرور</span>
            <input
              type="password"
              name="confirmPassword"
              placeholder="أعد إدخال كلمة المرور"
              value={form.confirmPassword}
              onChange={(event) => updateField("confirmPassword", event.target.value)}
              autoComplete="new-password"
              required
            />
          </label>

          <label className="field">
            <span>رقم الهاتف</span>
            <input
              type="tel"
              name="phoneNumber"
              placeholder="رقم الهاتف"
              value={form.phoneNumber}
              onChange={(event) => updateField("phoneNumber", event.target.value)}
              autoComplete="tel"
              required
            />
          </label>

          <label className="field">
            <span>المنطقة</span>
            <select
              name="region"
              value={form.region}
              onChange={(event) => updateField("region", event.target.value)}
              required
            >
              {REGIONS.map((region) => (
                <option key={region} value={region}>
                  {region}
                </option>
              ))}
            </select>
          </label>

          <label className="field authSubmitFull">
            <span>صورة الحساب من الجهاز</span>
            <input
              type="file"
              name="image"
              accept="image/*"
              onChange={(event) => setImageFile(event.target.files?.[0] ?? null)}
              required
            />
            {imageFile ? <div className="itemMeta">{imageFile.name}</div> : <div className="itemMeta">اختر صورة من جهازك وسيتم رفعها تلقائيًا.</div>}
          </label>

          <button type="submit" className="btn authSubmit authSubmitFull" disabled={isSubmitting}>
            {isSubmitting ? "جارٍ إنشاء الحساب..." : "إنشاء حساب"}
          </button>
        </form>
      </AuthCard>
    </div>
  );
}

function ForgotPasswordScreen() {
  const session = getSession();
  const [email, setEmail] = useState("");
  const [banner, setBanner] = useState<BannerState | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (session?.accessToken) {
    return <Navigate to="/app" replace />;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setBanner(null);

    try {
      const response = await forgotPassword({ email });
      setBanner({
        kind: "success",
        message: response.message ?? "إذا كان هذا البريد موجودًا فسيصل رابط إعادة التعيين خلال دقائق.",
      });
    } catch (error) {
      setBanner({
        kind: "error",
        message: error instanceof Error ? error.message : "تعذّر إرسال طلب إعادة التعيين.",
      });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="authPage">
      <AuthCard title="استعادة كلمة المرور" subtitle="أدخل البريد الإلكتروني المرتبط بالحساب وسنرسل لك رابط إعادة التعيين إذا كان موجودًا." backTo="/login">
        <AuthNotice banner={banner} />
        <form className="authForm" onSubmit={handleSubmit}>
          <label className="field">
            <span>البريد الإلكتروني</span>
            <input
              type="email"
              name="email"
              placeholder="name@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="email"
              required
            />
          </label>

          <button type="submit" className="btn authSubmit" disabled={isSubmitting}>
            {isSubmitting ? "جارٍ الإرسال..." : "إرسال رابط الاستعادة"}
          </button>

          <div className="itemMeta">بعد استلام الرسالة افتح الرابط ثم انتقل إلى صفحة إعادة التعيين.</div>
        </form>
      </AuthCard>
    </div>
  );
}

function ResetPasswordScreen() {
  const navigate = useNavigate();
  const session = getSession();
  const [searchParams] = useSearchParams();
  const resetToken = searchParams.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [banner, setBanner] = useState<BannerState | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (session?.accessToken) {
    return <Navigate to="/app" replace />;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!resetToken) {
      setBanner({ kind: "error", message: "رابط إعادة التعيين لا يحتوي على رمز صالح." });
      return;
    }

    if (password !== confirmPassword) {
      setBanner({ kind: "error", message: "كلمتا المرور غير متطابقتين." });
      return;
    }

    setIsSubmitting(true);
    setBanner(null);

    try {
      await resetPassword({ resetToken, newPassword: password });
      navigate("/login", {
        replace: true,
        state: {
          message: "تم تحديث كلمة المرور بنجاح. يمكنك تسجيل الدخول الآن.",
        },
      });
    } catch (error) {
      setBanner({
        kind: "error",
        message: error instanceof Error ? error.message : "تعذّر تحديث كلمة المرور.",
      });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="authPage">
      <AuthCard
        title="إعادة تعيين كلمة المرور"
        subtitle="هذه الصفحة هي الوجهة التي يفتحها رابط البريد الإلكتروني بعد طلب استعادة كلمة المرور."
        backTo="/login"
      >
        <AuthNotice banner={banner} />
        <div className="resetFlowNote">
          <div className="resetFlowTitle">كيف يعمل الرابط؟</div>
          <div className="resetFlowText">
            1. تطلب استعادة كلمة المرور من صفحة نسيت كلمة المرور.
            <br />
            2. يصلك بريد يحتوي على رابط مثل /reset-password?token=....
            <br />
            3. يملأ هذا الرابط رمز التعيين تلقائيًا ثم يمكنك إدخال كلمة المرور الجديدة.
          </div>
        </div>
        <form className="authForm" onSubmit={handleSubmit}>
          <label className="field">
            <span>رمز التعيين من البريد</span>
            <input
              type="text"
              value={resetToken}
              readOnly
              placeholder="سيظهر الرمز هنا من رابط البريد"
            />
          </label>

          <label className="field">
            <span>كلمة المرور الجديدة</span>
            <input
              type="password"
              name="password"
              placeholder="أدخل كلمة مرور جديدة"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="new-password"
              required
            />
          </label>

          <label className="field">
            <span>تأكيد كلمة المرور</span>
            <input
              type="password"
              name="confirmPassword"
              placeholder="أعد إدخال كلمة المرور"
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              autoComplete="new-password"
              required
            />
          </label>

          <button type="submit" className="btn authSubmit" disabled={isSubmitting}>
            {isSubmitting ? "جارٍ الحفظ..." : "حفظ كلمة المرور الجديدة"}
          </button>
        </form>
      </AuthCard>
    </div>
  );
}

function ProtectedApp({ children }: { children: ReactNode }) {
  const location = useLocation();
  const [isBootstrapping, setIsBootstrapping] = useState(true);
  const [isAuthorized, setIsAuthorized] = useState(Boolean(getSession()?.accessToken));

  useEffect(() => {
    const session = getSession();

    if (session?.accessToken) {
      setIsAuthorized(true);
      setIsBootstrapping(false);
      return;
    }

    if (!session?.refreshToken) {
      setIsAuthorized(false);
      setIsBootstrapping(false);
      return;
    }

    let isActive = true;

    refreshSession(session.refreshToken)
      .then((nextSession) => {
        saveAuthSession(nextSession);
        if (isActive) {
          setIsAuthorized(true);
        }
      })
      .catch(() => {
        if (isActive) {
          setIsAuthorized(false);
        }
      })
      .finally(() => {
        if (isActive) {
          setIsBootstrapping(false);
        }
      });

    return () => {
      isActive = false;
    };
  }, []);

  if (isBootstrapping) {
    return (
      <div className="authPage">
        <AuthCard title="جاري التحقق من الجلسة" subtitle="نستعيد حالة تسجيل الدخول من الخادم.">
          <AuthNotice banner={{ kind: "info", message: "لحظات قليلة..." }} />
        </AuthCard>
      </div>
    );
  }

  if (!isAuthorized) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  return <AppShell>{children}</AppShell>;
}

function AdminProtectedApp({ children }: { children: ReactNode }) {
  const session = getSession();

  if (!isAdminSession(session)) {
    return <Navigate to="/road-damage/dashboard" replace />;
  }

  return <ProtectedApp>{children}</ProtectedApp>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<WelcomeScreen />} />
      <Route path="/login" element={<LoginScreen />} />
      <Route path="/signup" element={<SignupScreen />} />
      <Route path="/forgot-password" element={<ForgotPasswordScreen />} />
      <Route path="/reset-password" element={<ResetPasswordScreen />} />
      <Route
        path="/profile"
        element={
          <ProtectedApp>
            <Profile />
          </ProtectedApp>
        }
      />
      <Route
        path="/change-password"
        element={
          <ProtectedApp>
            <ChangePassword />
          </ProtectedApp>
        }
      />
      <Route
        path="/app"
        element={
          <ProtectedApp>
            <Home />
          </ProtectedApp>
        }
      />
      <Route path="/detect" element={<ProtectedApp><UnifiedDetection /></ProtectedApp>} />

      <Route
        path="/street-signs/classes"
        element={
          <ProtectedApp>
            <StreetSignClasses />
          </ProtectedApp>
        }
      />
      <Route
        path="/road-damage/classes"
        element={
          <ProtectedApp>
            <Classes domain="road-damage" />
          </ProtectedApp>
        }
      />

      <Route
        path="/street-signs/classes/:classId"
        element={
          <ProtectedApp>
            <StreetSignClassDetections />
          </ProtectedApp>
        }
      />
      <Route path="/street-signs/dashboard" element={<ProtectedApp><StreetSignsDashboard /></ProtectedApp>} />
      <Route path="/street-signs/videos" element={<ProtectedApp><StreetSignsVideos /></ProtectedApp>} />
      <Route path="/street-signs/upload" element={<ProtectedApp><StreetSignsVideos /></ProtectedApp>} />
      <Route path="/street-signs/videos/:videoId" element={<ProtectedApp><StreetSignsVideoDetail /></ProtectedApp>} />
      <Route path="/street-signs/frames" element={<ProtectedApp><StreetSignsFrames /></ProtectedApp>} />
      <Route path="/street-signs/frames/:frameId" element={<ProtectedApp><StreetSignsFrameDetail /></ProtectedApp>} />
      <Route path="/street-signs/camera" element={<ProtectedApp><StreetSignsCamera /></ProtectedApp>} />
      <Route path="/street-signs/camera/sessions" element={<ProtectedApp><StreetSignsSessions /></ProtectedApp>} />
      <Route path="/street-signs/admin/users" element={<AdminProtectedApp><StreetSignsAdmin /></AdminProtectedApp>} />
      <Route
        path="/road-damage/classes/:classId"
        element={
          <ProtectedApp>
            <Detections domain="road-damage" />
          </ProtectedApp>
        }
      />

      <Route
        path="/road-damage/dashboard"
        element={
          <ProtectedApp>
            <RoadDamageDashboard />
          </ProtectedApp>
        }
      />
      <Route
        path="/road-damage/videos"
        element={
          <ProtectedApp>
            <RoadDamageUpload />
          </ProtectedApp>
        }
      />
      <Route
        path="/road-damage/upload"
        element={
          <ProtectedApp>
            <RoadDamageUpload />
          </ProtectedApp>
        }
      />
      <Route
        path="/road-damage/videos/:videoId"
        element={
          <ProtectedApp>
            <RoadDamageVideoDetail />
          </ProtectedApp>
        }
      />
      <Route
        path="/road-damage/frames"
        element={
          <ProtectedApp>
            <RoadDamageFrames />
          </ProtectedApp>
        }
      />
      <Route
        path="/road-damage/frames/:frameId"
        element={
          <ProtectedApp>
            <RoadDamageFrameDetail />
          </ProtectedApp>
        }
      />
      <Route
        path="/road-damage/camera"
        element={
          <ProtectedApp>
            <RoadDamageCamera />
          </ProtectedApp>
        }
      />
      <Route
        path="/road-damage/camera/sessions"
        element={
          <ProtectedApp>
            <RoadDamageCameraSessions />
          </ProtectedApp>
        }
      />
      <Route
        path="/road-damage/admin/users"
        element={
          <AdminProtectedApp>
            <RoadDamageAdminUsers />
          </AdminProtectedApp>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
