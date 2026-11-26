import { RefreshCw } from "lucide-react";

import { useHealth } from "@/hooks/BackendHealthContext";
import type { HealthState } from "@/hooks/useBackendHealth";
import { cn } from "@/lib/utils";

const LABELS: Record<HealthState["kind"], string> = {
  checking: "Checking backend…",
  ready: "Backend ready",
  degraded: "Backend degraded",
  unreachable: "Backend unreachable",
};

const DOT: Record<HealthState["kind"], string> = {
  checking: "bg-muted-foreground animate-pulse",
  ready: "bg-success",
  degraded: "bg-warning",
  unreachable: "bg-destructive",
};

function detail(state: HealthState): string | null {
  if (state.kind === "degraded") {
    const failing = Object.entries(state.data.checks)
      .filter(([, c]) => c.status !== "ok")
      .map(([name]) => name);
    return failing.length ? `Down: ${failing.join(", ")}` : null;
  }
  if (state.kind === "unreachable") return "API not responding";
  return null;
}

export function HealthIndicator() {
  const { state, refresh } = useHealth();
  const sub = detail(state);
  return (
    <div className="flex items-center gap-2 rounded-md border px-3 py-2 text-sm" role="status" aria-live="polite">
      <span className={cn("size-2 shrink-0 rounded-full", DOT[state.kind])} aria-hidden />
      <div className="min-w-0 flex-1">
        <div className="font-medium" data-testid="health-label">
          {LABELS[state.kind]}
        </div>
        {sub && <div className="text-muted-foreground truncate text-xs">{sub}</div>}
      </div>
      <button
        type="button"
        onClick={() => void refresh()}
        className="text-muted-foreground hover:text-foreground rounded p-1"
        aria-label="Re-check backend health"
      >
        <RefreshCw className="size-3.5" />
      </button>
    </div>
  );
}
