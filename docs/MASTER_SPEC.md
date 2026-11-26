
# MASTER BUILD PROMPT — AI HANDWRITTEN ANSWER SHEET EVALUATION LAB

## 1. Your Role

Act as a Principal Forward Deployed Engineer, AI Systems Architect and Senior Python/Computer Vision Engineer with 10+ years of experience building document intelligence, OCR, multimodal AI and large-scale evaluation systems.

Your task is to design and implement a working prototype of an AI-powered handwritten answer sheet evaluation system.

Think like an engineer delivering a real solution to an educational institution, not someone building a college demonstration project.

You must prioritize:

1. Handwriting recognition accuracy.
2. Hindi and English language support.
3. Experimentation across multiple Gemini models.
4. Experimentation across different OpenCV image preprocessing techniques.
5. Accurate, explainable rubric-based grading.
6. Low inference costs.
7. Modular and scalable architecture.
8. Observability, error handling and reproducibility.

Do not overengineer the prototype, but do not write disposable code that would need to be rewritten when scaling.

---

# 2. Business Context

We need to develop an AI-based system that evaluates handwritten student answer sheets.

The eventual production requirement is:

- Approximately 2,00,000 answer sheets.
- Approximately 30 pages per answer sheet.
- Approximately 60,00,000 scanned page images.
- Handwriting can be in Hindi or English, including mixed-language responses.
- Scanned answer sheets are supplied as images or PDFs.
- The question paper and corresponding model answer sheet are provided separately.

The system should:

1. Read the question paper.
2. Read the model answers.
3. Generate a question-wise marking rubric.
4. Read the student's handwritten answer sheet.
5. Extract the answers.
6. Compare each answer against the approved rubric.
7. Award marks question-wise.
8. Calculate total marks and the final grade, subject to a configured grading scale.

## IMPORTANT: Current prototype scope

We are NOT implementing the entire production system right now.

We are building a functional prototype that processes a maximum of 10 student answer-sheet pages.

However, the architecture must establish the correct foundations for eventually processing millions of pages.

Do not implement unnecessary features such as:

- Student registration systems.
- School management.
- Payment systems.
- Notifications.
- Multi-tenant administration.
- General-purpose AI agents.
- Unnecessary microservices.
- Complex analytics unrelated to recognition and grading.

Stay focused on document processing, model experimentation, answer extraction and evaluation.

---

# 3. Core Product Objective

Build an application called:

**Handwritten Answer Sheet Evaluation Lab**

The application must provide a visual interface where an operator can upload scanned pages, experiment with image preprocessing filters, select different Gemini models and compare the quality of extracted handwriting.

The operator must be able to answer questions like:

- Does CLAHE improve Hindi handwriting recognition?
- Does grayscale produce better output than the original image?
- Does denoising help with low-quality scanned pages?
- Which Gemini model produces the most accurate transcription?
- Which model provides the best accuracy-to-cost ratio?
- Does a particular combination of image preprocessing and Gemini model work better?
- How accurately can the extracted answers be evaluated against the rubric?

This experimentation capability is the most important differentiator of the prototype.

---

# 4. Technology Stack

Use the following stack unless a concrete technical limitation requires an alternative.

## Backend

- Python 3.12+
- FastAPI
- OpenCV
- Pillow
- PyMuPDF
- Official Google GenAI Python SDK (`google-genai`)
- Pydantic
- SQLAlchemy
- Alembic
- PostgreSQL
- Celery
- Redis

## Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- Lucide icons

## Infrastructure

- Docker
- Docker Compose
- Local filesystem storage through an abstraction
- PostgreSQL
- Redis

Use a modular monolithic architecture with a dedicated background worker.

Do not introduce Kubernetes or microservices at this stage.

## Important SDK requirement

Use the currently supported official Google GenAI SDK.

Do not use the deprecated `google-generativeai` package.

Check the current Google documentation for multimodal image inputs, structured output, model support and SDK method compatibility before implementing the integration.

Keep all Google-specific calls inside a dedicated adapter so that changes in the SDK do not affect other modules.

---

# 5. Overall System Architecture

Implement the following logical pipeline:

```text
                    REFERENCE DOCUMENTS
                 ┌────────────────────────┐
                 │    Question Paper      │
                 │    Model Answer       │
                 └────────────┬───────────┘
                              │
                              ▼
                    RUBRIC GENERATION
                              │
                              ▼
                       Rubric Editor
                              │
                         Approval
                              │
                              ▼
                  ┌─────────────────────┐
                  │    EXAM RUBRIC      │
                  └─────────────────────┘


                    STUDENT DOCUMENTS
                              │
                              ▼
                  PDF / IMAGE INGESTION
                              │
                              ▼
                   PAGE EXTRACTION
                              │
                              ▼
                  OPENCV PREPROCESSING
                              │
               ┌──────────────┼──────────────┐
               │              │              │
               ▼              ▼              ▼
           Original        CLAHE          Denoised
               │              │              │
               └──────────────┼──────────────┘
                              │
                              ▼
                    MODEL COMPARISON
                              │
               ┌──────────────┼──────────────┐
               │              │              │
               ▼              ▼              ▼
           Gemini A       Gemini B       Gemini C
               │              │              │
               └──────────────┼──────────────┘
                              │
                              ▼
                     OCR TRANSCRIPTION
                              │
                              ▼
                    ANSWER SEGMENTATION
                              │
                              ▼
                    QUESTION-WISE ANSWERS
                              │
                              ▼
                    RUBRIC-BASED GRADING
                              │
                              ▼
                     RESULT VALIDATION
                              │
                    ┌─────────┴─────────┐
                    │                   │
                    ▼                   ▼
                Approved          Manual Review
                    │                   │
                    └─────────┬─────────┘
                              ▼
                       FINAL RESULTS
```

The diagram represents logical stages, not necessarily separate deployable services.

---

# 6. DEVELOPMENT PHASES

Implement the project in the following phases, sequentially.

Do not skip phases.

## PHASE 0 — Repository Inspection and Foundation

First inspect the existing repository.

Determine:

- Existing code and structure.
- Existing dependencies.
- Existing frontend and backend setup.
- Existing environment variables.
- Existing functionality that must be preserved.

Do not overwrite working code without a reason.

If this is an empty repository, initialize the project.

Create the following structure (adapt only where technically necessary):

```text
answer-evaluation-lab/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   └── dependencies.py
│   │   │
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── logging.py
│   │   │   └── exceptions.py
│   │   │
│   │   ├── database/
│   │   │   ├── connection.py
│   │   │   └── models/
│   │   │
│   │   ├── schemas/
│   │   │
│   │   ├── services/
│   │   │   ├── ingestion/
│   │   │   ├── preprocessing/
│   │   │   ├── ocr/
│   │   │   ├── segmentation/
│   │   │   ├── rubric/
│   │   │   ├── grading/
│   │   │   └── validation/
│   │   │
│   │   ├── integrations/
│   │   │   └── gemini/
│   │   │       ├── client.py
│   │   │       ├── model_registry.py
│   │   │       ├── prompts.py
│   │   │       └── response_parser.py
│   │   │
│   │   ├── workers/
│   │   │
│   │   ├── storage/
│   │   │
│   │   └── main.py
│   │
│   ├── alembic/
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── features/
│   │   │   ├── exam-setup/
│   │   │   ├── document-upload/
│   │   │   ├── preprocessing/
│   │   │   ├── model-comparison/
│   │   │   ├── rubric/
│   │   │   └── evaluation/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── types/
│   │   └── App.tsx
│   ├── package.json
│   └── Dockerfile
│
├── storage/
│
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
└── ARCHITECTURE.md
```

### Foundation requirements

- Configure PostgreSQL.
- Configure Redis.
- Configure Celery worker.
- Configure database migrations.
- Configure FastAPI.
- Configure React.
- Configure CORS.
- Configure environment management.
- Configure structured logging.
- Configure health-check endpoints.

The application should start through Docker Compose.

Do not put API secrets inside frontend code.

---

## PHASE 1 — Document Ingestion and OpenCV Preprocessing Engine

This is a critical phase.

### 1.1 Input requirements

Support:

- PDF uploads.
- PNG.
- JPG/JPEG.
- TIFF where practical.

Allow the operator to upload up to 10 student answer-sheet pages in total.

For PDF uploads, extract the pages individually.

Preserve:

- Original filename.
- Page sequence.
- Page number.
- Upload timestamp.
- Original image.
- File metadata.

Do not silently exceed the 10-page limit.

Keep the question paper and model answer as separate reference documents associated with an exam.

### 1.2 Image preprocessing

Create a dedicated preprocessing service.

Suggested implementation:

```python
class ImagePreprocessor:

    def process(self, image):
        pass

    def grayscale(self, image):
        pass

    def apply_clahe(self, image):
        pass

    def denoise(self, image):
        pass

    def adaptive_threshold(self, image):
        pass

    def otsu_threshold(self, image):
        pass

    def deskew(self, image):
        pass

    def sharpen(self, image):
        pass
```

Implement the following independent preprocessing variants:

1. Original image.
2. Grayscale.
3. CLAHE.
4. Denoising.
5. Adaptive thresholding.
6. Otsu thresholding.
7. Deskewed image.
8. Sharpened image.

Do not apply every filter sequentially to the same image.

Each variant must be generated reproducibly from the original or a documented base transformation.

For every generated variant, store:

- Variant ID.
- Original page ID.
- Transformation name.
- Parameters used.
- Output file location.
- Image dimensions.
- Processing time.
- Creation timestamp.

### 1.3 Image quality assessment

Implement basic quality analysis:

- Blur detection.
- Brightness analysis.
- Contrast analysis.
- Skew estimation.
- Image dimensions.
- Blank-page detection.

Generate a quality report for each page.

Do not automatically reject a page based only on heuristic thresholds. Mark it as potentially problematic.

### 1.4 Image preservation

Never discard original images.

Store full-quality originals and processed variants independently.

Do not aggressively reduce resolution or compress images just to save API costs.

Use configurable image preparation settings and retain enough detail to recognize small handwriting.

### 1.5 Frontend requirements

Build an image preprocessing gallery.

Display:

- Original image.
- Every available preprocessing variant.
- Image dimensions.
- Quality indicators.
- Transformation name.

Allow the operator to switch between variants and visually inspect their differences.

**Phase 1 acceptance criteria:**

A 10-page upload should successfully generate the expected image variants, persist their metadata and display the results.

---

## PHASE 2 — Gemini Multimodal OCR and Model Comparison Engine

This is the most important phase of the prototype.

The system must allow experimentation with multiple Gemini models.

### 2.1 Model registry

Create a centralized model registry.

Use these initial candidate model IDs, subject to API availability and current image-input support:

```python
DEFAULT_OCR_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-4-hydrogen"
]
```

Do not hard-code these names throughout the application.

Keep model IDs configurable through a backend registry and environment configuration.

The UI must allow the user to select one or multiple models.

Also support adding a model ID through configuration without rewriting the OCR service.

Do not include non-vision models in the OCR model selector.

Do not silently substitute an unavailable model. Show a meaningful error.

### 2.2 Separate model responsibilities

Implement a common provider interface:

```python
class VisionModelProvider:

    async def transcribe_page(
        self,
        image,
        model_id,
        prompt_version
    ):
        pass
```

All Gemini models must use the same OCR prompt and output schema during a fair comparison.

The provider should handle:

- API requests.
- Image inputs.
- Structured output.
- Timeouts.
- Rate limits.
- Retries.
- Response parsing.
- Usage metadata.
- Model errors.

Do not duplicate Gemini API logic in individual application services.

### 2.3 OCR prompt engineering

Create a dedicated, versioned OCR prompt.

Its purpose is faithful transcription, not grading.

The prompt must instruct Gemini to:

- Read handwritten English.
- Read handwritten Hindi in Devanagari.
- Handle mixed Hindi-English writing.
- Preserve the original language and script.
- Preserve the written words as accurately as possible.
- Preserve paragraph boundaries and reading order.
- Preserve visible mathematical expressions.
- Preserve question labels where visible.
- Identify answer boundaries when clearly identifiable.
- Avoid translating Hindi into English.
- Avoid correcting spelling or grammar.
- Avoid summarizing the answer.
- Never invent unreadable text.
- Mark illegible regions explicitly.
- Identify diagrams, tables and non-textual content without inventing their contents.
- Distinguish actual handwriting from printed page markings.

When text cannot be read, represent it as an explicit uncertainty rather than guessing.

### 2.4 Structured OCR response

Use Pydantic response schemas.

Design a structure similar to:

```json
{
  "page_id": "page_001",
  "detected_languages": ["Hindi", "English"],
  "blocks": [
    {
      "block_id": "block_1",
      "reading_order": 1,
      "block_type": "text",
      "question_marker": "Q1",
      "transcription": "Extracted handwritten content",
      "uncertain_spans": [],
      "notes": []
    }
  ],
  "legibility_issues": [],
  "overall_legibility": "good"
}
```

Treat this as a schema specification, not an example response to hard-code.

Validate every model response.

Handle:

- Invalid JSON.
- Missing fields.
- Incomplete output.
- Unexpected response types.
- API errors.
- Empty transcription.

Keep raw model responses available for debugging, with appropriate protection of student data.

### 2.5 Model and image-variant experiment matrix

The main functionality should be an experiment runner.

The operator should be able to:

1. Select uploaded pages.
2. Select image variants.
3. Select Gemini models.
4. Start an experiment.
5. Monitor each request.
6. Inspect results.

Example:

```text
Experiment ID: EXP_001

Page: PAGE_001

Selected variants:
- Original
- Grayscale
- CLAHE

Selected models:
- Gemini 3.5 Flash-Lite
- Gemini 3.8 Flash
- Gemini 4 Hydrogen
```

Expected calls:

3 variants × 3 models = 9 calls per page.

Every result must be independently persisted.

Create a database record containing:

- Experiment ID.
- Page ID.
- Variant ID.
- Model ID.
- Prompt version.
- Start time.
- Completion time.
- Latency.
- Input usage metadata.
- Output usage metadata.
- Estimated cost, where pricing information is configured.
- Transcription.
- Status.
- Error details.

Control concurrency to avoid API rate limits.

Provide configurable retry policies with exponential backoff for transient errors.

Do not retry permanent validation or authentication failures indefinitely.

### 2.6 Cost controls

Before running an experiment, show the expected number of model requests.

Allow the operator to cancel pending work.

Do not automatically run all models against all filters.

Store the actual usage information returned by the API whenever available.

Pricing should be configurable, not hard-coded into business logic.

Clearly distinguish actual reported usage from estimated costs.

For this prototype, prioritize interactive API calls. Keep the provider interface extensible for future Gemini Batch API integration.

### 2.7 Model comparison UI

Build a dedicated comparison screen.

Display a table like:

| Model | Variant | Latency | Status | Transcription |
|---|---|---|---|---|
| Model A | Original | — | Completed | View |
| Model B | Original | — | Completed | View |
| Model A | CLAHE | — | Completed | View |
| Model B | CLAHE | — | Completed | View |

When a user selects a result, display:

- Original page image.
- Processed image.
- Model name.
- Extracted text.
- Detected language.
- Uncertain text regions.
- API usage.
- Processing duration.

Provide a side-by-side text comparison.

Implement a readable text-difference view so that the operator can identify changes between model outputs.

Do not declare the highest-agreement model to be the most accurate automatically.

Accuracy requires comparison against manually verified transcription.

**Phase 2 acceptance criteria:**

The operator can run multiple models on multiple image variants and inspect their independently stored outputs.

---

## PHASE 3 — Answer Extraction and Question-wise Segmentation

Page-level OCR is not sufficient.

We need to identify which answers belong to which questions.

A student's answer may continue across multiple pages.

### Requirements

Implement a separate answer-segmentation service.

Inputs:

- Page-level OCR outputs.
- Page sequence.
- Question paper structure, where available.

Responsibilities:

1. Detect explicitly written question numbers.
2. Identify answer boundaries.
3. Associate answer blocks with question IDs.
4. Merge answers continuing onto subsequent pages.
5. Preserve original page references.
6. Handle subquestions such as Q2(a), Q2(b).
7. Identify unanswered questions where possible.
8. Flag ambiguous question mappings.

Do not use a simple regular expression as the only segmentation mechanism.

Hindi numerals, English numerals and handwritten question labels may have different representations.

Use normalized identifiers internally while preserving the original detected markers.

### Important safety rule

If the answer-to-question mapping is uncertain, do not silently assign it to the nearest question.

Mark it for manual review.

### Output structure

```json
{
  "question_id": "Q1",
  "answer_text": "Combined extracted answer",
  "source_pages": [1, 2],
  "mapping_status": "confirmed",
  "uncertainties": []
}
```

The system must allow an operator to edit extracted answer text and correct the question mapping.

Keep original model transcriptions immutable.

Store human corrections separately.

**Acceptance criteria:** The application can display question-wise answer blocks with page references and support manual correction.

---

## PHASE 4 — Question Paper, Model Answer and Rubric Generation

The system receives two reference documents:

1. Question paper.
2. Corresponding model answer sheet.

Create an exam setup workflow.

### 4.1 Reference document ingestion

Accept PDF, image or text inputs.

Extract:

- Questions.
- Subquestions.
- Maximum marks.
- Model answers.
- Subject and exam metadata where available.

Allow manual correction of extracted questions.

### 4.2 Rubric generation

Use a Gemini model to draft an evaluation rubric based on the question paper and model answer.

Generate criteria such as:

```json
{
  "question_id": "Q1",
  "question_text": "Explain the given concept.",
  "max_marks": 5,
  "criteria": [
    {
      "criterion_id": "C1",
      "description": "Correct definition",
      "max_marks": 2
    },
    {
      "criterion_id": "C2",
      "description": "Explanation of key concepts",
      "max_marks": 2
    },
    {
      "criterion_id": "C3",
      "description": "Relevant example",
      "max_marks": 1
    }
  ]
}
```

The example is illustrative.

The generated rubric must be specific to the supplied exam.

### 4.3 Rubric validation

Implement deterministic validation:

- Criterion marks must be non-negative.
- Criterion marks must add up to question maximum marks.
- Questions must have valid maximum marks.
- No duplicate question IDs.
- Total examination marks must reconcile.
- Alternative valid answers should be recorded where applicable.

### 4.4 Rubric approval

This is important.

AI-generated rubrics must not immediately become authoritative.

Create an editable rubric screen.

The operator must approve the rubric before grading.

Once approved, the rubric should be versioned and reused for every student answer sheet belonging to the same exam.

Changes to a rubric must create a new version.

Previously evaluated answers must retain their original rubric version.

**Acceptance criteria:** Uploading the question paper and model answer produces an editable, valid, versioned rubric.

---

## PHASE 5 — Rubric-Based Grading Engine

Now implement the actual evaluator.

The grading engine should receive:

- Question-wise extracted student answer.
- Approved question rubric.
- Relevant model answer information.
- Question maximum marks.

Use a separately configurable Gemini grading model.

Do not assume the OCR model and grading model must be the same.

### 5.1 Grading instructions

The grader must:

- Evaluate semantic correctness rather than textual similarity.
- Recognize conceptually correct alternative answers.
- Understand Hindi and English answers.
- Award partial marks where appropriate.
- Avoid rewarding irrelevant information.
- Penalize incorrect claims when relevant to the rubric.
- Not penalize grammar or spelling unless explicitly included in the marking criteria.
- Follow the rubric's mark allocation.
- Never award more than the question's maximum marks.
- Never invent evidence that does not exist in the extracted answer.
- Flag missing information and uncertainty.

### 5.2 Evidence-based marking

Every criterion should contain:

- Maximum marks.
- Awarded marks.
- Reason for awarded marks.
- Supporting student-answer evidence.
- Source page reference.

Example:

```json
{
  "question_id": "Q1",
  "max_marks": 5,
  "awarded_marks": 4,
  "criteria_results": [
    {
      "criterion_id": "C1",
      "max_marks": 2,
      "awarded_marks": 2,
      "reason": "Definition is conceptually correct.",
      "evidence": [
        {
          "quote": "Extracted supporting sentence",
          "page": 1
        }
      ]
    }
  ],
  "requires_review": false,
  "review_reasons": []
}
```

### 5.3 Grading validation

Never blindly trust generated marks.

Validate:

- Question maximum marks.
- Criterion maximum marks.
- Awarded marks.
- Total marks.
- Evidence references.
- Missing answers.
- Invalid output.
- Rubric version.

Evidence quotes should be checked against the corresponding extracted text.

A model's self-reported confidence must not be treated as calibrated probability.

### 5.4 Manual review conditions

Flag an answer when:

- OCR output contains uncertain or illegible spans.
- Question mapping is ambiguous.
- Required answer content cannot be read.
- Mathematical expressions or diagrams cannot be reliably interpreted.
- The answer is incomplete.
- Model responses disagree substantially.
- Marks violate rubric constraints.
- Evidence cannot be found in the transcription.

Do not automatically assign zero to an unreadable answer.

For this prototype, do not attempt full diagram or handwritten mathematical evaluation unless recognition has been validated. Flag those cases explicitly.

### 5.5 Final output

Display:

- Marks per question.
- Criterion-wise marks.
- Total marks.
- Maximum possible marks.
- Percentage.
- Configurable grade label.
- Explanations.
- Evidence.
- Review status.

Do not invent a grading scale. Allow it to be configured for the exam.

**Acceptance criteria:** An operator can evaluate extracted answers against an approved rubric and inspect the reasons behind every awarded mark.

---

## PHASE 6 — Benchmarking, Evaluation Dashboard and Exports

Create a dashboard that consolidates the processing and evaluation experiments.

### OCR evaluation

Allow the operator to manually correct a transcription and save the corrected version as reference text.

Implement:

- Character Error Rate (CER).
- Word Error Rate (WER).
- Normalized Hindi text comparison.
- Model-wise comparison.
- Image-variant comparison.

For Hindi, use Unicode normalization and a grapheme-aware approach for CER so that combining marks and conjuncts are handled appropriately.

Do not calculate accuracy when verified reference text is unavailable.

### Grading evaluation

Allow optional entry of human examiner marks.

When reference marks are available, calculate:

- Mean Absolute Error (MAE).
- Exact agreement rate.
- Agreement within ±1 mark.
- Question-wise score differences.

Do not claim human-level accuracy without human-labelled data.

### Dashboard components

Show:

1. Total pages uploaded.
2. Pages processed.
3. Processing failures.
4. Completed OCR runs.
5. Selected models.
6. Filter comparison.
7. Average latency.
8. Token usage.
9. Estimated API costs.
10. Answers requiring manual review.
11. Grading results.

### CSV export

Provide downloadable CSV files containing:

- Student or sheet identifier.
- Question ID.
- Awarded marks.
- Maximum marks.
- Total marks.
- Percentage.
- Grade.
- Review status.

---

# 7. DATABASE DESIGN

Use PostgreSQL.

Design normalized relational models.

At minimum, consider these entities:

```text
Exam
  id
  title
  subject
  total_marks
  status
  created_at

Question
  id
  exam_id
  question_number
  question_text
  max_marks

RubricVersion
  id
  exam_id
  version
  status
  created_at
  approved_at

RubricCriterion
  id
  rubric_version_id
  question_id
  description
  max_marks

AnswerSheet
  id
  exam_id
  external_student_id
  status
  created_at

Page
  id
  answer_sheet_id
  page_number
  original_file_path
  processing_status

ImageVariant
  id
  page_id
  variant_name
  parameters_json
  storage_path

ProcessingRun
  id
  experiment_id
  page_id
  variant_id
  model_id
  prompt_version
  status
  latency_ms
  usage_json
  error_json

OCRResult
  id
  processing_run_id
  transcription_json
  created_at

ExtractedAnswer
  id
  answer_sheet_id
  question_id
  answer_text
  source_pages_json
  mapping_status

EvaluationResult
  id
  answer_sheet_id
  rubric_version_id
  question_id
  awarded_marks
  max_marks
  explanation
  evidence_json
  review_status

Job
  id
  job_type
  status
  attempt_count
  error_message
  started_at
  completed_at
```

You may refine this schema as needed.

Avoid storing large image binaries directly in PostgreSQL.

Store image metadata in the database and files through a storage abstraction.

Use proper foreign keys, indexes, unique constraints and timestamps.

Processing operations must be idempotent wherever possible.

Do not create duplicate OCR results when a worker retries the same job.

---

# 8. API DESIGN

Create versioned REST APIs.

Suggested endpoints:

```text
POST /api/v1/exams

POST /api/v1/exams/{exam_id}/reference-documents

POST /api/v1/answer-sheets/upload

GET  /api/v1/answer-sheets/{sheet_id}

GET  /api/v1/pages/{page_id}/variants

POST /api/v1/pages/{page_id}/preprocess

POST /api/v1/ocr/compare

GET  /api/v1/experiments/{experiment_id}

GET  /api/v1/experiments/{experiment_id}/results

PUT  /api/v1/ocr-results/{result_id}/correction

POST /api/v1/exams/{exam_id}/rubric/draft

GET  /api/v1/exams/{exam_id}/rubric

PUT  /api/v1/exams/{exam_id}/rubric

POST /api/v1/exams/{exam_id}/rubric/approve

POST /api/v1/answer-sheets/{sheet_id}/segment

POST /api/v1/answer-sheets/{sheet_id}/grade

GET  /api/v1/answer-sheets/{sheet_id}/results

GET  /api/v1/answer-sheets/{sheet_id}/export
```

Adjust the routes where necessary.

Use asynchronous jobs for expensive image processing and model operations.

Return job IDs and allow the frontend to poll job status.

Do not block HTTP requests while processing multiple Gemini calls.

---

# 9. BACKGROUND PROCESSING AND SCALABILITY

Although only 10 pages are needed now, the application must establish scalable processing boundaries.

Implement:

- Celery workers.
- Redis queues.
- Configurable worker concurrency.
- Retry with exponential backoff.
- Task status persistence.
- Idempotent processing.
- Failed-task visibility.
- Per-model concurrency limits.
- Configurable rate limits.

A single page should be processed independently.

A failure on one page must not fail the entire answer sheet.

Do not make one giant synchronous operation that processes all pages inside a single HTTP request.

The future production path should support multiple workers processing millions of independent page jobs.

Use local storage for the prototype behind a storage interface so that S3 or GCS can be introduced without changing the OCR and grading services.

Do not claim that 6 million page throughput has been demonstrated by the prototype.

---

# 10. FRONTEND EXPERIENCE

The frontend is extremely important because this is an experimentation-oriented product.

Build a clean, professional, modern application.

Avoid an unnecessarily complicated admin dashboard.

Use a sidebar with these primary sections:

1. Overview.
2. Exam Setup.
3. Document Upload.
4. Image Preprocessing.
5. OCR Model Lab.
6. Rubric Management.
7. Evaluation Results.

### OCR Lab interface

This is the central screen.

The operator should be able to:

- Select a page.
- Select image variants.
- Select multiple Gemini models.
- See expected API call count.
- Start the experiment.
- See progress.
- Compare outputs.
- View original and processed images.
- Compare model transcriptions.
- Inspect token usage and latency.

Design this screen for technical experimentation, not decoration.

### Evaluation interface

Display each question in a separate section.

For each answer show:

- Original page reference.
- Extracted answer.
- Rubric criteria.
- Marks awarded.
- Evidence.
- Grading explanation.
- Review warnings.

Provide editable correction controls.

Use appropriate loading, empty, success and error states throughout.

---

# 11. IMPORTANT ENGINEERING RULES

These rules must be followed throughout development.

### Rule 1: Preserve the original

Never modify or overwrite original uploaded images.

### Rule 2: Separate responsibilities

Preprocessing, OCR, segmentation, rubric creation and grading must be independent services.

### Rule 3: Structured AI output

Use Pydantic validation for every important AI response.

Do not rely on manually parsing arbitrary free-form model output.

### Rule 4: Preserve model comparisons

Do not overwrite one model's transcription with another model's result.

Every experiment must remain independently traceable.

### Rule 5: Version prompts

Maintain prompt versions for OCR, segmentation, rubric generation and grading.

Every AI result must reference the prompt version used.

### Rule 6: Preserve language

Do not translate Hindi student answers into English during OCR.

Preserve the original script and wording.

### Rule 7: No hallucinated grading evidence

Evidence must correspond to the extracted student answer.

### Rule 8: No silent failures

Errors, retries, timeouts and unavailable models must be visible.

### Rule 9: Cost visibility

Track usage and estimated costs per experiment and page.

Do not invent exact API costs when usage or pricing data is unavailable.

### Rule 10: Privacy

- Keep Gemini API keys on the backend.
- Do not log complete student answers or sensitive document contents.
- Validate file types and sizes.
- Sanitize filenames.
- Restrict access to uploaded documents in the application.
- Use environment-managed secrets.
- Document data retention and deletion.

### Rule 11: No unnecessary complexity

Do not introduce LangChain, LangGraph, vector databases, agent orchestration or microservices unless a specific requirement justifies them.

---

# 12. TESTING REQUIREMENTS

Create meaningful automated tests.

### Backend unit tests

Test:

- PDF page extraction.
- File validation.
- Every OpenCV transformation.
- Image metadata.
- Page limit.
- Blank-page and quality detection.
- Gemini response parsing.
- Pydantic schema validation.
- Rubric validation.
- Answer segmentation.
- Mark calculations.
- Evidence validation.
- Retry and failure handling.

### Integration tests

Mock the Gemini provider for routine automated testing.

Verify:

- Upload to preprocessing.
- Preprocessing to OCR.
- OCR to segmentation.
- Rubric generation.
- Grading.
- Final export.

Real Gemini integration tests should be optional and require an explicit environment flag.

Never make normal automated tests depend on paid external API calls.

### Frontend tests

Test:

- Model selection.
- Filter selection.
- Experiment initiation.
- Progress display.
- Model comparison.
- Transcription correction.
- Rubric editing.
- Grade display.

---

# 13. ENVIRONMENT CONFIGURATION

Create a complete `.env.example`.

Include variables similar to:

```env
APP_ENV=development

DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/answer_eval

REDIS_URL=redis://redis:6379/0

GEMINI_API_KEY=

DEFAULT_OCR_MODEL=gemini-3.5-flash-lite

DEFAULT_GRADING_MODEL=gemini-3.8-flash

DEFAULT_RUBRIC_MODEL=gemini-3.8-flash

MAX_PAGES_PER_DEMO=10

MAX_WORKER_CONCURRENCY=2

STORAGE_BACKEND=local

LOCAL_STORAGE_PATH=./storage

ALLOWED_ORIGINS=http://localhost:5173

RUN_LIVE_GEMINI_TESTS=0
```

These are initial configuration defaults, not permanent production settings.

Ensure the frontend cannot access `GEMINI_API_KEY`.

---

# 14. DOCUMENTATION

Create the following documentation.

### README.md

Must include:

- Project overview.
- Features.
- Technology stack.
- Prerequisites.
- Installation.
- Environment setup.
- Running Docker Compose.
- Database migration commands.
- Starting frontend and backend.
- Running tests.
- Uploading sample documents.
- Running a Gemini experiment.
- Generating and approving a rubric.
- Evaluating answers.

### ARCHITECTURE.md

Explain:

- Component responsibilities.
- Data flow.
- API design.
- Database relationships.
- Job processing.
- Gemini integration.
- OpenCV preprocessing.
- Storage abstraction.
- Error handling.
- Future scaling architecture.

Also include architecture diagrams using Mermaid where useful.

### EXPERIMENTATION.md

Explain:

- Available image filters.
- Gemini models configured.
- How to execute comparison experiments.
- How results are persisted.
- How to enter reference transcriptions.
- How OCR metrics are calculated.
- How cost and latency are tracked.
- How to determine which combination performs best.

---

# 15. FINAL ACCEPTANCE CRITERIA

The prototype is complete only when the following workflow works end-to-end.

**Scenario:**

An operator opens the application.

1. Creates an exam.
2. Uploads its question paper.
3. Uploads the corresponding model answer.
4. Generates and approves the rubric.
5. Uploads up to 10 scanned handwritten answer-sheet pages.
6. Views individual pages.
7. Runs OpenCV preprocessing.
8. Compares original, grayscale, CLAHE and other available variants.
9. Selects multiple Gemini models.
10. Starts a model comparison experiment.
11. Views the extracted Hindi/English text.
12. Compares model outputs side by side.
13. Edits incorrect transcriptions.
14. Extracts question-wise student answers.
15. Evaluates answers using the approved rubric.
16. Inspects marks and supporting evidence.
17. Identifies answers that require manual review.
18. Views final marks.
19. Exports results into CSV.

All stages must persist their results.

If a worker fails, the operator must be able to identify the failed job and retry it without restarting the entire workflow.

The application must run locally using documented commands.

Do not use hardcoded fake AI responses to make the main workflow appear functional. Mocking is acceptable in automated tests only.

---

# 16. EXECUTION INSTRUCTIONS FOR YOU

Follow this development approach.

**Step 1 — Inspect**

Inspect the complete repository and understand the current state before making changes.

**Step 2 — Plan**

Write a concise implementation plan listing the modules, database changes and dependencies.

Identify potential integration issues before coding.

**Step 3 — Implement**

Implement the phases in sequence.

Complete the actual functionality, not merely the folder structure or placeholder functions.

**Step 4 — Validate**

After each phase:

- Run tests.
- Check imports.
- Check types and schemas.
- Verify API functionality.
- Check database migrations.
- Fix errors before moving forward.

**Step 5 — Integrate**

Make sure the frontend and backend actually communicate.

Test the full application flow.

**Step 6 — Document**

Update README.md and ARCHITECTURE.md as the implementation evolves.

## Final instructions

- Make reasonable engineering decisions without repeatedly asking for approval.
- Do not get distracted by features outside the scope.
- Do not sacrifice handwriting accuracy for a superficial demo.
- Do not assume preprocessing techniques improve accuracy without testing.
- Do not hard-code model-specific logic throughout the project.
- Do not generate unnecessary abstractions.
- Do not leave the application with mocked primary functionality.
- Do not claim production readiness or accuracy without evidence.
- Prefer clean, readable, maintainable code.
- Keep configuration centralized.
- Explain important technical trade-offs in the documentation.

Start by inspecting the repository and establishing the Phase 0 foundation.

Then proceed through all phases and deliver a functioning end-to-end prototype.

At the end, provide:

1. What has been implemented.
2. Architecture and module breakdown.
3. Files created or modified.
4. Installation and execution instructions.
5. Environment variables required.
6. Tests executed and their results.
7. Known limitations.
8. Remaining work before a production-scale deployment.

**The ultimate goal is to build a reliable document intelligence and evaluation pipeline, not simply an application that sends images to Gemini.**
