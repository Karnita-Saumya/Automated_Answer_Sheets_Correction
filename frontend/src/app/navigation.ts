import {
  ClipboardCheck,
  FileUp,
  FlaskConical,
  LayoutDashboard,
  ListChecks,
  NotebookPen,
  SlidersHorizontal,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  path: string;
  label: string;
  icon: LucideIcon;
}

/** Sidebar sections, in workflow order (spec §10). */
export const NAV_ITEMS: NavItem[] = [
  { path: "/", label: "Overview", icon: LayoutDashboard },
  { path: "/exam-setup", label: "Exam Setup", icon: NotebookPen },
  { path: "/upload", label: "Document Upload", icon: FileUp },
  { path: "/preprocessing", label: "Image Preprocessing", icon: SlidersHorizontal },
  { path: "/ocr-lab", label: "OCR Model Lab", icon: FlaskConical },
  { path: "/rubric", label: "Rubric Management", icon: ListChecks },
  { path: "/results", label: "Evaluation Results", icon: ClipboardCheck },
];
