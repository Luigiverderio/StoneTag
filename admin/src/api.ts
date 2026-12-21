import type {
  AdminCompany,
  AdminPlan,
  AdminUsage,
  AdminUser,
  CompanyCreate,
  CurrentUser,
  PlanCreate,
  PlanUpdate,
  SubscriptionUpdate,
  TokenResponse,
  UserCreate,
  UserUpdate
} from "./types";

const DEFAULT_API_URL = "http://127.0.0.1:8000";

export const API_BASE_URL =
  (import.meta.env.VITE_STONETAG_API_URL as string | undefined)?.replace(/\/$/, "") ?? DEFAULT_API_URL;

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
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers
  });

  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export function login(email: string, password: string) {
  return requestJson<TokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password })
  });
}

export function getMe(token: string) {
  return requestJson<CurrentUser>("/me", { token });
}

export function listCompanies(token: string) {
  return requestJson<AdminCompany[]>("/admin/companies", { token });
}

export function createCompany(token: string, payload: CompanyCreate) {
  return requestJson<AdminCompany>("/admin/companies", {
    method: "POST",
    token,
    body: JSON.stringify(payload)
  });
}

export function deleteCompany(token: string, companyId: number) {
  return requestJson<void>(`/admin/companies/${companyId}`, {
    method: "DELETE",
    token
  });
}

export function listUsers(token: string) {
  return requestJson<AdminUser[]>("/admin/users", { token });
}

export function createUser(token: string, payload: UserCreate) {
  return requestJson<AdminUser>("/admin/users", {
    method: "POST",
    token,
    body: JSON.stringify(payload)
  });
}

export function updateUser(token: string, userId: number, payload: UserUpdate) {
  return requestJson<AdminUser>(`/admin/users/${userId}`, {
    method: "PATCH",
    token,
    body: JSON.stringify(payload)
  });
}

export function resetUserPassword(token: string, userId: number, password: string) {
  return requestJson<AdminUser>(`/admin/users/${userId}/reset-password`, {
    method: "POST",
    token,
    body: JSON.stringify({ password })
  });
}

export function deleteUser(token: string, userId: number) {
  return requestJson<void>(`/admin/users/${userId}`, {
    method: "DELETE",
    token
  });
}

export function listPlans(token: string) {
  return requestJson<AdminPlan[]>("/admin/plans", { token });
}

export function createPlan(token: string, payload: PlanCreate) {
  return requestJson<AdminPlan>("/admin/plans", {
    method: "POST",
    token,
    body: JSON.stringify(payload)
  });
}

export function updatePlan(token: string, planId: number, payload: PlanUpdate) {
  return requestJson<AdminPlan>(`/admin/plans/${planId}`, {
    method: "PATCH",
    token,
    body: JSON.stringify(payload)
  });
}

export function deletePlan(token: string, planId: number) {
  return requestJson<void>(`/admin/plans/${planId}`, {
    method: "DELETE",
    token
  });
}

export function updateCompanySubscription(token: string, companyId: number, payload: SubscriptionUpdate) {
  return requestJson<AdminCompany>(`/admin/companies/${companyId}/subscription`, {
    method: "PATCH",
    token,
    body: JSON.stringify(payload)
  });
}

export function listUsage(token: string, params: { companyId?: number; period?: string }) {
  const search = new URLSearchParams();
  if (params.companyId) {
    search.set("company_id", String(params.companyId));
  }
  if (params.period) {
    search.set("period", params.period);
  }
  const suffix = search.toString() ? `?${search}` : "";
  return requestJson<AdminUsage[]>(`/admin/usage${suffix}`, { token });
}
