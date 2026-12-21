import type { AdminCompany, AdminPlan, AdminUser, ExtractResult, Subscription, User, VersionInfo } from "./types";

const DEFAULT_API_URL = "http://127.0.0.1:8000";

export const API_BASE_URL =
  (import.meta.env.VITE_STONETAG_API_URL as string | undefined)?.replace(/\/$/, "") ??
  DEFAULT_API_URL;

type RequestOptions = RequestInit & {
  token?: string;
};

async function parseError(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body.detail === "string") {
      return body.detail;
    }
    if (Array.isArray(body.detail)) {
      return body.detail
        .map((item: { msg?: string } | string) => (typeof item === "string" ? item : item.msg ?? JSON.stringify(item)))
        .join(", ");
    }
    return JSON.stringify(body);
  } catch {
    return `${response.status} ${response.statusText}`;
  }
}

async function requestJson<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.token) {
    headers.set("Authorization", `Bearer ${options.token}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers
  });

  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  return response.json() as Promise<T>;
}

export async function login(email: string, password: string) {
  return requestJson<{ access_token: string; token_type: string }>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password })
  });
}

export async function checkHealth(signal?: AbortSignal) {
  return requestJson<{ ok: boolean }>("/health", signal ? { signal } : {});
}

export async function getMe(token: string) {
  return requestJson<User>("/me", { token });
}

export async function getSubscription(token: string) {
  return requestJson<Subscription>("/subscription/status", { token });
}

export async function getVersion() {
  return requestJson<VersionInfo>("/version");
}

// ── Admin ──────────────────────────────────────────────────────────────────

export async function adminGetPlans(token: string) {
  return requestJson<AdminPlan[]>("/admin/plans", { token });
}

export async function adminCreatePlan(token: string, data: { code: string; name: string; monthly_image_limit: number }) {
  return requestJson<AdminPlan>("/admin/plans", {
    method: "POST",
    token,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...data, is_active: true }),
  });
}

export async function adminTogglePlan(token: string, planId: number, isActive: boolean) {
  return requestJson<AdminPlan>(`/admin/plans/${planId}`, {
    method: "PATCH",
    token,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ is_active: isActive }),
  });
}

export async function adminGetCompanies(token: string) {
  return requestJson<AdminCompany[]>("/admin/companies", { token });
}

export async function adminCreateCompany(token: string, name: string) {
  return requestJson<AdminCompany>("/admin/companies", {
    method: "POST",
    token,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
}

export async function adminSetSubscription(token: string, companyId: number, planId: number, status: string) {
  return requestJson<AdminCompany>(`/admin/companies/${companyId}/subscription`, {
    method: "PATCH",
    token,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ plan_id: planId, status }),
  });
}

export async function adminGetUsers(token: string) {
  return requestJson<AdminUser[]>("/admin/users", { token });
}

export async function adminCreateUser(
  token: string,
  data: { company_id: number; email: string; password: string; name: string; role: string }
) {
  return requestJson<AdminUser>("/admin/users", {
    method: "POST",
    token,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...data, is_active: true }),
  });
}

// ──────────────────────────────────────────────────────────────────────────

export async function extractImage(file: File, token: string) {
  const formData = new FormData();
  formData.append("image", file, file.name);

  return requestJson<ExtractResult>("/extract", {
    method: "POST",
    token,
    body: formData
  });
}
