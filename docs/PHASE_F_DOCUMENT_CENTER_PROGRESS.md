# Phase F — Document Center Progress

## Scope implemented on the feature branch

- Authenticated inline PDF/image preview; no public object URLs or persistent public links.
- Local PDF text extraction via Poppler, image OCR and scanned-PDF OCR via Tesseract.
- Extraction metadata, status, page count and bounded extracted text persisted on each file version.
- Owner-scoped search over filenames and extracted text.
- Heuristic drawing-text analysis for drawing labels, scale strings, room labels and dimension candidates.
- Logical document groups, numbered versions, version listing and restore by creating a new latest version.
- Existing file size and per-account quota checks, storage abstraction, deletion queue and audit trail retained.
- Bilingual UI for preview, extraction/OCR, drawing review, search and version history.

## Safety and processing bounds

- Existing upload ceiling: 20 MiB/file and 200 MiB/account.
- PDF processing ceiling: 200 pages; OCR renders at most 20 pages at 120 DPI.
- Image OCR rejects images above 40 million pixels.
- External processing is not used; Poppler/Tesseract execute locally in the API container.
- Processing commands have bounded timeouts and use generated temporary paths.
- Extracted dimensions are candidates, not measurements; no CAD/BIM geometry is interpreted.

## Acceptance status

Implementation has been committed to the Phase F feature branch. Automated acceptance is pending the exact-head CI run and any resulting corrections. Live S3-compatible storage, production OCR behavior and staging credentials are not available in this task and are not represented as tested.


## Exact-head automated verification

- Backend: 211 tests passed; three non-blocking warnings.
- Ruff and mypy passed.
- Alembic upgrade, downgrade and re-upgrade passed.
- Docker image build passed with Poppler and Tesseract installed.
- Frontend typecheck, production build, security-header checks and Pages proxy tests passed.
- Playwright browser E2E: 17 tests passed, including preview, extraction/OCR, search, drawing review and version restore.
- Dependency audit passed.
- API tests use fake users and in-memory object storage; document extraction/OCR adapters are deterministic test doubles. These checks do not claim real S3 staging or OCR accuracy on production drawings.
