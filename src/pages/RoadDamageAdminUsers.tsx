import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getUserActivity, getUserStats, listUsers, type UserStat } from "../lib/roadDamageApi";

type UserDetailResponse = Record<string, unknown> & {
  user?: Record<string, unknown>;
  recent_videos?: Array<Record<string, unknown>>;
  recent_activity?: Array<Record<string, unknown>>;
  activity?: Array<Record<string, unknown>>;
  recent_frames?: Array<Record<string, unknown>>;
  recent_sessions?: Array<Record<string, unknown>>;
};

type DisplayUser = UserStat & {
  videos_count: number;
  frames_count: number;
  sessions_count: number;
  diagnoses_count: number;
  active_sessions_count: number;
  latest_activity_at?: string;
};

function toNumber(value: unknown): number {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string") {
    const parsed = Number(value);
    if (Number.isFinite(parsed)) return parsed;
  }
  return 0;
}

function fmtDate(iso?: string) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function unwrapUsers(data: UserStat[] | { users?: UserStat[] } | null | undefined): UserStat[] {
  if (Array.isArray(data)) return data;
  if (data && typeof data === "object") {
    return data.users ?? [];
  }
  return [];
}

function pickSource(entry: Record<string, unknown>): Record<string, unknown> {
  const nestedUser = entry.user;
  if (nestedUser && typeof nestedUser === "object" && !Array.isArray(nestedUser)) {
    return nestedUser as Record<string, unknown>;
  }
  return entry;
}

function normalizeUser(entry: Record<string, unknown>): DisplayUser {
  const source = pickSource(entry);
  const videos = toNumber(source.videos_count ?? source.videos ?? entry.videos_count ?? entry.videos);
  const frames = toNumber(source.frames_count ?? source.frames ?? entry.frames_count ?? entry.frames);
  const sessions = toNumber(
    source.sessions_count ??
      source.live_sessions ??
      source.live_sessions_count ??
      entry.sessions_count ??
      entry.live_sessions ??
      entry.live_sessions_count,
  );
  const diagnoses = toNumber(source.diagnoses_count ?? source.diagnoses ?? entry.diagnoses_count ?? entry.diagnoses);
  const activeSessions = toNumber(
    source.active_sessions_count ??
      source.active_sessions ??
      entry.active_sessions_count ??
      entry.active_sessions,
  );

  return {
    id: String(source.id ?? source.user_id ?? entry.id ?? entry.user_id ?? ""),
    user_id: String(source.user_id ?? entry.user_id ?? source.id ?? entry.id ?? ""),
    name: typeof source.name === "string" ? source.name : typeof entry.name === "string" ? entry.name : undefined,
    email: typeof source.email === "string" ? source.email : typeof entry.email === "string" ? entry.email : undefined,
    role: typeof source.role === "string" ? source.role : typeof entry.role === "string" ? entry.role : undefined,
    videos_count: videos,
    frames_count: frames,
    sessions_count: sessions,
    diagnoses_count: diagnoses,
    active_sessions_count: activeSessions,
    latest_activity_at:
      (typeof source.latest_activity_at === "string" && source.latest_activity_at) ||
      (typeof source.latest_activity === "string" && source.latest_activity) ||
      (typeof source.updated_at === "string" && source.updated_at) ||
      (typeof entry.latest_activity_at === "string" && entry.latest_activity_at) ||
      undefined,
  };
}

function unwrapDetailLists(data: UserDetailResponse | null | undefined) {
  const detail = data ?? {};
  const userSource = detail.user && typeof detail.user === "object" && !Array.isArray(detail.user) ? detail.user : detail;
  const recentVideos = Array.isArray(detail.recent_videos) ? detail.recent_videos : [];
  const recentActivity = Array.isArray(detail.recent_activity)
    ? detail.recent_activity
    : Array.isArray(detail.activity)
      ? detail.activity
      : [];
  const recentFrames = Array.isArray(detail.recent_frames) ? detail.recent_frames : [];
  const recentSessions = Array.isArray(detail.recent_sessions) ? detail.recent_sessions : [];

  return {
    user: normalizeUser(userSource),
    recentVideos,
    recentActivity,
    recentFrames,
    recentSessions,
  };
}

function formatActivity(entry: Record<string, unknown>, index: number): { title: string; subtitle: string; meta: string } {
  const kind =
    (typeof entry.type === "string" && entry.type) ||
    (typeof entry.action === "string" && entry.action) ||
    (typeof entry.event === "string" && entry.event) ||
    "Activity";
  const subject =
    (typeof entry.description === "string" && entry.description) ||
    (typeof entry.message === "string" && entry.message) ||
    (typeof entry.title === "string" && entry.title) ||
    (typeof entry.name === "string" && entry.name) ||
    `Event ${index + 1}`;
  const timestamp =
    (typeof entry.created_at === "string" && entry.created_at) ||
    (typeof entry.timestamp === "string" && entry.timestamp) ||
    (typeof entry.date === "string" && entry.date) ||
    (typeof entry.at === "string" && entry.at) ||
    undefined;

  const subjectParts: string[] = [];
  if (typeof entry.video_id === "string" && entry.video_id) subjectParts.push(`video ${entry.video_id.slice(-6)}`);
  if (typeof entry.frame_id === "string" && entry.frame_id) subjectParts.push(`frame ${entry.frame_id.slice(-6)}`);
  if (typeof entry.session_id === "string" && entry.session_id) subjectParts.push(`session ${entry.session_id.slice(-6)}`);

  return {
    title: kind,
    subtitle: subject,
    meta: [subjectParts.join(" | "), timestamp ? fmtDate(timestamp) : ""].filter(Boolean).join("  "),
  };
}

export default function RoadDamageAdminUsers() {
  const [users, setUsers] = useState<DisplayUser[]>([]);
  const [selectedUser, setSelectedUser] = useState<string | null>(null);
  const [detail, setDetail] = useState<UserDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function loadUsers() {
    setLoading(true);
    setError(null);
    try {
      const data = await listUsers();
      setUsers(unwrapUsers(data).map((user) => normalizeUser(user as unknown as Record<string, unknown>)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load users");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadUsers();
  }, []);

  async function handleSelectUser(userId?: string) {
    if (!userId) return;

    setSelectedUser(userId);
    setDetailLoading(true);
    setError(null);

    try {
      const [statsData, activityData] = await Promise.all([getUserStats(userId), getUserActivity(userId)]);
      const merged: UserDetailResponse =
        statsData && typeof statsData === "object" ? { ...(statsData as Record<string, unknown>) } : {};

      if (activityData && typeof activityData === "object") {
        Object.assign(merged, activityData as Record<string, unknown>);
      }

      setDetail(merged);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load user detail");
      setDetail(null);
    } finally {
      setDetailLoading(false);
    }
  }

  const selectedDetail = unwrapDetailLists(detail);
  const activityRows = selectedDetail.recentActivity.map((entry, index) => formatActivity(entry, index));

  return (
    <div className="center road-admin" style={{ placeItems: "start" }}>
      <section className="panel road-admin-panel" style={{ marginTop: 28 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 14, flexWrap: "wrap" }}>
          <div>
            <span className="rd-kicker"><b /> إدارة النشاط</span>
            <h2 className="h1" style={{ fontSize: 28 }}>لوحة مستخدمي أضرار الطرق</h2>
            <p className="p">راقب نشاط المستخدمين والفيديوهات والإطارات والجلسات المباشرة من شاشة واحدة.</p>
          </div>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignSelf: "flex-start" }}>
            <button type="button" className="pill" onClick={() => void loadUsers()}>
              ↻ تحديث
            </button>
            <Link to="/road-damage/dashboard" className="pill">لوحة البيانات</Link>
            <Link to="/road-damage/videos" className="pill">الفيديوهات</Link>
          </div>
        </div>

        {error ? (
          <div
            style={{
              marginTop: 16,
              padding: 12,
              borderRadius: 12,
              border: "1px solid rgba(220,38,38,0.18)",
              background: "rgba(220,38,38,0.08)",
              color: "#991b1b",
            }}
          >
            {error}
          </div>
        ) : null}

        {loading ? (
          <div className="item" style={{ marginTop: 18, padding: 24, textAlign: "center" }}>
            <div className="itemName">Loading users...</div>
          </div>
        ) : users.length === 0 ? (
          <div className="item" style={{ marginTop: 18, padding: 24, textAlign: "center" }}>
            <div className="itemMeta">No users found.</div>
          </div>
        ) : (
          <div className="listGrid road-admin-grid" style={{ marginTop: 18 }}>
            {users.map((user) => {
              const userId = user.user_id ?? user.id ?? "";
              const active = selectedUser === userId;

              return (
                <button
                  key={userId}
                  type="button"
                  onClick={() => handleSelectUser(userId)}
                  style={{ border: "none", background: "none", padding: 0, textAlign: "left", cursor: "pointer" }}
                >
                  <div className="item" style={{ borderColor: active ? "var(--accent)" : undefined }}>
                    <div className="itemTop">
                      <div>
                        <div className="itemName">{user.name ?? user.email ?? userId}</div>
                        <div className="itemMeta">{user.email ?? userId}</div>
                      </div>
                      <span className="badge">{user.role ?? "user"}</span>
                    </div>
                    <div className="kv" style={{ marginTop: 10 }}>
                      <div className="k">Videos</div>
                      <div className="v">{user.videos_count}</div>
                      <div className="k">Frames</div>
                      <div className="v">{user.frames_count}</div>
                      <div className="k">Live sessions</div>
                      <div className="v">{user.sessions_count}</div>
                      <div className="k">Active sessions</div>
                      <div className="v">{user.active_sessions_count}</div>
                      <div className="k">Diagnoses</div>
                      <div className="v">{user.diagnoses_count}</div>
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        )}

        {selectedUser ? (
          <div style={{ marginTop: 24 }}>
            <h3 style={{ fontSize: 18, fontWeight: 700, margin: "0 0 12px" }}>Selected user detail</h3>
            {detailLoading ? (
              <div className="item" style={{ padding: 18, textAlign: "center" }}>
                <div className="itemName">Loading detail...</div>
              </div>
            ) : (
              <>
                <div className="grid2">
                  <div className="item">
                    <div className="itemName">{selectedDetail.user.name ?? selectedDetail.user.email ?? selectedUser}</div>
                    <div className="itemMeta">{selectedDetail.user.email ?? selectedUser}</div>
                    <div className="kv" style={{ marginTop: 10 }}>
                      <div className="k">Videos</div>
                      <div className="v">{selectedDetail.user.videos_count}</div>
                      <div className="k">Frames</div>
                      <div className="v">{selectedDetail.user.frames_count}</div>
                      <div className="k">Live sessions</div>
                      <div className="v">{selectedDetail.user.sessions_count}</div>
                      <div className="k">Active sessions</div>
                      <div className="v">{selectedDetail.user.active_sessions_count}</div>
                      <div className="k">Diagnoses</div>
                      <div className="v">{selectedDetail.user.diagnoses_count}</div>
                      <div className="k">Last activity</div>
                      <div className="v">{fmtDate(selectedDetail.user.latest_activity_at)}</div>
                    </div>
                  </div>

                  <div className="item admin-user-insight">
                    <div className="itemName">ملخص النشاط</div>
                    <p className="itemMeta" style={{ marginTop: 8 }}>نظرة سريعة على إنتاجية المستخدم وآخر العناصر المتاحة.</p>
                    <div className="admin-detail-stat-grid">
                      <div><span>الفيديوهات</span><strong>{selectedDetail.user.videos_count}</strong></div>
                      <div><span>الإطارات</span><strong>{selectedDetail.user.frames_count}</strong></div>
                      <div><span>التشخيصات</span><strong>{selectedDetail.user.diagnoses_count}</strong></div>
                      <div><span>الجلسات</span><strong>{selectedDetail.user.sessions_count}</strong></div>
                    </div>
                  </div>
                </div>

                <div className="admin-activity-table" style={{ marginTop: 24 }}>
                  <div className="rd-card-head"><div><span className="rd-overline">سجل النشاط</span><h3>أحدث عمليات المستخدم</h3></div></div>
                  {activityRows.length ? <div className="table-responsive"><table className="table table-sm"><thead><tr><th>النشاط</th><th>التفاصيل</th><th>الوقت</th></tr></thead><tbody>{activityRows.map((activity, index) => <tr key={`${activity.title}-${index}`}><td>{activity.title}</td><td>{activity.subtitle}</td><td>{activity.meta || "—"}</td></tr>)}</tbody></table></div> : <div className="rd-empty-list">لا توجد عمليات حديثة متاحة لهذا المستخدم.</div>}
                </div>

                {selectedDetail.recentVideos.length > 0 ? (
                  <div style={{ marginTop: 24 }}>
                    <div className="admin-activity-table"><div className="rd-card-head"><div><span className="rd-overline">الفيديوهات</span><h3>أحدث الفيديوهات المرفوعة</h3></div></div><div className="table-responsive"><table className="table table-sm"><thead><tr><th>الفيديو</th><th>الحالة</th><th>الإطارات</th><th>FPS</th><th>التاريخ</th></tr></thead><tbody>{selectedDetail.recentVideos.map((video, index) => <tr key={`${String(video.id ?? index)}`}><td>{String(video.filename ?? video.name ?? `فيديو ${index + 1}`)}</td><td><span className={`rd-status ${String(video.status ?? "").toLowerCase()}`}>{String(video.status ?? "—")}</span></td><td>{toNumber(video.frame_count ?? video.frameCount)}</td><td>{Number(video.fps ?? 0).toFixed(1)}</td><td>{fmtDate(String(video.created_at ?? video.createdAt ?? ""))}</td></tr>)}</tbody></table></div></div>
                  </div>
                ) : null}

                {selectedDetail.recentActivity.length > 0 ? (
                  <div style={{ marginTop: 24 }}>
                    <h4 style={{ fontSize: 16, fontWeight: 700, margin: "0 0 12px" }}>النشاط الحديث</h4>
                    <div className="listGrid">
                      {selectedDetail.recentActivity.map((entry, index) => {
                        const activity = formatActivity(entry, index);
                        return (
                          <div key={`${activity.title}-${index}`} className="item">
                            <div className="itemTop">
                              <div>
                                <div className="itemName">{activity.title}</div>
                                <div className="itemMeta">{activity.subtitle}</div>
                              </div>
                            </div>
                            <div className="itemMeta" style={{ marginTop: 8 }}>
                              {activity.meta || "No timestamp available"}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ) : null}

                {selectedDetail.recentFrames.length > 0 ? (
                  <div style={{ marginTop: 24 }}>
                    <div className="admin-activity-table"><div className="rd-card-head"><div><span className="rd-overline">الإطارات</span><h3>أحدث الإطارات المكتشفة</h3></div></div><div className="table-responsive"><table className="table table-sm"><thead><tr><th>رقم الإطار</th><th>الصنف</th><th>الثقة</th><th>التاريخ</th></tr></thead><tbody>{selectedDetail.recentFrames.map((frame, index) => <tr key={`${String(frame.id ?? index)}`}><td>#{String(frame.frame_number ?? frame.frameNumber ?? index + 1)}</td><td>{String(frame.class_name ?? frame.className ?? "—")}</td><td>{toNumber(frame.confidence) > 0 ? `${Math.round(toNumber(frame.confidence) * 100)}%` : "—"}</td><td>{fmtDate(String(frame.created_at ?? frame.createdAt ?? ""))}</td></tr>)}</tbody></table></div></div>
                  </div>
                ) : null}
              </>
            )}
          </div>
        ) : null}
      </section>
    </div>
  );
}
