import { FileUp } from "lucide-react";

import { EmptyState } from "@/components/EmptyState";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";

// Empty state until this section is built; never shows fabricated data.
export function DocumentUploadPage() {
  return (
    <>
      <PageHeader
        title="Document Upload"
        description="Upload scanned answer sheets (PDF or images, up to 10 pages in this prototype)."
      />
      <EmptyState
        icon={FileUp}
        title="No answer sheets uploaded"
        description="Uploaded originals are stored unchanged; every derived image is kept separately."
      >
        <Badge variant="outline">Coming in Phase 1</Badge>
      </EmptyState>
    </>
  );
}
