import type { ReactNode } from "react";
import { Link } from "react-router-dom";

export type AuthBanner = {
  kind: "success" | "error" | "info";
  message: string;
};

export function AuthNotice({ banner }: { banner: AuthBanner | null }) {
  if (!banner) return null;
  return <div className={`authBanner ${banner.kind}`}>{banner.message}</div>;
}

export function AuthCard({ title, subtitle, backTo, children }: { title: string; subtitle: string; backTo?: string; children: ReactNode }) {
  return <section className="authCard">
    <div className="authHeaderRow">
      <div className="authKicker">VCU</div>
      {backTo ? <Link className="textLink authBackButton" to={backTo}>رجوع</Link> : null}
    </div>
    <h1 className="authTitle">{title}</h1>
    <p className="authSubtitle">{subtitle}</p>
    {children}
  </section>;
}
