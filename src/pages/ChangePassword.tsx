import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { changePassword, getAuthSession } from "../lib/auth";

export default function ChangePassword() {
  const navigate = useNavigate();
  const session = getAuthSession();
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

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

      await changePassword(currentSession.accessToken, { oldPassword, newPassword });
      setMessage("Password changed successfully.");
      navigate("/app", { replace: true });
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Failed to change password.");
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
        <h1 className="authTitle">تغيير كلمة المرور</h1>
        <p className="authSubtitle">قم بتعيين كلمة مرور جديدة للحساب الحالي.</p>
        {message ? <div className="authBanner info">{message}</div> : null}
        <form className="authForm" onSubmit={handleSubmit}>
          <label className="field">
            <span>كلمة المرور الحالية</span>
            <input type="password" value={oldPassword} onChange={(event) => setOldPassword(event.target.value)} required />
          </label>
          <label className="field">
            <span>كلمة المرور الجديدة</span>
            <input type="password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} required />
          </label>
          <button type="submit" className="btn authSubmit" disabled={isSubmitting}>
            {isSubmitting ? "جارٍ الحفظ..." : "تغيير كلمة المرور"}
          </button>
        </form>
      </section>
    </div>
  );
}