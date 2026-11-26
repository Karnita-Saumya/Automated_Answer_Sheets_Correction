import { useCallback, useEffect, useRef, useState } from "react";

import { getReadiness } from "@/services/api";
import type { ReadinessResponse } from "@/types/api";

export type HealthState =
  | { kind: "checking" }
  | { kind: "ready"; data: ReadinessResponse; checkedAt: Date }
  | { kind: "degraded"; data: ReadinessResponse; checkedAt: Date }
  | { kind: "unreachable"; error: string; checkedAt: Date };

export const HEALTH_POLL_MS = 15_000;

export function useBackendHealth(pollMs: number = HEALTH_POLL_MS) {
  const [state, setState] = useState<HealthState>({ kind: "checking" });
  const controllerRef = useRef<AbortController | null>(null);

  const check = useCallback(async () => {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    try {
      const data = await getReadiness(controller.signal);
      setState({ kind: data.status === "ready" ? "ready" : "degraded", data, checkedAt: new Date() });
    } catch (err) {
      if (controller.signal.aborted) return;
      setState({
        kind: "unreachable",
        error: err instanceof Error ? err.message : "Unknown error",
        checkedAt: new Date(),
      });
    }
  }, []);

  useEffect(() => {
    void check();
    const timer = window.setInterval(() => void check(), pollMs);
    return () => {
      window.clearInterval(timer);
      controllerRef.current?.abort();
    };
  }, [check, pollMs]);

  return { state, refresh: check };
}
