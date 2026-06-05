import type { ExtractResult, Subscription, User, VersionInfo } from "./types";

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

export async function checkHealth() {
  return requestJson<{ ok: boolean }>("/health");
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

export async function extractImage(file: File, token: string) {
  const formData = new FormData();
  formData.append("image", file, file.name);

  return requestJson<ExtractResult>("/extract", {
    method: "POST",
    token,
    body: formData
  });
}
