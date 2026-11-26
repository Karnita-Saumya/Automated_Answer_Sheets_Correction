import { Compass } from "lucide-react";
import { Route, Routes } from "react-router-dom";

import { EmptyState } from "@/components/EmptyState";
import { AppShell } from "@/components/layout/AppShell";
import { DocumentUploadPage } from "@/features/document-upload/DocumentUploadPage";
import { ResultsPage } from "@/features/evaluation/ResultsPage";
import { ExamSetupPage } from "@/features/exam-setup/ExamSetupPage";
import { OcrLabPage } from "@/features/model-comparison/OcrLabPage";
import { OverviewPage } from "@/features/overview/OverviewPage";
import { PreprocessingPage } from "@/features/preprocessing/PreprocessingPage";
import { RubricPage } from "@/features/rubric/RubricPage";
import { BackendHealthProvider } from "@/hooks/BackendHealthContext";

export default function App() {
  return (
    <BackendHealthProvider>
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<OverviewPage />} />
          <Route path="exam-setup" element={<ExamSetupPage />} />
          <Route path="upload" element={<DocumentUploadPage />} />
          <Route path="preprocessing" element={<PreprocessingPage />} />
          <Route path="ocr-lab" element={<OcrLabPage />} />
          <Route path="rubric" element={<RubricPage />} />
          <Route path="results" element={<ResultsPage />} />
          <Route
            path="*"
            element={<EmptyState icon={Compass} title="Page not found" description="Use the sidebar to navigate." />}
          />
        </Route>
      </Routes>
    </BackendHealthProvider>
  );
}
