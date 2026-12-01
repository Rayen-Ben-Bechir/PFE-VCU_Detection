import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { clearAuthSession, getAuthSession, getSessionIdentity, getUserProfile, isAdminSession } from "../lib/auth";

export default function AppShell({ children }: { children: React.ReactNode }) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const menuRef = useRef<HTMLDivElement | null>(null);
  const session = getAuthSession();
  const identity = getSessionIdentity(session);
  const isAdmin = isAdminSession(session);
  const inRoadDamage = pathname.startsWith("/road-damage");
  const inStreetSigns = pathname.startsWith("/street-signs");
  const [avatarUrl, setAvatarUrl] = useState(session?.image ?? "");
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadProfile() {
      if (!session?.accessToken || !session?.userId) {
        return;
      }

      try {
        const profile = await getUserProfile(session.userId, session.accessToken);
        if (!active) {
          return;
        }

        const nextAvatar = profile.image ?? profile.photo ?? profile.avatar ?? "";
        if (nextAvatar) {
          setAvatarUrl(nextAvatar);
        }
      } catch {
        if (active && session?.image) {
          setAvatarUrl(session.image);
        }
      }
    }

    loadProfile();

    return () => {
      active = false;
    };
  }, [session?.accessToken, session?.image, session?.userId]);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (!menuRef.current?.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    }

    window.addEventListener("mousedown", handleClickOutside);
    return () => window.removeEventListener("mousedown", handleClickOutside);
  }, []);

  function handleLogout() {
    clearAuthSession();
    navigate("/login", { replace: true });
  }

  return (
    <div className="shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brandGroup">
            <Link to="/app" className="brand">
              VCU Detection
            </Link>
            <div className="userMenu" ref={menuRef}>
              <button
                type="button"
                className="userAvatarButton"
                onClick={() => setMenuOpen((current) => !current)}
                aria-haspopup="menu"
                aria-expanded={menuOpen}
              >
                {avatarUrl ? (
                  <img
                    className="userAvatar"
                    src={avatarUrl}
                    alt={identity.name ? `صورة ${identity.name}` : "صورة المستخدم"}
                  />
                ) : (
                  <span className="userAvatarFallback">
                    {identity.name?.slice(0, 1)?.toUpperCase() ?? "م"}
                  </span>
                )}
              </button>

              {menuOpen ? (
                <div className="userMenuPanel" role="menu">
                  <div className="userMenuItem" style={{ cursor: "default", opacity: 0.8 }}>
                    {identity.name ?? session?.email ?? "مستخدم"}
                    {identity.role ? ` · ${identity.role}` : ""}
                  </div>
                  <Link className="userMenuItem" to="/profile" onClick={() => setMenuOpen(false)}>
                    تعديل الملف الشخصي
                  </Link>
                  <Link className="userMenuItem" to="/change-password" onClick={() => setMenuOpen(false)}>
                    تغيير كلمة المرور
                  </Link>
                  <button type="button" className="userMenuItem danger" onClick={handleLogout}>
                    تسجيل الخروج
                  </button>
                </div>
              ) : null}
            </div>
          </div>

          <nav className="nav">
            <Link className={`pill ${pathname === "/app" ? "active" : ""}`} to="/app">
              الرئيسية
            </Link>
            <Link className={`pill ${pathname.startsWith("/road-damage") ? "active" : ""}`} to="/road-damage/dashboard">
              أضرار الطرق
            </Link>
            <Link className={`pill ${pathname.startsWith("/street-signs") ? "active" : ""}`} to="/street-signs/dashboard">
              إشارات المرور
            </Link>
          </nav>
        </div>
      </header>

      {inRoadDamage ? (
        <nav
          style={{
            display: "flex",
            gap: 8,
            justifyContent: "center",
            padding: "10px 16px 0",
            flexWrap: "wrap",
          }}
        >
          <Link className={`pill ${pathname === "/road-damage/dashboard" ? "active" : ""}`} to="/road-damage/dashboard">
            لوحة البيانات
          </Link>
          <Link
            className={`pill ${pathname === "/road-damage/videos" || pathname === "/road-damage/upload" ? "active" : ""}`}
            to="/road-damage/videos"
          >
            الفيديوهات
          </Link>
          <Link className={`pill ${pathname === "/road-damage/frames" ? "active" : ""}`} to="/road-damage/frames">
            الإطارات
          </Link>
          <Link className={`pill ${pathname === "/road-damage/camera" ? "active" : ""}`} to="/road-damage/camera">
            الكاميرا
          </Link>
          <Link
            className={`pill ${pathname === "/road-damage/camera/sessions" ? "active" : ""}`}
            to="/road-damage/camera/sessions"
          >
            الجلسات
          </Link>
          <Link className={`pill ${pathname === "/road-damage/classes" ? "active" : ""}`} to="/road-damage/classes">
            الأصناف
          </Link>
          {isAdmin ? (
            <Link
              className={`pill ${pathname === "/road-damage/admin/users" ? "active" : ""}`}
              to="/road-damage/admin/users"
            >
              المستخدمون
            </Link>
          ) : null}
        </nav>
      ) : null}

      {inStreetSigns ? (
        <nav style={{ display: "flex", gap: 8, justifyContent: "center", padding: "10px 16px 0", flexWrap: "wrap" }}>
          <Link className={`pill ${pathname === "/street-signs/dashboard" ? "active" : ""}`} to="/street-signs/dashboard">لوحة البيانات</Link>
          <Link className={`pill ${pathname.startsWith("/street-signs/videos") || pathname === "/street-signs/upload" ? "active" : ""}`} to="/street-signs/videos">الفيديوهات</Link>
          <Link className={`pill ${pathname === "/street-signs/frames" ? "active" : ""}`} to="/street-signs/frames">الإطارات</Link>
          <Link className={`pill ${pathname.startsWith("/street-signs/camera") ? "active" : ""}`} to="/street-signs/camera">الكاميرا</Link>
          <Link className={`pill ${pathname.startsWith("/street-signs/classes") ? "active" : ""}`} to="/street-signs/classes">الأصناف</Link>
          {isAdmin ? <Link className={`pill ${pathname === "/street-signs/admin/users" ? "active" : ""}`} to="/street-signs/admin/users">المستخدمون</Link> : null}
        </nav>
      ) : null}

      <main className="container">{children}</main>
    </div>
  );
}
