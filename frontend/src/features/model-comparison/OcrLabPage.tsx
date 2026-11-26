import { FlaskConical } from "lucide-react";

import { EmptyState } from "@/components/EmptyState";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";

// Empty state until this section is built; never shows fabricated data.
export function OcrLabPage() {
  return (
    <>
      <PageHeader
        title="OCR Model Lab"
        description="Run pages × image variants × Gemini models and compare transcriptions side by side."
      />
      <EmptyState
        icon={FlaskConical}
        title="No experiments yet"
        description="Experiments show the expected API call count before they start, then per-run latency, token usage and errors."
      >
        <Badge variant="outline">Coming in Phase 2</Badge>
      </EmptyState>
    </>
  );
}
