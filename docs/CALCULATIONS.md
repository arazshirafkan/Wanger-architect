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
