from __future__ import annotations

import math

import pytest

from wanger_architect.calculations import calculate
from wanger_architect.calculations.units import (
    convert_area,
    convert_length,
    convert_volume,
    parse_number,
)


def test_rectangle_area_normalizes_centimetres() -> None:
    result = calculate("area.rectangle", {"width": 200, "height": 300, "unit": "cm"})
    assert result["outputs"]["area"]["value"] == pytest.approx(6.0)


def test_triangle_base_height_and_heron() -> None:
    base = calculate("area.triangle", {"base": 4, "height": 3})
    heron = calculate("area.triangle", {"side_a": 3, "side_b": 4, "side_c": 5})
    assert base["outputs"]["area"]["value"] == pytest.approx(6)
    assert heron["outputs"]["area"]["value"] == pytest.approx(6)


def test_triangle_rejects_impossible_sides() -> None:
    with pytest.raises(ValueError, match="triangle inequality"):
        calculate("area.triangle", {"side_a": 1, "side_b": 2, "side_c": 8})


def test_circle_area() -> None:
    result = calculate("area.circle", {"radius": 2})
    assert result["outputs"]["area"]["value"] == pytest.approx(4 * math.pi)


def test_polygon_area_is_orientation_independent() -> None:
    ccw = calculate("area.polygon", {"vertices": [[0, 0], [4, 0], [4, 3], [0, 3]]})
    cw = calculate("area.polygon", {"vertices": [[0, 3], [4, 3], [4, 0], [0, 0]]})
    assert ccw["outputs"]["area"]["value"] == pytest.approx(12)
    assert cw["outputs"]["area"]["value"] == pytest.approx(12)


def test_polygon_rejects_bow_tie_and_degenerate_shape() -> None:
    with pytest.raises(ValueError, match="self-intersect"):
        calculate("area.polygon", {"vertices": [[0, 0], [2, 2], [0, 2], [2, 0]]})
    with pytest.raises(ValueError, match="degenerate"):
        calculate("area.polygon", {"vertices": [[0, 0], [1, 1], [2, 2]]})


def test_rectangular_prism_volume_and_litres() -> None:
    result = calculate("volume.rectangular_prism", {"length": 2, "width": 3, "height": 4})
    assert result["outputs"]["volume"]["value"] == pytest.approx(24)
    assert result["outputs"]["litres"]["value"] == pytest.approx(24000)


def test_cylinder_volume() -> None:
    result = calculate("volume.cylinder", {"radius": 1, "height": 2})
    assert result["outputs"]["volume"]["value"] == pytest.approx(2 * math.pi)


def test_scale_conversion_both_directions() -> None:
    real = calculate(
        "scale.converter",
        {
            "value": 20,
            "unit": "mm",
            "ratio": 100,
            "direction": "drawing_to_real",
            "output_unit": "m",
        },
    )
    drawing = calculate(
        "scale.converter",
        {
            "value": 2,
            "unit": "m",
            "ratio": 100,
            "direction": "real_to_drawing",
            "output_unit": "mm",
        },
    )
    assert real["outputs"]["converted"]["value"] == pytest.approx(2)
    assert drawing["outputs"]["converted"]["value"] == pytest.approx(20)


def test_stair_geometry_and_preliminary_warning() -> None:
    result = calculate(
        "stair.geometry",
        {"total_rise": 3, "target_riser": 0.17, "tread_depth": 0.28},
    )
    outputs = result["outputs"]
    assert outputs["riser_count"]["value"] == 18
    assert outputs["actual_riser_height"]["value"] == pytest.approx(1 / 6)
    assert outputs["tread_count"]["value"] == 17
    assert outputs["total_horizontal_run"]["value"] == pytest.approx(4.76)
    assert result["warnings"]


def test_ramp_distinguishes_horizontal_run_from_sloped_length() -> None:
    result = calculate("ramp.geometry", {"rise": 1, "horizontal_run": 12})
    assert result["outputs"]["slope_percent"]["value"] == pytest.approx(100 / 12)
    assert result["outputs"]["sloped_length"]["value"] == pytest.approx(math.sqrt(145))


def test_room_gross_up_is_explicit() -> None:
    result = calculate("room.planner", {"length": 5, "width": 4})
    assert result["outputs"]["area"]["value"] == 20
    assert result["outputs"]["grossed_up_area"]["value"] == 20
    assert result["inputs"]["gross_up_factor"] == 1


def test_room_program_overflow_is_reported() -> None:
    result = calculate("room.planner", {"length": 2, "width": 2, "space_areas": [3, 2]})
    assert result["warnings"]


def test_wall_net_area_and_overdeduction() -> None:
    result = calculate("wall.area", {"width": 5, "height": 3, "openings": [2, 1]})
    assert result["outputs"]["net_area"]["value"] == 12
    with pytest.raises(ValueError, match="exceed"):
        calculate("wall.area", {"width": 1, "height": 1, "openings": [2]})


def test_flooring_package_count_rounds_up() -> None:
    result = calculate(
        "flooring.quantity",
        {"area": 10, "waste_percent": 10, "package_coverage": 2},
    )
    assert result["outputs"]["required_area"]["value"] == pytest.approx(11)
    assert result["outputs"]["package_count"]["value"] == 6


def test_paint_quantity_and_container_rounding() -> None:
    result = calculate(
        "paint.quantity",
        {
            "wall_area": 40,
            "ceiling_area": 10,
            "opening_deductions": 5,
            "coats": 2,
            "coverage_m2_per_litre": 10,
            "waste_percent": 10,
            "container_litres": 4,
        },
    )
    outputs = result["outputs"]
    assert outputs["net_surface_area"]["value"] == 45
    assert outputs["theoretical_paint"]["value"] == 9
    assert outputs["required_paint"]["value"] == pytest.approx(9.9)
    assert outputs["container_count"]["value"] == 3


@pytest.mark.parametrize("value", ["۲٫۵", "٢.٥", "2.5"])
def test_persian_and_arabic_indic_number_parsing(value: str) -> None:
    assert parse_number(value) == pytest.approx(2.5)


@pytest.mark.parametrize("value", ["2/5", "NaN", "inf", "", "abc"])
def test_ambiguous_or_non_finite_numbers_are_rejected(value: str) -> None:
    with pytest.raises(ValueError):
        parse_number(value)


@pytest.mark.parametrize(
    ("converter", "value", "source", "target", "expected"),
    [
        (convert_length, 100, "cm", "m", 1),
        (convert_area, 10000, "cm2", "m2", 1),
        (convert_volume, 1000, "l", "m3", 1),
    ],
)
def test_unit_conversion_equivalence(converter, value, source, target, expected) -> None:
    assert converter(value, source, target) == pytest.approx(expected)


def test_negative_values_and_unknown_tool_are_rejected() -> None:
    with pytest.raises(ValueError):
        calculate("area.circle", {"radius": -1})
    with pytest.raises(ValueError, match="Unsupported calculation"):
        calculate("unknown.tool", {})


@pytest.mark.parametrize("value", [None, [], {}, True])
def test_non_numeric_python_values_are_rejected(value: object) -> None:
    with pytest.raises(ValueError):
        parse_number(value)  # type: ignore[arg-type]


def test_polygon_rejects_non_adjacent_collinear_touching_edges() -> None:
    with pytest.raises(ValueError, match="self-intersect"):
        calculate(
            "area.polygon",
            {
                "vertices": [
                    [0, 0],
                    [4, 0],
                    [4, 4],
                    [2, 0],
                    [0, 4],
                ]
            },
        )



def test_persian_thousands_separator_requires_valid_grouping() -> None:
    assert parse_number("۱٬۲۳۴٫۵") == pytest.approx(1234.5)
    with pytest.raises(ValueError, match="ambiguous or invalid"):
        parse_number("۱٬۲")


def test_calculations_reject_non_finite_derived_results() -> None:
    with pytest.raises(ValueError, match="supported numeric range"):
        calculate("area.rectangle", {"width": 1e308, "height": 1e308})
    with pytest.raises(ValueError, match="supported numeric range"):
        calculate("area.circle", {"radius": 1e308})


def test_additional_architect_tools_and_unit_conversion() -> None:
    converted = calculate(
        "unit.converter",
        {"category": "length", "value": 1200, "from_unit": "mm", "to_unit": "m"},
    )
    assert converted["outputs"]["converted"]["value"] == pytest.approx(1.2)

    roof = calculate("roof.geometry", {"span": 10, "rise": 3, "length": 8})
    assert roof["outputs"]["rafter_length"]["value"] == pytest.approx(math.sqrt(34))
    assert roof["outputs"]["roof_surface_area"]["value"] == pytest.approx(16 * math.sqrt(34))
    assert roof["warnings"]

    concrete = calculate(
        "concrete.quantity",
        {"area": 100, "thickness": 150, "unit": "mm", "waste_percent": 5, "truck_capacity_m3": 6},
    )
    assert concrete["outputs"]["net_volume"]["value"] == pytest.approx(15)
    assert concrete["outputs"]["required_volume"]["value"] == pytest.approx(15.75)
    assert concrete["outputs"]["delivery_loads"]["value"] == 3

    site = calculate(
        "site.metrics",
        {"plot_area": 1000, "building_footprint": 300, "gross_floor_area": 1200},
    )
    assert site["outputs"]["site_coverage_percent"]["value"] == pytest.approx(30)
    assert site["outputs"]["floor_area_ratio"]["value"] == pytest.approx(1.2)
    assert site["warnings"]


def test_stair_defaults_are_independent_of_selected_length_unit() -> None:
    metric = calculate("stair.geometry", {"total_rise": 3, "unit": "m"})
    centimetres = calculate("stair.geometry", {"total_rise": 300, "unit": "cm"})
    assert (
        centimetres["outputs"]["riser_count"]["value"]
        == metric["outputs"]["riser_count"]["value"]
    )
    assert centimetres["outputs"]["total_horizontal_run"]["value"] == pytest.approx(
        metric["outputs"]["total_horizontal_run"]["value"]
    )


def test_polygon_is_stable_for_small_and_large_coordinate_offsets() -> None:
    small = calculate(
        "area.polygon",
        {"unit": "m", "vertices": [[0, 0], [0.000001, 0], [0.000001, 0.000001], [0, 0.000001]]},
    )
    offset = 1_000_000_000_000
    large_offset = calculate(
        "area.polygon",
        {
            "unit": "m",
            "vertices": [
                [offset, offset],
                [offset + 4, offset],
                [offset + 4, offset + 3],
                [offset, offset + 3],
            ],
        },
    )
    assert small["outputs"]["area"]["value"] == pytest.approx(1e-12)
    assert large_offset["outputs"]["area"]["value"] == pytest.approx(12)
    assert large_offset["inputs"]["vertices_m"][0] == (float(offset), float(offset))


@pytest.mark.parametrize(
    ("tool", "inputs"),
    [
        ("unit.converter", {"category": "length", "value": 1, "from_unit": "m2", "to_unit": "m"}),
        ("roof.geometry", {"span": 0, "rise": 2, "length": 4}),
        ("concrete.quantity", {"area": 10, "thickness": 0, "waste_percent": 10}),
        ("site.metrics", {"plot_area": 10, "building_footprint": 11, "gross_floor_area": 20}),
    ],
)
def test_additional_architect_tools_reject_invalid_inputs(tool, inputs) -> None:
    with pytest.raises(ValueError):
        calculate(tool, inputs)


def test_polygon_rejects_overlapping_adjacent_edges() -> None:
    with pytest.raises(ValueError, match="overlapping adjacent edges|self-intersect"):
        calculate(
            "area.polygon",
            {
                "unit": "m",
                "vertices": [[0, 0], [2, 0], [1, 0], [1, 1]],
            },
        )
