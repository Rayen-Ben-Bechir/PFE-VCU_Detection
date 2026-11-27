import { useEffect, useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { getAuthSession, getUserProfile, saveAuthSession, updateUserProfile, uploadImageFile } from "../lib/auth";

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

export default function Profile() {
  const navigate = useNavigate();
  const session = getAuthSession();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [region, setRegion] = useState<string>(REGIONS[0]);
  const [imageUrl, setImageUrl] = useState("");
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [message, setMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadProfile() {
      if (!session?.accessToken || !session.userId) {
        return;
      }

      const profile = await getUserProfile(session.userId, session.accessToken);
      if (!active) {
        return;
      }

      setName(profile.name ?? session.name ?? "");
      setEmail(profile.email ?? session.email ?? "");
      setPhoneNumber(profile.phoneNumber ?? "");
      setRegion(profile.region ?? REGIONS[0]);
      setImageUrl(profile.image ?? profile.photo ?? profile.avatar ?? session.image ?? "");
    }

    loadProfile().catch(() => {
      if (!active) {
        return;
      }
      setName(session?.name ?? "");
      setEmail(session?.email ?? "");
      setImageUrl(session?.image ?? "");
    });

    return () => {
      active = false;
    };
  }, [session?.accessToken, session?.email, session?.image, session?.name, session?.userId]);

  if (!session?.accessToken) {
    return <Navigate to="/login" replace />;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsSubmitting(true);
    setMessage("");

    try {
      const currentSession = session;
      if (!currentSession) {
        throw new Error("Missing auth session.");
      }

      let nextImage = imageUrl;
      if (imageFile) {
        const uploaded = await uploadImageFile(imageFile);
        nextImage = uploaded.url ?? nextImage;
      }

      const updated = await updateUserProfile(currentSession.userId, currentSession.accessToken, {
        name,
        email,
        phoneNumber,
        region,
        image: nextImage || undefined,
      });

      saveAuthSession({
        ...currentSession,
        name: updated.name ?? name,
        email: updated.email ?? email,
        image: updated.image ?? nextImage ?? undefined,
      });

      setMessage("Profile updated successfully.");
      navigate("/app", { replace: true });
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Failed to update profile.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="authPage">
      <section className="authCard">
        <div className="authHeaderRow">
          <div className="authKicker">VCU</div>
          <button type="button" className="textLink authBackButton" onClick={() => navigate(-1)}>
            رجوع
          </button>
        </div>
        <h1 className="authTitle">تعديل الملف الشخصي</h1>
        <p className="authSubtitle">قم بتعديل بيانات الحساب والصورة الشخصية.</p>
        {message ? <div className="authBanner info">{message}</div> : null}
        <form className="authForm authFormGrid" onSubmit={handleSubmit}>
          <label className="field">
            <span>الاسم</span>
            <input value={name} onChange={(event) => setName(event.target.value)} required />
          </label>
          <label className="field">
            <span>البريد الإلكتروني</span>
            <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
          </label>
          <label className="field">
            <span>رقم الهاتف</span>
            <input value={phoneNumber} onChange={(event) => setPhoneNumber(event.target.value)} required />
          </label>
          <label className="field">
            <span>المنطقة</span>
            <select value={region} onChange={(event) => setRegion(event.target.value)}>
              {REGIONS.map((item) => (
                <option key={item} value={item}>{item}</option>
              ))}
            </select>
          </label>
          <label className="field authSubmitFull">
            <span>صورة الحساب من الجهاز</span>
            <input type="file" accept="image/*" onChange={(event) => setImageFile(event.target.files?.[0] ?? null)} />
            {imageFile ? <div className="itemMeta">{imageFile.name}</div> : null}
          </label>
          <button type="submit" className="btn authSubmit authSubmitFull" disabled={isSubmitting}>
            {isSubmitting ? "جارٍ الحفظ..." : "حفظ التغييرات"}
          </button>
        </form>
      </section>
    </div>
  );
}