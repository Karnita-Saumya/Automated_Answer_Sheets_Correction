import { CheckCircle2, CircleAlert, Loader2, Play, XCircle } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useHealth } from "@/hooks/BackendHealthContext";
import { ApiError, jobsApi } from "@/services/api";
import type { Job } from "@/types/api";

const PIPELINE = [
  "Exam & reference documents",
  "Rubric draft → edit → approve",
  "Answer-sheet upload & page extraction",
  "OpenCV preprocessing variants",
  "Gemini OCR model comparison",
  "Question-wise answer segmentation",
  "Rubric-based grading with evidence",
  "Validation & manual review",
];

function DependencyList() {
  const { state } = useHealth();
  if (state.kind === "checking") {
    return <p className="text-muted-foreground text-sm">Checking…</p>;
  }
  if (state.kind === "unreachable") {
    return (
      <p className="text-destructive text-sm">
        The API is not responding. Is the <code>api</code> container running?
      </p>
    );
  }
  return (
    <ul className="space-y-2 text-sm">
      {Object.entries(state.data.checks).map(([name, check]) => (
        <li key={name} className="flex items-center justify-between">
          <span className="flex items-center gap-2 capitalize">
            {check.status === "ok" ? (
              <CheckCircle2 className="text-success size-4" />
            ) : (
              <XCircle className="text-destructive size-4" />
            )}
            {name}
          </span>
          <span className="text-muted-foreground tabular-nums">
            {check.status === "ok" ? `${check.latency_ms} ms` : check.error}
          </span>
        </li>
      ))}
      <li className="flex items-center justify-between">
        <span className="flex items-center gap-2">
          {state.data.gemini_configured ? (
            <CheckCircle2 className="text-success size-4" />
          ) : (
            <CircleAlert className="text-warning size-4" />
          )}
          Gemini API key
        </span>
        <span className="text-muted-foreground">
          {state.data.gemini_configured ? "configured (backend only)" : "not configured"}
        </span>
      </li>
    </ul>
  );
}

const TERMINAL = new Set<Job["status"]>(["succeeded", "failed"]);

function WorkerCheck() {
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const timer = useRef<number | null>(null);

  useEffect(() => () => {
    if (timer.current) window.clearTimeout(timer.current);
  }, []);

  const poll = (id: string) => {
    timer.current = window.setTimeout(async () => {
      try {
        const next = await jobsApi.get(id);
        setJob(next);
        if (TERMINAL.has(next.status)) setBusy(false);
        else poll(id);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Polling failed");
        setBusy(false);
      }
    }, 750);
  };

  const run = async () => {
    setBusy(true);
    setError(null);
    setJob(null);
    try {
      const created = await jobsApi.createTestJob();
      setJob(created);
      poll(created.id);
    } catch (err) {
      setError(err instanceof ApiError ? `${err.message} (${err.code})` : "Request failed");
      setBusy(false);
    }
  };

  return (
    <div className="space-y-3 text-sm">
      <Button size="sm" variant="outline" onClick={run} disabled={busy}>
        {busy ? <Loader2 className="animate-spin" /> : <Play />}
        Run worker round-trip test
      </Button>
      {job && (
        <div className="flex flex-wrap items-center gap-2" data-testid="test-job-status">
          <Badge
            variant={job.status === "succeeded" ? "success" : job.status === "failed" ? "destructive" : "secondary"}
          >
            {job.status}
          </Badge>
          <span className="text-muted-foreground">
            attempt {job.attempt_count}/{job.max_attempts}
            {job.status === "succeeded" && typeof job.result_json?.worker === "string"
              ? ` · handled by ${job.result_json.worker}`
              : ""}
          </span>
          {job.error_message && <span className="text-destructive">{job.error_message}</span>}
        </div>
      )}
      {error && <p className="text-destructive">{error}</p>}
    </div>
  );
}

export function OverviewPage() {
  return (
    <>
      <PageHeader
        title="Overview"
        description="Experiment with handwritten Hindi/English OCR, rubrics and evidence-based grading."
      />
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>System status</CardTitle>
            <CardDescription>Backend readiness, refreshed every 15 seconds.</CardDescription>
          </CardHeader>
          <CardContent>
            <DependencyList />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Background worker</CardTitle>
            <CardDescription>
              Enqueues a test task: API → Redis → Celery worker → PostgreSQL job record.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <WorkerCheck />
          </CardContent>
        </Card>
        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle>Pipeline</CardTitle>
            <CardDescription>
              Each stage persists its results and is built in its own phase.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ol className="grid gap-2 text-sm sm:grid-cols-2">
              {PIPELINE.map((step, i) => (
                <li key={step} className="flex items-center gap-3">
                  <span className="bg-muted text-muted-foreground flex size-6 shrink-0 items-center justify-center rounded-full text-xs tabular-nums">
                    {i + 1}
                  </span>
                  {step}
                </li>
              ))}
            </ol>
          </CardContent>
        </Card>
      </div>
    </>
  );
}
