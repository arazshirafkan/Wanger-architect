# Calculation Engine — Scope and Acceptance Specification

Status: implemented in the Phase 3 calculation module. This document remains the scope and acceptance specification; implementation progress and limitations are tracked in `docs/PHASE_3_PROGRESS.md`.

The authoritative requirements are in `docs/PRODUCT_BRIEF.md`. This document elaborates the calculation module for implementation planning. It does not certify regulatory compliance.

## Principles
- Deterministic, pure Python functions: no database, network, global mutable state, Telegram, or translated UI strings in the calculation core.
- SI units by default; explicit and validated unit conversion.
- Reject non-finite, ambiguous, physically invalid, or out-of-range inputs. Never silently guess a unit or interpretation.
- Preserve internal precision; round only for presentation or purchasing quantities, and expose unrounded values where useful.
- Results include normalized inputs, formula identifier/explanation, calculation steps, units, assumptions, warnings, and preliminary-estimate disclaimer where applicable.
- Engineering/building-code checks are preliminary unless a named, versioned rule profile has been reviewed against an identified authoritative source. Never claim code compliance without verification.
- API, bot, and frontend share the same calculation service. Frontend must not reimplement formulas.

## Approved initial tools

### Area
- Rectangle: A = width × height.
- Triangle: A = ½ × base × height; Heron's formula when three valid side lengths are supplied.
- Circle: A = π × radius².
- Simple polygon: shoelace formula; reject self-intersecting or degenerate polygons.

### Volume
- Rectangular prism: V = length × width × height.
- Cylinder: V = π × radius² × height.
- Support cubic metres and litres with explicit conversion.

### Scale converter
- Drawing-to-real and real-to-drawing measurements.
- Common metric architectural scales and custom 1:N ratios.
- Imperial architectural scales only when explicitly supported and unambiguous.
- Validate positive finite dimensions; do not round before conversion.

### Stair
- Inputs include total rise and target/allowed riser/tread geometry.
- Calculate feasible riser count, actual riser height, tread count, total horizontal run, pitch, and Blondel relationship where applicable.
- State assumptions and warnings. Do not claim code compliance.

### Ramp
- Calculate slope percentage, ratio, angle, horizontal run, and sloped length from explicitly supplied dimensions.
- Distinguish horizontal run from sloped surface length.
- Report preliminary geometric warnings only.

### Room planner
- Room dimensions, area, perimeter, and simple space-program totals.
- Gross-up factor must be explicit and user-adjustable; never silently apply it.

### Wall
- Gross wall surface area less explicitly supplied door/window openings.
- Validate that deductions do not exceed gross area.

### Flooring
- Net area, explicit waste allowance, estimated required area, and package count when package coverage is supplied.
- Round purchased package count upward; show unrounded quantity and assumptions.

### Paint
- Wall and ceiling surface area, opening deductions where supplied, number of coats, coverage rate, waste allowance, litres and container count where container size is supplied.
- Distinguish theoretical paint volume from purchasable container quantities.

## Input and unit handling
- Accept SI units by default and supported explicit conversions for mm, cm, m, inches, feet, area, and volume.
- Accept Persian and Arabic-Indic digits and Persian decimal separator at the input boundary.
- Reject ambiguous values such as `2/5` rather than guessing decimal, fraction, or ratio meaning.
- Normalize parsed values before invoking pure calculation functions.
- Validate positivity/non-negativity per field, finite numbers, sensible bounds, polygon geometry, and consistent dimensions.
- Keep locale formatting outside the calculation core.

## Result contract
A calculation result should be serializable and contain, as appropriate:
- calculation/tool identifier and version;
- normalized inputs with units;
- outputs with numeric values and units;
- formula identifiers and human-readable descriptions;
- ordered calculation steps;
- assumptions;
- warnings and validation messages;
- precision/rounding metadata;
- preliminary-estimate or unreviewed-rule-profile disclaimer.

## Testing and acceptance
For each calculation, cover:
- normal cases with independently hand-checked expected values;
- boundaries and degenerate inputs;
- invalid, non-finite, negative, and inconsistent values;
- unit-conversion equivalence;
- Persian and Arabic-Indic digit parsing;
- ambiguous-input rejection;
- rounding and package/container ceiling behavior;
- polygon self-intersection and degeneracy;
- property/invariant tests where meaningful;
- deterministic repeatability and import tests proving the engine has no I/O dependencies.

The Phase 3 implementation includes automated normal, boundary, invalid-input, unit-equivalence, locale-number, geometry and rounding tests. The recorded Phase 3 CI evidence is in `docs/PHASE_3_PROGRESS.md`. The engine is a preliminary geometric/quantity tool, not a code-compliance system or certified engineering approval.


## Phase C extension — expanded architect toolset

Phase C retains the original 13 calculation identifiers and adds four independently testable tools, bringing the shared catalog to 17:

- `unit.converter`: explicit length (`m`, `cm`, `mm`, `ft`, `in`), area (`m2`, `cm2`, `mm2`, `ft2`) and volume (`m3`, `l`, `ft3`) conversion through SI base units. Zero is allowed; negative and incompatible units are rejected.
- `roof.geometry`: symmetric two-plane gable roof pitch, rafter length and roof surface area. Inputs are total span, ridge rise above eaves and building length. Overhangs, hips, valleys, dormers, openings, loading and structural design are excluded.
- `concrete.quantity`: slab volume, explicit waste allowance and optional delivery-load ceiling from truck capacity. Area is m2 and thickness uses the selected length unit. It does not infer concrete mix proportions, strength, reinforcement or structural design.
- `site.metrics`: arithmetic site coverage, floor-area ratio (gross floor area / plot area) and open site area. All inputs are m2. Jurisdiction-specific planning definitions and exclusions are not applied.

### Phase C formula and unit audit

The original 13 identifiers were reviewed against the formulas and input contracts above. The review also corrected two numerical/units issues:

- Stair default target riser and tread values now represent 170 mm and 280 mm regardless of the selected length unit. The frontend converts untouched defaults when the unit selector changes.
- Polygon calculations now translate coordinates to a local origin before intersection and shoelace operations, preserve the original normalized coordinates in the result, and use scale-relative tolerances. This avoids avoidable cancellation for small polygons at large coordinate offsets.

All length-based tools normalize dimensions to metres. Area inputs for wall openings, space-program entries, flooring, paint, concrete slab area and site metrics remain explicitly m2; the engine does not guess their units. Flooring and paint quantities are purchasing estimates based on user-supplied coverage/waste, not supplier guarantees.

### Saved calculations and report export

- `POST /api/v1/calculations/history` recalculates server-side and stores a snapshot. Client-submitted result values are never trusted.
- Each record stores owner, optional active owned project, title, tool identifier, engine version, normalized inputs, full result and creation time.
- `GET /api/v1/calculations/history` is owner-scoped and paginated (1–50 rows); optional project filtering does not reveal other owners' records.
- `GET /api/v1/calculations/history/{id}` and `DELETE /api/v1/calculations/history/{id}` enforce owner scoping. Save/delete actions create minimal audit events; raw inputs and results are not copied into audit metadata.
- Records are deleted with the user account; deleting a project sets the optional project reference to null, retaining the user's calculation history.
- The bilingual browser report supports the browser's native Print → Save as PDF flow. The report includes title, date, inputs, outputs, formulas, steps, assumptions, warnings and disclaimer. PDF bytes are generated by the user's browser print subsystem, not by a server-side PDF renderer.

The report remains a preliminary design/quantity aid, not a substitute for professional review or local building/planning regulation checks.