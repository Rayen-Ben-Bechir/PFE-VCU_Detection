export type AuthSession = {
  accessToken: string;
  refreshToken: string;
  userId: string;
  name: string;
  email?: string;
  image?: string;
  role?: string;
};

export type UserProfile = {
  _id?: string;
  id?: string;
  userId?: string;
  name?: string;
  email?: string;
  phoneNumber?: string;
  region?: string;
  role?: string;
  image?: string;
  photo?: string;
  avatar?: string;
};

export type LoginPayload = {
  email: string;
  password: string;
};

export type SignupPayload = {
  name: string;
  email: string;
  password: string;
  phoneNumber: string;
  region: string;
  role: string;
  image?: string;
};

export type ForgotPasswordPayload = {
  email: string;
};

export type ResetPasswordPayload = {
  resetToken: string;
  newPassword: string;
};

export type ChangePasswordPayload = {
  oldPassword: string;
  newPassword: string;
};

export type UpdateUserPayload = {
  name?: string;
  email?: string;
  password?: string;
  phoneNumber?: string;
  region?: string;
  role?: string;
  image?: string;
};

type RequestOptions = {
  method?: string;
  body?: unknown;
  formData?: FormData;
  token?: string;
};

// Auth and detection are separate services. Keep the legacy variable as a fallback
// so existing local setups keep working during the transition.
const API_BASE_URL = import.meta.env.VITE_AUTH_API_URL?.trim() || import.meta.env.VITE_API_URL?.trim() || "http://localhost:3000";
const SESSION_KEY = "vcu-auth-session";

function readStoredValue<T>(value: string | null): T | null {
  if (!value) {
    return null;
  }

  try {
    return JSON.parse(value) as T;
  } catch {
    return null;
  }
}

export function getAuthSession(): AuthSession | null {
  const stored = readStoredValue<AuthSession & Record<string, unknown>>(window.localStorage.getItem(SESSION_KEY));
  if (!stored) return null;

  // Nest deployments may return snake_case tokens. Normalize old persisted
  // sessions as well, so the detection service always receives a JWT.
  const accessToken = stored.accessToken || (typeof stored.access_token === "string" ? stored.access_token : "");
  const refreshToken = stored.refreshToken || (typeof stored.refresh_token === "string" ? stored.refresh_token : "");
  const userId = stored.userId || (typeof stored.user_id === "string" ? stored.user_id : "") || decodeJwtClaims(accessToken)?.sub?.toString() || "";
  return { ...stored, accessToken, refreshToken, userId };
}

export function saveAuthSession(session: AuthSession): void {
  const raw = session as AuthSession & Record<string, unknown>;
  const accessToken = raw.accessToken || (typeof raw.access_token === "string" ? raw.access_token : "");
  const refreshToken = raw.refreshToken || (typeof raw.refresh_token === "string" ? raw.refresh_token : "");
  const claims = decodeJwtClaims(accessToken);
  window.localStorage.setItem(SESSION_KEY, JSON.stringify({
    ...raw,
    accessToken,
    refreshToken,
    userId: raw.userId || (typeof raw.user_id === "string" ? raw.user_id : "") || claims?.sub?.toString() || "",
    name: raw.name || claims?.name?.toString() || "",
    email: raw.email || claims?.email?.toString(),
    role: raw.role || claims?.role?.toString(),
  }));
}

export function clearAuthSession(): void {
  window.localStorage.removeItem(SESSION_KEY);
}

function base64UrlToJson<T>(value: string): T | null {
  try {
    const normalized = value.replace(/-/g, "+").replace(/_/g, "/");
    const padded = normalized.padEnd(Math.ceil(normalized.length / 4) * 4, "=");
    const decoded = window.atob(padded);
    return JSON.parse(decoded) as T;
  } catch {
    return null;
  }
}

export type JwtClaims = {
  sub?: string;
  userId?: string;
  role?: string;
  email?: string;
  name?: string;
  [key: string]: unknown;
};

export function decodeJwtClaims(token?: string): JwtClaims | null {
  if (!token) {
    return null;
  }

  const parts = token.split(".");
  if (parts.length < 2) {
    return null;
  }

  return base64UrlToJson<JwtClaims>(parts[1]);
}

export function getSessionRole(session = getAuthSession()): string | undefined {
  const sessionRole = session?.role?.trim();
  if (sessionRole) {
    return sessionRole;
  }

  return decodeJwtClaims(session?.accessToken ?? undefined)?.role?.toString();
}

export function isAdminSession(session = getAuthSession()): boolean {
  const role = getSessionRole(session)?.toLowerCase() ?? "";
  return ["admin", "administrator", "superadmin", "super_admin"].includes(role);
}

export function getSessionIdentity(session = getAuthSession()): {
  userId?: string;
  name?: string;
  email?: string;
  role?: string;
} {
  const claims = decodeJwtClaims(session?.accessToken ?? undefined);

  return {
    userId: session?.userId || claims?.userId?.toString() || claims?.sub?.toString(),
    name: session?.name || claims?.name?.toString(),
    email: session?.email || claims?.email?.toString(),
    role: getSessionRole(session) || claims?.role?.toString(),
  };
}

function normalizeErrorMessage(error: unknown): string {
  if (typeof error === "string") {
    return error;
  }

  if (Array.isArray(error)) {
    return error.map((item) => normalizeErrorMessage(item)).filter(Boolean).join("\n");
  }

  if (error && typeof error === "object") {
    const message = (error as { message?: unknown }).message;
    if (typeof message === "string") {
      return message;
    }
    if (Array.isArray(message)) {
      return message.map((item) => String(item)).join("\n");
    }
  }

  return "Something went wrong while talking to the auth backend.";
}

async function requestJson<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: options.method ?? "GET",
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}),
    },
    body: options.formData ?? (options.body ? JSON.stringify(options.body) : undefined),
  });

  const text = await response.text();
  let payload: unknown = null;

  if (text) {
    try {
      payload = JSON.parse(text) as unknown;
    } catch {
      payload = text;
    }
  }

  if (!response.ok) {
    const errorPayload = payload as { message?: unknown } | null;
    throw new Error(normalizeErrorMessage(errorPayload?.message ?? payload));
  }

  return payload as T;
}

export async function login(payload: LoginPayload): Promise<AuthSession> {
  return requestJson<AuthSession>("/auth/login", {
    method: "POST",
    body: payload,
  });
}

export async function signup(payload: SignupPayload): Promise<unknown> {
  return requestJson<unknown>("/auth/signup", {
    method: "POST",
    body: payload,
  });
}

export async function forgotPassword(payload: ForgotPasswordPayload): Promise<{ message?: string }> {
  return requestJson<{ message?: string }>("/auth/forgot-password", {
    method: "POST",
    body: payload,
  });
}

export async function resetPassword(payload: ResetPasswordPayload): Promise<{ message?: string }> {
  return requestJson<{ message?: string }>("/auth/reset-password", {
    method: "PUT",
    body: payload,
  });
}

export async function changePassword(accessToken: string, payload: ChangePasswordPayload): Promise<{ message?: string }> {
  return requestJson<{ message?: string }>('/auth/change-password', {
    method: 'PUT',
    body: payload,
    token: accessToken,
  });
}

export async function refreshSession(refreshToken: string): Promise<AuthSession> {
  return requestJson<AuthSession>("/auth/refresh", {
    method: "POST",
    body: { refreshToken },
  });
}

export async function getUserProfile(userId: string, accessToken: string): Promise<UserProfile> {
  return requestJson<UserProfile>(`/auth/connect/${userId}`, {
    token: accessToken,
  });
}

export async function updateUserProfile(
  userId: string,
  accessToken: string,
  payload: UpdateUserPayload,
): Promise<UserProfile> {
  return requestJson<UserProfile>(`/auth/${userId}`, {
    method: 'PUT',
    body: payload,
    token: accessToken,
  });
}

export async function uploadImageFile(file: File): Promise<{ url?: string; filename?: string }> {
  const formData = new FormData();
  formData.append("photo", file);

  return requestJson<{ url?: string; filename?: string }>("/upload", {
    method: "POST",
    formData,
  });
}
