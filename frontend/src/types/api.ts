// Mirrors backend/app/schemas. Keep in sync when backend schemas change.

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details: unknown;
    request_id: string | null;
  };
}

export type CheckStatus = "ok" | "error";

export interface DependencyCheck {
  status: CheckStatus;
  latency_ms: number | null;
  error: string | null;
}

export interface ReadinessResponse {
  status: "ready" | "not_ready";
  checks: Record<string, DependencyCheck>;
  gemini_configured: boolean;
}

export type JobStatus = "queued" | "running" | "retrying" | "succeeded" | "failed";

export interface Job {
  id: string;
  job_type: string;
  status: JobStatus;
  entity_type: string | null;
  entity_id: string | null;
  payload_json: Record<string, unknown>;
  result_json: Record<string, unknown> | null;
  attempt_count: number;
  max_attempts: number;
  error_type: string | null;
  error_message: string | null;
  request_id: string | null;
  created_at: string;
  updated_at: string;
  started_at: string | null;
  completed_at: string | null;
}
