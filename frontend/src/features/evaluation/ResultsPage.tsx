import { ClipboardCheck } from "lucide-react";

import { EmptyState } from "@/components/EmptyState";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";

// Empty state until this section is built; never shows fabricated data.
export function ResultsPage() {
  return (
    <>
      <PageHeader
        title="Evaluation Results"
        description="Question-wise marks with evidence from the student's answer and review flags."
      />
      <EmptyState
        icon={ClipboardCheck}
        title="No evaluated answer sheets"
        description="Results appear after answers are segmented and graded against an approved rubric."
      >
        <Badge variant="outline">Coming in Phase 5</Badge>
      </EmptyState>
    </>
  );
}
