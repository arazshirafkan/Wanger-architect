# Phase 3 — Calculation Engine Progress

Status: calculation-engine implementation is present on Draft PR #6 and inherited by the downstream stacked branches. It is not merged or operationally accepted. This is a preliminary geometric/quantity engine, not a code-compliance system or certified engineering approval.

## Implemented

- Pure Python calculation engine; no database, network, Telegram, web framework or localized strings in the calculation core.
- Explicit SI normalization and conversion helpers for length, area and volume units.
- Persian and Arabic-Indic digit parsing; ambiguous slash notation, booleans and non-finite numbers are rejected.
- Area: rectangle, triangle (base/height and Heron), circle and simple polygon (shoelace, proper edge-crossing and degeneracy checks).
- Volume: rectangular prism and cylinder, with cubic metres and litres.
- Scale conversion for explicit 1:N ratios and drawing-to-real/real-to-drawing directions.
- Preliminary stair geometry, riser/tread counts, horizontal run, pitch and Blondel relationship.
- Ramp slope, ratio, angle and sloped length; horizontal run is explicitly distinguished from sloped length.
- Room area, perimeter, explicit gross-up factor and space-program totals.
- Wall net area after explicit opening deductions.
- Flooring waste allowance and package-count ceiling.
- Paint surface area, openings, coats, coverage, waste and container-count ceiling.
- Authenticated API endpoint: POST /api/v1/calculations/{tool}, with per-user Redis rate limiting and fail-closed behavior.
- Structured results: normalized inputs, outputs, formulas, steps, assumptions, warnings, engine version, precision metadata and preliminary disclaimer.

## Limitations and risks

- Stair/ramp warnings are preliminary heuristics, not regulatory checks.
- Polygon checks reject proper crossings, non-adjacent touches/collinear contacts and degenerate area. They are still not a substitute for a dedicated computational geometry library in safety-critical workflows.
- Scale ratios are numeric denominators; imperial architectural notation and mixed-unit dimensions are not supported.
- The API uses the existing central Wanger bearer session. Telegram Bot conversational calculator flows are not included. Shared frontend calculator screens were added in the later Phase 4 work; real-device visual acceptance remains outstanding.
- Manual Persian UI rendering and real-device visual acceptance remain outstanding despite the shared frontend implementation.
- Quantity estimates depend on user-supplied coverage/waste assumptions and do not replace supplier specifications or professional review.

## Verification

CI run 50820885637 on commit d59aa77c61603da1e425b9cbfb7cac2cae28d232 passed Ruff, mypy, Alembic upgrade against PostgreSQL 16, Docker build and 87 pytest tests (one upstream Starlette/httpx deprecation warning). Dependency audit run 50820885643 passed. Tests cover hand-checked normal cases, invalid and boundary cases, unit equivalence, Persian/Arabic-Indic parsing, polygon edge intersection/touching, package/container rounding and authentication gating.

## Phase gate

Do not merge or proceed to Phase 4 until CI is green, calculation formulas and edge cases receive source review, and the product owner approves the Phase 3 acceptance report. No production deployment is authorized.
