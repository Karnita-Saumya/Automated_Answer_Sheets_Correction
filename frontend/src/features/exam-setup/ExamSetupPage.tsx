import { NotebookPen } from "lucide-react";

import { EmptyState } from "@/components/EmptyState";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";

// Empty state until this section is built; never shows fabricated data.
export function ExamSetupPage() {
  return (
    <>
      <PageHeader title="Exam Setup" description="Create an exam and define its questions and marks." />
      <EmptyState
        icon={NotebookPen}
        title="No exams yet"
        description="Exams group question papers, model answers, rubrics and student answer sheets."
      >
        <Badge variant="outline">Coming in Phase 4</Badge>
      </EmptyState>
    </>
  );
}
