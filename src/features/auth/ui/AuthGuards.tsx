import { useEffect, useState, type ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { getAuthSession, isAdminSession, refreshSession, saveAuthSession } from "../../../lib/auth";
import { AuthCard, AuthNotice } from "./AuthCard";
import AppShell from "../../../ui/AppShell";

export function ProtectedApp({ children }: { children: ReactNode }) {
  const location = useLocation(); const [bootstrapping, setBootstrapping] = useState(true); const [authorized, setAuthorized] = useState(Boolean(getAuthSession()?.accessToken));
  useEffect(() => { const session = getAuthSession(); if (session?.accessToken) { setAuthorized(true); setBootstrapping(false); return; } if (!session?.refreshToken) { setAuthorized(false); setBootstrapping(false); return; } let active = true; void refreshSession(session.refreshToken).then((next) => { saveAuthSession(next); if (active) setAuthorized(true); }).catch(() => { if (active) setAuthorized(false); }).finally(() => { if (active) setBootstrapping(false); }); return () => { active = false; }; }, []);
  if (bootstrapping) return <div className="authPage"><AuthCard title="جاري التحقق من الجلسة" subtitle="نستعيد حالة تسجيل الدخول من الخادم."><AuthNotice banner={{ kind: "info", message: "لحظات قليلة..." }} /></AuthCard></div>;
  if (!authorized) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return <AppShell>{children}</AppShell>;
}

export function AdminProtectedApp({ children }: { children: ReactNode }) {
  if (!isAdminSession(getAuthSession())) return <Navigate to="/road-damage/dashboard" replace />;
  return <ProtectedApp>{children}</ProtectedApp>;
}
