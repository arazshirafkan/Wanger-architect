"""Pure architectural calculations with no I/O or framework dependencies."""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from wanger_architect.calculations.units import (
    LENGTH_TO_METRES,
    non_negative,
    parse_number,
    positive,
    to_metres,
)

ENGINE_VERSION = "1.1.0"
DISCLAIMER = (
    "Preliminary geometric estimate only. Verify applicable regulations and "
    "project-specific requirements with a qualified professional."
)


def build_result(
    tool: str,
    inputs: dict[str, Any],
    outputs: dict[str, dict[str, Any]],
    formula: str,
    steps: list[str],
    assumptions: list[str] | None = None,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    for output in outputs.values():
        value = output.get("value")
        if isinstance(value, (int, float)):
            try:
                finite = math.isfinite(value)
            except OverflowError:
                finite = False
            if not finite:
                raise ValueError("Calculation result exceeds the supported numeric range")

    return {
        "tool": tool,
        "engine_version": ENGINE_VERSION,
        "inputs": inputs,
        "outputs": outputs,
        "formulas": [{"id": formula, "description": formula}],
        "steps": steps,
        "assumptions": assumptions or [],
        "warnings": warnings or [],
        "disclaimer": DISCLAIMER,
        "precision": {
            "internal": "full floating-point precision",
            "display_decimals": 3,
        },
    }


def length_unit(data: Mapping[str, Any]) -> str:
    unit = str(data.get("unit", "m"))
    if unit not in LENGTH_TO_METRES:
        raise ValueError(f"Unsupported length unit: {unit}")
    return unit


def rectangle(data: Mapping[str, Any]) -> dict[str, Any]:
    unit = length_unit(data)
    width = to_metres(data["width"], unit, field="width")
    height = to_metres(data["height"], unit, field="height")
    area = width * height
    return build_result(
        "area.rectangle",
        {"width_m": width, "height_m": height},
        {"area": {"value": area, "unit": "m2"}},
        "A = width × height",
        [f"A = {width} × {height}", f"A = {area} m2"],
    )


def triangle(data: Mapping[str, Any]) -> dict[str, Any]:
    unit = length_unit(data)
    if all(key in data for key in ("side_a", "side_b", "side_c")):
        a, b, c = (
            to_metres(data[key], unit, field=key)
            for key in ("side_a", "side_b", "side_c")
        )
        if a + b <= c or a + c <= b or b + c <= a:
            raise ValueError("Triangle side lengths violate the triangle inequality")
        semi_perimeter = (a + b + c) / 2
        area = math.sqrt(
            semi_perimeter
            * (semi_perimeter - a)
            * (semi_perimeter - b)
            * (semi_perimeter - c)
        )
        inputs = {"side_a_m": a, "side_b_m": b, "side_c_m": c}
        formula = "Heron: A = √(s(s-a)(s-b)(s-c))"
        steps = [f"s = {semi_perimeter}", f"A = {area} m2"]
    else:
        base = to_metres(data["base"], unit, field="base")
        height = to_metres(data["height"], unit, field="height")
        area = 0.5 * base * height
        inputs = {"base_m": base, "height_m": height}
        formula = "A = 1/2 × base × perpendicular height"
        steps = [f"A = 0.5 × {base} × {height}", f"A = {area} m2"]
    return build_result(
        "area.triangle",
        inputs,
        {"area": {"value": area, "unit": "m2"}},
        formula,
        steps,
    )


def circle(data: Mapping[str, Any]) -> dict[str, Any]:
    radius = to_metres(data["radius"], length_unit(data), field="radius")
    area = math.pi * radius**2
    return build_result(
        "area.circle",
        {"radius_m": radius},
        {"area": {"value": area, "unit": "m2"}},
        "A = π × r²",
        [f"A = π × {radius}²", f"A = {area} m2"],
    )


def orientation(
    a: tuple[float, float],
    b: tuple[float, float],
    c: tuple[float, float],
) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def on_segment(
    a: tuple[float, float],
    b: tuple[float, float],
    point: tuple[float, float],
    *,
    epsilon: float = 1e-12,
) -> bool:
    return (
        min(a[0], b[0]) - epsilon <= point[0] <= max(a[0], b[0]) + epsilon
        and min(a[1], b[1]) - epsilon <= point[1] <= max(a[1], b[1]) + epsilon
    )


def segments_intersect(
    a: tuple[float, float],
    b: tuple[float, float],
    c: tuple[float, float],
    d: tuple[float, float],
    *,
    epsilon: float = 1e-12,
    coordinate_epsilon: float = 1e-12,
) -> bool:
    values = (
        orientation(a, b, c),
        orientation(a, b, d),
        orientation(c, d, a),
        orientation(c, d, b),
    )
    first, second, third, fourth = values
    if (
        ((first > epsilon and second < -epsilon)
         or (first < -epsilon and second > epsilon))
        and ((third > epsilon and fourth < -epsilon)
             or (third < -epsilon and fourth > epsilon))
    ):
        return True
    return (
        (abs(first) <= epsilon and on_segment(a, b, c, epsilon=coordinate_epsilon))
        or (abs(second) <= epsilon and on_segment(a, b, d, epsilon=coordinate_epsilon))
        or (abs(third) <= epsilon and on_segment(c, d, a, epsilon=coordinate_epsilon))
        or (abs(fourth) <= epsilon and on_segment(c, d, b, epsilon=coordinate_epsilon))
    )


def polygon(data: Mapping[str, Any]) -> dict[str, Any]:
    unit = length_unit(data)
    raw_vertices = data["vertices"]
    if (
        not isinstance(raw_vertices, Sequence)
        or isinstance(raw_vertices, (str, bytes))
        or not 3 <= len(raw_vertices) <= 500
    ):
        raise ValueError("Polygon needs 3 to 500 coordinate pairs")

    vertices: list[tuple[float, float]] = []
    for index, pair in enumerate(raw_vertices):
        if not isinstance(pair, Sequence) or len(pair) != 2:
            raise ValueError(f"vertices[{index}] must contain x and y")
        x = parse_number(pair[0]) * LENGTH_TO_METRES[unit]
        y = parse_number(pair[1]) * LENGTH_TO_METRES[unit]
        vertices.append((x, y))

    if len(set(vertices)) != len(vertices):
        raise ValueError("Polygon contains duplicate vertices")

    # Preserve the actual normalized coordinates for the result, but translate
    # the geometry to the origin to avoid catastrophic cancellation at large offsets.
    normalized_vertices = vertices.copy()
    origin_x, origin_y = vertices[0]
    vertices = [(x - origin_x, y - origin_y) for x, y in vertices]

    count = len(vertices)
    span = max(
        max(x for x, _ in vertices) - min(x for x, _ in vertices),
        max(y for _, y in vertices) - min(y for _, y in vertices),
        1e-12,
    )
    epsilon = span * span * 1e-12
    coordinate_epsilon = span * 1e-12
    for first_index in range(count):
        for second_index in range(first_index + 1, count):
            if second_index in (first_index, (first_index + 1) % count):
                continue
            if first_index == (second_index + 1) % count:
                continue
            if segments_intersect(
                vertices[first_index],
                vertices[(first_index + 1) % count],
                vertices[second_index],
                vertices[(second_index + 1) % count],
                epsilon=epsilon,
                coordinate_epsilon=coordinate_epsilon,
            ):
                raise ValueError("Polygon must not self-intersect or touch non-adjacent edges")

    twice_area = sum(
        vertices[index][0] * vertices[(index + 1) % count][1]
        - vertices[(index + 1) % count][0] * vertices[index][1]
        for index in range(count)
    )
    area = abs(twice_area) / 2
    if area <= max(span * span * 1e-14, 1e-30):
        raise ValueError("Polygon area is degenerate")

    for index in range(count):
        previous = vertices[(index - 1) % count]
        current = vertices[index]
        following = vertices[(index + 1) % count]
        if abs(orientation(previous, current, following)) <= epsilon:
            incoming_x = previous[0] - current[0]
            incoming_y = previous[1] - current[1]
            outgoing_x = following[0] - current[0]
            outgoing_y = following[1] - current[1]
            if incoming_x * outgoing_x + incoming_y * outgoing_y > epsilon:
                raise ValueError("Polygon contains overlapping adjacent edges")
    return build_result(
        "area.polygon",
        {"vertices_m": normalized_vertices},
        {"area": {"value": area, "unit": "m2"}},
        "Shoelace formula",
        [f"Shoelace sum over {count} vertices", f"A = {area} m2"],
        ["Vertices must describe a simple planar polygon in boundary order."],
    )


def rectangular_prism(data: Mapping[str, Any]) -> dict[str, Any]:
    unit = length_unit(data)
    dimensions = {
        key: to_metres(data[key], unit, field=key)
        for key in ("length", "width", "height")
    }
    volume = math.prod(dimensions.values())
    return build_result(
        "volume.rectangular_prism",
        {f"{key}_m": value for key, value in dimensions.items()},
        {
            "volume": {"value": volume, "unit": "m3"},
            "litres": {"value": volume * 1000, "unit": "L"},
        },
        "V = length × width × height",
        [f"V = {volume} m3"],
    )


def cylinder(data: Mapping[str, Any]) -> dict[str, Any]:
    unit = length_unit(data)
    radius = to_metres(data["radius"], unit, field="radius")
    height = to_metres(data["height"], unit, field="height")
    volume = math.pi * radius**2 * height
    return build_result(
        "volume.cylinder",
        {"radius_m": radius, "height_m": height},
        {
            "volume": {"value": volume, "unit": "m3"},
            "litres": {"value": volume * 1000, "unit": "L"},
        },
        "V = π × r² × h",
        [f"V = {volume} m3"],
    )


def scale_converter(data: Mapping[str, Any]) -> dict[str, Any]:
    direction = data["direction"]
    if direction not in ("drawing_to_real", "real_to_drawing"):
        raise ValueError("Invalid scale direction")
    ratio = positive(data.get("ratio", 100), field="ratio")
    source = str(data.get("unit", "mm"))
    target = str(data.get("output_unit", "m" if direction == "drawing_to_real" else "mm"))
    if source not in LENGTH_TO_METRES or target not in LENGTH_TO_METRES:
        raise ValueError("Unsupported scale unit")
    value = positive(data["value"], field="value")
    metres = value * LENGTH_TO_METRES[source]
    converted = (
        metres * ratio if direction == "drawing_to_real" else metres / ratio
    ) / LENGTH_TO_METRES[target]
    return build_result(
        "scale.converter",
        {
            "value": value,
            "input_unit": source,
            "direction": direction,
            "scale": f"1:{ratio:g}",
        },
        {"converted": {"value": converted, "unit": target}},
        "Drawing-to-real multiplies by N; real-to-drawing divides by N",
        [f"Result = {converted} {target}"],
    )


def stairs(data: Mapping[str, Any]) -> dict[str, Any]:
    unit = length_unit(data)
    rise = to_metres(data["total_rise"], unit, field="total_rise")
    # Defaults represent 170 mm and 280 mm regardless of the selected input unit.
    unit_factor = LENGTH_TO_METRES[unit]
    target = to_metres(data.get("target_riser", 0.17 / unit_factor), unit, field="target_riser")
    tread = to_metres(data.get("tread_depth", 0.28 / unit_factor), unit, field="tread_depth")
    riser_count = max(1, math.ceil(rise / target))
    actual_riser = rise / riser_count
    tread_count = max(0, riser_count - 1)
    run = tread_count * tread
    pitch = math.degrees(math.atan2(rise, run)) if run else 90.0
    blondel = 2 * actual_riser + tread
    warnings = [DISCLAIMER]
    if not 0.60 <= blondel <= 0.66:
        warnings.append(
            "2R + T is outside the commonly used preliminary range 0.60–0.66 m; "
            "verify local requirements."
        )
    if actual_riser > 0.20:
        warnings.append(
            "Calculated riser exceeds 200 mm; verify suitability and local requirements."
        )
    outputs = {
        "riser_count": {"value": riser_count, "unit": "count"},
        "actual_riser_height": {"value": actual_riser, "unit": "m"},
        "tread_count": {"value": tread_count, "unit": "count"},
        "total_horizontal_run": {"value": run, "unit": "m"},
        "pitch_angle": {"value": pitch, "unit": "degree"},
        "blondel_2r_plus_t": {"value": blondel, "unit": "m"},
    }
    return build_result(
        "stair.geometry",
        {"total_rise_m": rise, "target_riser_m": target, "tread_depth_m": tread},
        outputs,
        "n = ceil(total rise / target riser); run = (n - 1) × tread",
        [
            f"Riser count = {riser_count}",
            f"Actual riser = {actual_riser} m",
            f"Run = {run} m",
            f"2R + T = {blondel} m",
        ],
        ["A straight stair flight is assumed; treads = risers - 1."],
        warnings,
    )


def ramp(data: Mapping[str, Any]) -> dict[str, Any]:
    unit = length_unit(data)
    rise = to_metres(data["rise"], unit, field="rise")
    run = to_metres(data["horizontal_run"], unit, field="horizontal_run")
    slope = rise / run * 100
    length = math.hypot(rise, run)
    angle = math.degrees(math.atan2(rise, run))
    warnings = [DISCLAIMER]
    if slope > 100 / 12:
        warnings.append(
            "Slope exceeds 1:12 (8.33%); verify applicable accessibility requirements."
        )
    return build_result(
        "ramp.geometry",
        {"rise_m": rise, "horizontal_run_m": run},
        {
            "slope_percent": {"value": slope, "unit": "%"},
            "slope_ratio": {"value": run / rise, "unit": "horizontal:vertical"},
            "angle": {"value": angle, "unit": "degree"},
            "sloped_length": {"value": length, "unit": "m"},
        },
        "Slope = rise / horizontal run × 100; length = √(rise² + run²)",
        [f"Slope = {slope}%", f"Sloped length = {length} m"],
        ["Input is horizontal run, not sloped surface length."],
        warnings,
    )


def room(data: Mapping[str, Any]) -> dict[str, Any]:
    unit = length_unit(data)
    length = to_metres(data["length"], unit, field="length")
    width = to_metres(data["width"], unit, field="width")
    factor = positive(data.get("gross_up_factor", 1), field="gross_up_factor")
    spaces = data.get("space_areas", [])
    if not isinstance(spaces, list):
        raise ValueError("space_areas must be a list")
    normalized_spaces = [
        non_negative(value, field="space area") for value in spaces
    ]
    total = sum(normalized_spaces)
    area = length * width
    warnings = ["Space program exceeds room area."] if total > area else []
    return build_result(
        "room.planner",
        {
            "length_m": length,
            "width_m": width,
            "gross_up_factor": factor,
            "space_areas_m2": normalized_spaces,
        },
        {
            "area": {"value": area, "unit": "m2"},
            "perimeter": {"value": 2 * (length + width), "unit": "m"},
            "grossed_up_area": {"value": area * factor, "unit": "m2"},
            "space_program_total": {"value": total, "unit": "m2"},
            "remaining_area": {"value": area - total, "unit": "m2"},
        },
        "Area = length × width; perimeter = 2(length + width)",
        [f"Area = {area} m2", f"Gross-up = {area * factor} m2"],
        ["Gross-up factor is explicit; default is 1.0."],
        warnings,
    )


def wall(data: Mapping[str, Any]) -> dict[str, Any]:
    unit = length_unit(data)
    width = to_metres(data["width"], unit, field="width")
    height = to_metres(data["height"], unit, field="height")
    gross = width * height
    openings = data.get("openings", [])
    if not isinstance(openings, list):
        raise ValueError("openings must be a list of m2 values")
    normalized_openings = [
        non_negative(value, field="opening") for value in openings
    ]
    deduction = sum(normalized_openings)
    if deduction > gross:
        raise ValueError("Opening deductions exceed gross wall area")
    return build_result(
        "wall.area",
        {
            "width_m": width,
            "height_m": height,
            "opening_deductions_m2": normalized_openings,
        },
        {
            "gross_area": {"value": gross, "unit": "m2"},
            "deductions": {"value": deduction, "unit": "m2"},
            "net_area": {"value": gross - deduction, "unit": "m2"},
        },
        "Net area = width × height − opening deductions",
        [f"Gross = {gross} m2", f"Net = {gross - deduction} m2"],
    )


def flooring(data: Mapping[str, Any]) -> dict[str, Any]:
    area = positive(data["area"], field="area")
    waste = non_negative(data.get("waste_percent", 0), field="waste_percent")
    if waste > 100:
        raise ValueError("waste_percent must not exceed 100")
    required = area * (1 + waste / 100)
    outputs: dict[str, dict[str, Any]] = {
        "net_area": {"value": area, "unit": "m2"},
        "waste_percent": {"value": waste, "unit": "%"},
        "required_area": {"value": required, "unit": "m2"},
    }
    steps = [f"Required area = {required} m2"]
    if "package_coverage" in data:
        coverage = positive(data["package_coverage"], field="package_coverage")
        count = math.ceil(required / coverage)
        outputs["package_count"] = {"value": count, "unit": "package"}
        outputs["purchased_coverage"] = {
            "value": count * coverage,
            "unit": "m2",
        }
        steps.append(f"Packages = ceil({required}/{coverage}) = {count}")
    return build_result(
        "flooring.quantity",
        {
            "net_area_m2": area,
            "waste_percent": waste,
            "package_coverage_m2": data.get("package_coverage"),
        },
        outputs,
        "Required = net area × (1 + waste%); packages = ceil(required / coverage)",
        steps,
    )


def paint(data: Mapping[str, Any]) -> dict[str, Any]:
    walls = non_negative(data.get("wall_area", 0), field="wall_area")
    ceiling = non_negative(data.get("ceiling_area", 0), field="ceiling_area")
    if walls + ceiling <= 0:
        raise ValueError("At least one surface area must be positive")
    openings = non_negative(data.get("opening_deductions", 0), field="opening_deductions")
    if openings > walls:
        raise ValueError("Opening deductions exceed wall area")
    coats_value = positive(data.get("coats", 1), field="coats")
    if not coats_value.is_integer():
        raise ValueError("coats must be a whole number")
    coats = int(coats_value)
    coverage = positive(data["coverage_m2_per_litre"], field="coverage_m2_per_litre")
    waste = non_negative(data.get("waste_percent", 0), field="waste_percent")
    if waste > 100:
        raise ValueError("waste_percent must not exceed 100")
    net = walls + ceiling - openings
    theoretical = net * coats / coverage
    required = theoretical * (1 + waste / 100)
    outputs: dict[str, dict[str, Any]] = {
        "net_surface_area": {"value": net, "unit": "m2"},
        "theoretical_paint": {"value": theoretical, "unit": "L"},
        "required_paint": {"value": required, "unit": "L"},
    }
    steps = [
        f"Net area = {net} m2",
        f"Theoretical paint = {theoretical} L",
        f"With waste = {required} L",
    ]
    if "container_litres" in data:
        size = positive(data["container_litres"], field="container_litres")
        count = math.ceil(required / size)
        outputs["container_count"] = {"value": count, "unit": "container"}
        outputs["purchased_volume"] = {"value": count * size, "unit": "L"}
        steps.append(f"Containers = {count}")
    return build_result(
        "paint.quantity",
        {
            "wall_area_m2": walls,
            "ceiling_area_m2": ceiling,
            "opening_deductions_m2": openings,
            "coats": coats,
            "coverage_m2_per_litre": coverage,
            "waste_percent": waste,
        },
        outputs,
        "Litres = net surface area × coats / coverage rate; add explicit waste",
        steps,
    )



def unit_converter(data: Mapping[str, Any]) -> dict[str, Any]:
    """Convert one explicit length, area, or volume unit without guessing."""
    from .units import AREA_TO_M2, VOLUME_TO_M3, convert_area, convert_length, convert_volume

    category = str(data["category"])
    source = str(data["from_unit"])
    target = str(data["to_unit"])
    value = non_negative(data["value"], field="value")
    converters = {
        "length": (LENGTH_TO_METRES, convert_length),
        "area": (AREA_TO_M2, convert_area),
        "volume": (VOLUME_TO_M3, convert_volume),
    }
    if category not in converters:
        raise ValueError("category must be length, area, or volume")
    units, converter = converters[category]
    if source not in units or target not in units:
        raise ValueError("Unsupported unit for selected conversion category")
    converted = converter(value, source, target)
    return build_result(
        "unit.converter",
        {"category": category, "value": value, "from_unit": source, "to_unit": target},
        {"converted": {"value": converted, "unit": target}},
        "Convert through the SI base unit; do not round intermediate values",
        [f"{value} {source} = {converted} {target}"],
    )


def roof_geometry(data: Mapping[str, Any]) -> dict[str, Any]:
    """Estimate a symmetric two-sided gable roof; not a structural design."""
    unit = length_unit(data)
    span = to_metres(data["span"], unit, field="span")
    rise = to_metres(data["rise"], unit, field="rise")
    length = to_metres(data["length"], unit, field="length")
    half_span = span / 2
    rafter = math.hypot(half_span, rise)
    pitch = math.degrees(math.atan2(rise, half_span))
    slope = rise / half_span * 100
    surface = 2 * rafter * length
    return build_result(
        "roof.geometry",
        {"span_m": span, "rise_m": rise, "building_length_m": length},
        {
            "half_span": {"value": half_span, "unit": "m"},
            "rafter_length": {"value": rafter, "unit": "m"},
            "pitch_degrees": {"value": pitch, "unit": "degree"},
            "slope_percent": {"value": slope, "unit": "%"},
            "roof_surface_area": {"value": surface, "unit": "m2"},
        },
        "Half-span = span / 2; rafter = √(half-span² + rise²); roof area = 2 × rafter × length",
        [f"Rafter length = {rafter} m", f"Pitch = {pitch}°", f"Roof area = {surface} m2"],
        [
            "A symmetric gable roof with two equal planar sides is assumed; "
            "overhangs, hips, valleys, dormers and openings are excluded."
        ],
        [
            "Geometry and surface quantity only. No wind, snow, drainage, fire "
            "or structural checks are performed."
        ],
    )


def concrete_quantity(data: Mapping[str, Any]) -> dict[str, Any]:
    """Estimate slab concrete volume and delivery loads, never a mix design."""
    unit = length_unit(data)
    area = positive(data["area"], field="area")
    thickness = to_metres(data["thickness"], unit, field="thickness")
    waste = non_negative(data.get("waste_percent", 0), field="waste_percent")
    if waste > 100:
        raise ValueError("waste_percent must not exceed 100")
    net = area * thickness
    required = net * (1 + waste / 100)
    outputs: dict[str, dict[str, Any]] = {
        "net_volume": {"value": net, "unit": "m3"},
        "waste_percent": {"value": waste, "unit": "%"},
        "required_volume": {"value": required, "unit": "m3"},
    }
    steps = [f"Net volume = {net} m3", f"Required volume = {required} m3"]
    if "truck_capacity_m3" in data:
        capacity = positive(data["truck_capacity_m3"], field="truck_capacity_m3")
        loads = math.ceil(required / capacity)
        outputs["delivery_loads"] = {"value": loads, "unit": "load"}
        outputs["purchased_capacity"] = {"value": loads * capacity, "unit": "m3"}
        steps.append(f"Delivery loads = ceil({required}/{capacity}) = {loads}")
    return build_result(
        "concrete.quantity",
        {"area_m2": area, "thickness_m": thickness, "waste_percent": waste},
        outputs,
        "Concrete volume = slab area × thickness; required = net volume × (1 + waste%)",
        steps,
        ["Area is entered in m2; thickness uses the selected length unit."],
        [
            "Quantity estimate only. No concrete mix proportions, strength, "
            "reinforcement, shrinkage or structural design is inferred."
        ],
    )


def site_metrics(data: Mapping[str, Any]) -> dict[str, Any]:
    """Calculate arithmetic site coverage and floor-area ratio indicators."""
    plot = positive(data["plot_area"], field="plot_area")
    footprint = positive(data["building_footprint"], field="building_footprint")
    gross_floor = positive(data["gross_floor_area"], field="gross_floor_area")
    if footprint > plot:
        raise ValueError("Building footprint cannot exceed plot area")
    coverage = footprint / plot * 100
    far = gross_floor / plot
    warnings = [
        (
            "Planning definitions, exclusions and measurement rules vary by jurisdiction; "
            "these figures are not a planning compliance assessment."
        )
    ]
    if gross_floor < footprint:
        warnings.append(
            "Gross floor area is smaller than the footprint; "
            "verify the supplied area definitions."
        )
    return build_result(
        "site.metrics",
        {
            "plot_area_m2": plot,
            "building_footprint_m2": footprint,
            "gross_floor_area_m2": gross_floor,
        },
        {
            "site_coverage_percent": {"value": coverage, "unit": "%"},
            "floor_area_ratio": {"value": far, "unit": "ratio"},
            "open_site_area": {"value": plot - footprint, "unit": "m2"},
        },
        (
            "Site coverage = footprint / plot area × 100; "
            "FAR = gross floor area / plot area"
        ),
        [f"Site coverage = {coverage}%", f"FAR = {far}"],
        [
            "All three area inputs are in m2. The FAR definition here is "
            "gross floor area divided by plot area."
        ],
        warnings,
    )


CALCULATORS: dict[str, Callable[[Mapping[str, Any]], dict[str, Any]]] = {
    "area.rectangle": rectangle,
    "area.triangle": triangle,
    "area.circle": circle,
    "area.polygon": polygon,
    "volume.rectangular_prism": rectangular_prism,
    "volume.cylinder": cylinder,
    "scale.converter": scale_converter,
    "stair.geometry": stairs,
    "ramp.geometry": ramp,
    "room.planner": room,
    "wall.area": wall,
    "flooring.quantity": flooring,
    "paint.quantity": paint,
    "unit.converter": unit_converter,
    "roof.geometry": roof_geometry,
    "concrete.quantity": concrete_quantity,
    "site.metrics": site_metrics,
}


def calculate(tool: str, inputs: Mapping[str, Any]) -> dict[str, Any]:
    """Run one approved calculation by stable tool identifier."""
    if tool not in CALCULATORS:
        raise ValueError(f"Unsupported calculation tool: {tool}")
    if not isinstance(inputs, Mapping):
        raise ValueError("inputs must be an object")
    try:
        return CALCULATORS[tool](inputs)
    except KeyError as exc:
        raise ValueError(f"Missing required input: {exc.args[0]}") from exc
    except OverflowError as exc:
        raise ValueError("Calculation result exceeds the supported numeric range") from exc
