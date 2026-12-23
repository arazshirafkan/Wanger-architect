# Phase C — Architectural Tools and Calculation Workflow

## Status

**Code implementation and automated acceptance: COMPLETE.** Exact-head GitHub Actions passed on commit `ae38a207187872cd92f3d3d47c4d19cc0a319dcb`. Manual real-device/PDF review and live deployment remain unverified. This report distinguishes automated evidence from live deployment and professional/regulatory verification.

## Approved scope

The user-defined Phase C requires:
1. Audit the 13 original calculation tools.
2. Verify formula and unit correctness.
3. Display calculation results in Persian and English.
4. Save calculations.
5. Provide history and PDF output.
6. Add additional architect-facing tools.

The original 13 tools are retained. Four additional deterministic tools are added, making 17 total.

## 13-tool formula and unit audit

| Tool | Formula / method | Unit contract and review notes |
|---|---|---|
| Rectangle area | A = width × height | Width/height share explicit selected length unit; normalize to m; output m2. |
| Triangle area | A = 1/2 × base × perpendicular height; Heron when all three sides are supplied | Lengths share explicit selected unit; strict triangle inequality for Heron; output m2. |
| Circle area | A = πr² | Positive radius in selected length unit; output m2. |
| Polygon area | Shoelace formula | 3–500 ordered coordinate pairs, simple polygon only; rejects duplicate vertices, self-intersections, non-adjacent touches and degenerate area. Coordinates are normalized to metres. Numerical audit now translates to local origin and uses scale-relative tolerances. |
| Rectangular prism volume | V = lwh | Positive dimensions share selected length unit; output m3 and litres. |
| Cylinder volume | V = πr²h | Positive radius/height share selected length unit; output m3 and litres. |
| Scale converter | Drawing → real: multiply by N; real → drawing: divide by N | Explicit direction, ratio and source/output length units; no intermediate rounding. |
| Stair geometry | n = ceil(total rise / target riser); actual riser = rise/n; treads = n−1; run = treads × tread depth | All dimensions share selected length unit and normalize to metres. Fixed default bug: 170 mm target riser and 280 mm tread now remain physically identical across selected units. Blondel and 200 mm messages are preliminary heuristics, not code checks. |
| Ramp geometry | slope = rise/run × 100; length = √(rise² + run²) | Explicit horizontal run, not sloped length; dimensions share selected unit. |
| Room planner | area = length × width; perimeter = 2(l+w); program sum and remaining area | Dimensions share selected unit; optional space areas and output areas are m2; gross-up factor is explicit. |
| Wall area | net = width × height − opening deductions | Dimensions share selected unit; opening deductions are explicitly m2; deductions cannot exceed gross area. |
| Flooring quantity | required = net area × (1+waste%); packages = ceil(required/package coverage) | Area and package coverage are m2; waste 0–100%; package count rounds upward. |
| Paint quantity | litres = (wall + ceiling − openings) × coats / coverage × (1+waste%) | Surface areas are m2; openings are deducted from wall area only; coats must be a positive whole number; optional container count rounds upward. |

## Additional tools

- `unit.converter`: explicit length, area and volume conversion through SI base units; incompatible unit categories are rejected.
- `roof.geometry`: symmetric two-plane gable roof; half-span, rafter length, pitch and surface area. Excludes overhangs, hips, valleys, dormers, openings and structural loads.
- `concrete.quantity`: slab volume, explicit waste and optional truck-load estimate. Does not calculate mix design, strength, reinforcement or structural capacity.
- `site.metrics`: site coverage, FAR (gross floor area / plot area) and open site area. Arithmetic indicators only; local planning definitions are not implemented.

## Persistence and ownership

Migration `0011_calculation_history` creates `calculation_records`. The backend recalculates before saving and never trusts client-supplied result values. Each record stores owner, optional active owned project, title, engine version, normalized inputs, full result and timestamp. Reads/deletes filter by both record ID and authenticated owner ID. Account deletion cascades history; project deletion detaches the project reference. Save/delete audit events contain IDs and tool identifiers only, not calculation content.

## Bilingual UI and PDF

The shared frontend now includes Persian and English names, descriptions, field labels, output labels, formula descriptions, calculation steps, assumptions and warnings for the Phase C tools. The report includes title, date, inputs, outputs, formulas, steps, assumptions, warnings and disclaimer.

PDF export uses the browser's native Print → Save as PDF. This supports the current browser's Persian font and shaping stack without embedding a server-side font. It is not a server-generated PDF endpoint; users need a browser print dialog or equivalent platform support.

## Automated verification added

- Unit tests for unit conversion, roof geometry, concrete quantities, site indicators, invalid inputs, stair defaults across units, and polygon small/large coordinate offsets.
- PostgreSQL-backed API test for saving, listing, reading, deleting, audit events and cross-user isolation.
- Playwright test for roof calculation, saving, history listing, reopening and invoking browser print.
- Existing calculation API authentication and Redis fail-closed/rate-limit tests remain in place.
- Migration head advances from `0010_file_deletion` to `0011_calculation_history`.

**Exact-head test results: PASS** on `ae38a207187872cd92f3d3d47c4d19cc0a319dcb`:
- Backend: **186 passed, 3 existing framework/deprecation warnings**.
- Ruff: passed.
- mypy: passed.
- Alembic upgrade from an empty PostgreSQL database through `0011_calculation_history`: passed.
- Docker image build and container migration-head smoke test: passed.
- Frontend dependency audit: passed.
- TypeScript typecheck and Vite production build: passed.
- Security-header verification and Cloudflare Pages proxy tests: passed.
- Playwright Chromium E2E: **13 passed** (including save/history/PDF invocation and Persian site-metrics presentation).

Workflow evidence:
- CI: https://github.com/arazshirafkan/wanger-architect/actions/runs/51340622833
- Dependency audit: https://github.com/arazshirafkan/wanger-architect/actions/runs/51340622967

## Known limitations and non-goals

- No structural design, load calculation, reinforcement design, code compliance, accessibility certification or planning permission determination.
- Roof geometry only models a symmetric gable roof with two equal planar sides.
- Concrete tool estimates slab quantity only; no concrete mix design or structural specification.
- Site metrics use one explicit arithmetic FAR definition; local exclusions and planning definitions differ.
- No project picker is currently exposed in the calculator UI, although the save API supports an optional owned active project association.
- PDF is browser print-to-PDF, not a backend-generated downloadable file.
- The calculation catalog is currently exposed in the browser app. Native Telegram Bot conversational calculator flows are not added by this phase.
- Manual visual acceptance on real devices, especially Persian shaping/print behavior, remains required.

## Acceptance matrix

| Criterion | Status |
|---|---|
| 13 original tools audited and retained | Implemented; backend tests passed |
| Four extra architect tools | Implemented; backend tests passed |
| Unit/formula corrections | Implemented; backend tests passed |
| Persian/English result presentation | Implemented; Playwright coverage passed; manual review not done |
| Owner-scoped calculation persistence | Implemented; PostgreSQL API test passed |
| History list/detail/delete | Implemented; PostgreSQL API and browser tests passed |
| PDF output | Browser print-to-PDF flow implemented; print invocation test passed; actual printed PDF visual inspection not done |
| Live deployment/provider acceptance | Not performed |
| Regulatory/structural verification | Explicitly out of scope |

## Commands and execution evidence

The repository was changed through GitHub branch operations; no local checkout was used. Exact commands executed by the successful CI workflow:
- `uv run ruff check .`
- `uv run mypy src`
- `uv run alembic upgrade head` against a newly provisioned PostgreSQL service database
- `uv run pytest` — 186 passed, 3 warnings
- `docker build -t wanger-architect:ci .`
- `docker run --rm wanger-architect:ci ... alembic heads` — passed
- `npm ci --no-fund`, `npm audit --audit-level=high`, `npm run typecheck`, `npm run build`, `npm run verify:security-headers`, `npm run test:proxy`, and `npm run test:e2e` — 13 Playwright tests passed.

## Exit gate

**Code-slice exit gate: PASSED.** Items 1–3 were executed successfully on the tested code head; exact evidence is linked above. The Phase C implementation can be merged.

**Remaining pre-release/manual gate:**
1. Inspect Persian/English rendering on real desktop and narrow/mobile devices.
2. Generate and visually inspect an actual browser-saved PDF, including Persian font shaping and page breaks.
3. Complete deployed staging checks before enabling this feature in a public deployment.

A green CI does not imply live staging or professional/regulatory acceptance.
