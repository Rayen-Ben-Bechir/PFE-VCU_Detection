import { Link } from "react-router-dom";
import { roadDamageClasses, streetSignClasses } from "../data/classes";

export default function Classes({ domain }: { domain: "street-signs" | "road-damage" }) {
  const items = domain === "street-signs" ? streetSignClasses : roadDamageClasses;
  const title = domain === "street-signs" ? "أصناف إشارات المرور" : "أصناف أضرار الطريق";
  const base = domain === "street-signs" ? "/street-signs/classes" : "/road-damage/classes";

  return (
    <div className="center">
      <section className="panel">
        <h2 className="h1" style={{ fontSize: 28 }}>{title}</h2>
        <p className="p">اختر صنفًا لعرض جميع الكشوفات الخاصة به.</p>

        <div className="listGrid">
          {items.map((c) => (
            <Link key={c.id} to={`${base}/${c.id}`} className="item">
              <div className="itemTop">
                <div>
                  <div className="itemName">{c.ar}</div>
                  <div className="itemMeta">
                    معرّف الصنف: {c.id} • اسم النموذج: {c.name}
                  </div>
                </div>
                <span className="btn secondary">فتح</span>
              </div>
            </Link>
          ))}
        </div>

        <div style={{ marginTop: 18 }}>
          <Link to="/" className="pill">رجوع</Link>
        </div>
      </section>
    </div>
  );
}