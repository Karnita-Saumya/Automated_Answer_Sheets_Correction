import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import App from "@/App";
import { NAV_ITEMS } from "@/app/navigation";

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const READY = {
  status: "ready",
  checks: {
    database: { status: "ok", latency_ms: 1.2, error: null },
    redis: { status: "ok", latency_ms: 0.4, error: null },
  },
  gemini_configured: false,
};

function renderAt(path = "/") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

describe("App shell", () => {
  it("renders every sidebar section", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(200, READY)));
    renderAt();
    const nav = screen.getByRole("navigation", { name: "Main" });
    for (const item of NAV_ITEMS) {
      expect(within(nav).getByRole("link", { name: item.label })).toBeInTheDocument();
    }
    expect(NAV_ITEMS.map((i) => i.label)).toEqual([
      "Overview",
      "Exam Setup",
      "Document Upload",
      "Image Preprocessing",
      "OCR Model Lab",
      "Rubric Management",
      "Evaluation Results",
    ]);
    await screen.findByText("Backend ready");
  });

  it("shows an empty state for sections not built yet", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(200, READY)));
    renderAt("/ocr-lab");
    expect(screen.getByRole("heading", { name: "OCR Model Lab" })).toBeInTheDocument();
    expect(screen.getByText("No experiments yet")).toBeInTheDocument();
    await screen.findByText("Backend ready");
  });
});

describe("Backend health indicator", () => {
  it("shows ready and per-dependency latency", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(200, READY));
    vi.stubGlobal("fetch", fetchMock);
    renderAt();
    expect(await screen.findByTestId("health-label")).toHaveTextContent(/Backend ready|Checking/);
    await screen.findByText("Backend ready");
    expect(fetchMock).toHaveBeenCalledWith("/health/ready", expect.anything());
    expect(screen.getByText("1.2 ms")).toBeInTheDocument();
    expect(screen.getByText("not configured")).toBeInTheDocument();
  });

  it("shows degraded and names the failing dependency on 503", async () => {
    const degraded = {
      ...READY,
      status: "not_ready",
      checks: { ...READY.checks, redis: { status: "error", latency_ms: null, error: "ConnectionError" } },
    };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(503, degraded)));
    renderAt();
    await screen.findByText("Backend degraded");
    expect(screen.getByText("Down: redis")).toBeInTheDocument();
  });

  it("shows unreachable when the API does not respond", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    renderAt();
    await screen.findByText("Backend unreachable");
  });
});
