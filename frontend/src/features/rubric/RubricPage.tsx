import { ListChecks } from "lucide-react";

import { EmptyState } from "@/components/EmptyState";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";

// Empty state until this section is built; never shows fabricated data.
export function RubricPage() {
  return (
    <>
      <PageHeader
        title="Rubric Management"
        description="Draft a rubric from the question paper and model answer, edit it, then approve it."
      />
      <EmptyState
        icon={ListChecks}
        title="No rubrics yet"
        description="Only an approved rubric version can be used for grading. Every version is kept."
      >
        <Badge variant="outline">Coming in Phase 4</Badge>
      </EmptyState>
    </>
  );
}
