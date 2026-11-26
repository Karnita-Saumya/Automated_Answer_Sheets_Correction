import { createContext, useContext, type ReactNode } from "react";

import { useBackendHealth, type HealthState } from "@/hooks/useBackendHealth";

interface HealthContextValue {
  state: HealthState;
  refresh: () => Promise<void>;
}

const HealthContext = createContext<HealthContextValue | null>(null);

/** One poller for the whole app; the sidebar indicator and Overview share its result. */
export function BackendHealthProvider({ children, pollMs }: { children: ReactNode; pollMs?: number }) {
  const value = useBackendHealth(pollMs);
  return <HealthContext.Provider value={value}>{children}</HealthContext.Provider>;
}

export function useHealth(): HealthContextValue {
  const ctx = useContext(HealthContext);
  if (!ctx) throw new Error("useHealth must be used inside BackendHealthProvider");
  return ctx;
}
