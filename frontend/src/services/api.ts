import type { ApiErrorBody, Job, ReadinessResponse } from "@/types/api";

// Same-origin by default: the Vite dev server proxies /api and /health to the backend.
// The browser only ever talks to our backend — never to Gemini directly.
const BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;
  readonly body: unknown;

  constructor(status: number, code: string, message: string, requestId: string | null, body: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.body = body;
  }
}

function isErrorBody(value: unknown): value is ApiErrorBody {
  return typeof value === "object" && value !== null && "error" in value;
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: { Accept: "application/json", "Content-Type": "application/json", ...init?.headers },
  });
  const text = await response.text();
  const body: unknown = text ? JSON.parse(text) : null;
  if (!response.ok) {
    const requestId = response.headers.get("X-Request-ID");
    if (isErrorBody(body)) {
      throw new ApiError(response.status, body.error.code, body.error.message, requestId, body);
    }
    throw new ApiError(response.status, `http_${response.status}`, response.statusText, requestId, body);
  }
  return body as T;
}

/** Readiness returns 503 with a useful body when a dependency is down; surface that body. */
export async function getReadiness(signal?: AbortSignal): Promise<ReadinessResponse> {
  try {
    return await request<ReadinessResponse>("/health/ready", { signal });
  } catch (err) {
    if (err instanceof ApiError && err.status === 503 && isReadiness(err.body)) {
      return err.body;
    }
    throw err;
  }
}

function isReadiness(value: unknown): value is ReadinessResponse {
  return typeof value === "object" && value !== null && "checks" in value && "status" in value;
}

export const jobsApi = {
  createTestJob: (message = "ping from UI") =>
    request<Job>("/api/v1/jobs/test", { method: "POST", body: JSON.stringify({ message }) }),
  get: (id: string) => request<Job>(`/api/v1/jobs/${id}`),
};
