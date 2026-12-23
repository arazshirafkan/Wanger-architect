# Phase F — Document Center Acceptance

## Automated acceptance

- [x] Migration 0014 upgrades from 0013_project_management_plus; migration code backfills owned legacy files into independent document groups.
- [x] Migration downgrade and re-upgrade preserve schema consistency.
- [x] PDF/image previews require ownership and return inline private/no-store responses.
- [x] Extracted text, page count, OCR status and processing metadata persist on the correct owner-scoped file version.
- [x] Search matches filename and extracted text but never returns another owner's files.
- [x] OCR and PDF processing enforce the configured byte, page, image-pixel and command-timeout bounds.
- [x] Drawing analysis returns scale/dimension/room-label candidates and includes explicit limitations.
- [x] New versions are numbered monotonically; restoring an old version creates a new version rather than rewriting history.
- [x] Version uploads retain file signature checks, project archive checks, account quota and audit events.
- [x] Existing deletion lifecycle, account deletion and project document listing remain green.
- [x] Ruff, mypy, full backend tests, frontend typecheck/build, Playwright, Docker image build and migration downgrade/re-upgrade pass.

## Simulated acceptance

- [x] Fake user identities and in-memory object storage exercise upload, preview, extraction, search and version workflows.
- [x] Cross-owner preview/search/version access is rejected or returns an empty result.
- [x] Fake OCR/PDF processing fixtures verify predictable text, drawing-analysis output and version restore; foreign-owner version listing is denied.
- [x] Browser E2E verifies core preview/extract/search/drawing-review/version-restore interactions; bilingual copy is implemented in the UI.

## Operational/manual gates not claimed

- [ ] Verify OCR language packs and quality against representative Persian/English scans in staging.
- [ ] Verify Poppler/Tesseract resource usage on representative large PDFs.
- [ ] Verify S3-compatible storage preview/download/version/deletion behavior with real provider credentials.
- [ ] Verify backups include metadata and that object restoration matches database versions.
- [ ] Conduct manual accessibility review and production threat review.

## Explicit limitations

- Heuristic text/OCR review only. No CAD vector parsing, DWG/DXF/IFC/Revit support, scale calibration, geometry extraction, dimension verification or structural design.
- No malware scanning or quarantine.
- No external OCR SaaS or AI vision provider is called by this phase.
- Simulated tests are not live-provider acceptance or production certification.
