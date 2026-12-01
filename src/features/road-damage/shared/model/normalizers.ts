export function unwrapList<T>(data: T[] | { items?: T[]; videos?: T[]; frames?: T[]; sessions?: T[]; data?: T[] } | null | undefined): T[] {
  if (Array.isArray(data)) return data;
  if (!data || typeof data !== "object") return [];
  return data.items ?? data.videos ?? data.frames ?? data.sessions ?? data.data ?? [];
}

export function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" ? value as Record<string, unknown> : {};
}

export function getId(value: unknown): string {
  const record = asRecord(value);
  return String(record.id ?? record._id ?? record.video_id ?? record.frame_id ?? record.frameId ?? record.session_id ?? "");
}
