import { SlidersHorizontal } from "lucide-react";

import { EmptyState } from "@/components/EmptyState";
import { PageHeader } from "@/components/PageHeader";
import { Badge } from "@/components/ui/badge";

// Empty state until this section is built; never shows fabricated data.
export function PreprocessingPage() {
  return (
    <>
      <PageHeader
        title="Image Preprocessing"
        description="Generate and compare OpenCV variants (grayscale, CLAHE, denoise, deskew…)."
      />
      <EmptyState
        icon={SlidersHorizontal}
        title="No pages to preprocess"
        description="Upload an answer sheet first. Each page is processed independently in the background."
      >
        <Badge variant="outline">Coming in Phase 1</Badge>
      </EmptyState>
    </>
  );
}
