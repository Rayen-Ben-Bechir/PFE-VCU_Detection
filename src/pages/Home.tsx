import { Link } from "react-router-dom";

function DomainCard({
  title,
  subtitle,
  to,
  tag,
}: {
  title: string;
  subtitle: string;
  to: string;
  tag: string;
}) {
  return (
    <Link to={to} className="card">
      <h3 className="cardTitle">{title}</h3>
      <p className="cardSub">{subtitle}</p>
      <div className="badge">{tag} • اضغط للفتح</div>
      <div style={{ marginTop: 14 }}>
        <span className="btn">استعراض الأصناف ←</span>
      </div>
    </Link>
  );
}

export default function Home() {
  return (
    <div className="center">
      <section className="panel">
        <div style={{ marginBottom: 18 }}>
          <Link to="/detect" className="btn">الكشف الموحّد: فيديو أو بث مباشر</Link>
          <Link to="/maintenance/map" className="btn secondary" style={{ marginInlineStart: 10 }}>معاينة خريطة الصيانة</Link>
        </div>
        <h1 className="h1">اختر نوع الكشف</h1>
        <p className="p">
          اختر المجال، ثم الصنف، ثم شاهد جميع الكشوفات مع الصورة واسم الملف والتاريخ وموقع GPS.
        </p>

        <div className="grid2">
          <DomainCard
            title="إشارات المرور"
            subtitle="تحذير، إرشاد، منع، إلزام."
            to="/street-signs/dashboard"
            tag="علامات الطريق"
          />
          <DomainCard
            title="أضرار الطريق"
            subtitle="حفرة، تشقّق، غطاء بالوعة."
            to="/road-damage/classes"
            tag="عيوب الطريق"
          />
        </div>
      </section>
    </div>
  );
}
