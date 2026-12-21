"""Pure architectural calculations. No I/O, persistence, framework or localization."""
from __future__ import annotations
import math
from collections.abc import Mapping, Sequence
from typing import Any, Callable
from wanger_architect.calculations.units import LENGTH_TO_METRES, non_negative, parse_number, positive, to_metres

ENGINE_VERSION = "1.0.0"
DISCLAIMER = "Preliminary geometric estimate only. Verify applicable regulations and project-specific requirements with a qualified professional."

def result(tool: str, inputs: dict[str, Any], outputs: dict[str, dict[str, Any]], formula: str, steps: list[str], assumptions: list[str] | None = None, warnings: list[str] | None = None) -> dict[str, Any]:
    return {"tool": tool, "engine_version": ENGINE_VERSION, "inputs": inputs, "outputs": outputs, "formulas": [{"id": formula, "description": formula}], "steps": steps, "assumptions": assumptions or [], "warnings": warnings or [], "disclaimer": DISCLAIMER, "precision": {"internal": "full floating-point precision", "display_decimals": 3}}

def unit(d: Mapping[str, Any]) -> str:
    u = str(d.get("unit", "m"))
    if u not in LENGTH_TO_METRES: raise ValueError(f"Unsupported length unit: {u}")
    return u

def rectangle(d: Mapping[str, Any]) -> dict[str, Any]:
    u=unit(d); w=to_metres(d["width"],u,field="width"); h=to_metres(d["height"],u,field="height"); a=w*h
    return result("area.rectangle",{"width_m":w,"height_m":h},{"area":{"value":a,"unit":"m2"}},"A = width × height",[f"A = {w} × {h}",f"A = {a} m2"])

def triangle(d: Mapping[str, Any]) -> dict[str, Any]:
    u=unit(d)
    if all(k in d for k in ("side_a","side_b","side_c")):
        a,b,c=(to_metres(d[k],u,field=k) for k in ("side_a","side_b","side_c"))
        if a+b<=c or a+c<=b or b+c<=a: raise ValueError("Triangle side lengths violate the triangle inequality")
        s=(a+b+c)/2; area=math.sqrt(s*(s-a)*(s-b)*(s-c)); inputs={"side_a_m":a,"side_b_m":b,"side_c_m":c}; formula="Heron: A = √(s(s-a)(s-b)(s-c))"; steps=[f"s = {s}",f"A = {area} m2"]
    else:
        b=to_metres(d["base"],u,field="base"); h=to_metres(d["height"],u,field="height"); area=.5*b*h; inputs={"base_m":b,"height_m":h}; formula="A = 1/2 × base × perpendicular height"; steps=[f"A = 0.5 × {b} × {h}",f"A = {area} m2"]
    return result("area.triangle",inputs,{"area":{"value":area,"unit":"m2"}},formula,steps)

def circle(d: Mapping[str, Any]) -> dict[str, Any]:
    r=to_metres(d["radius"],unit(d),field="radius"); a=math.pi*r*r
    return result("area.circle",{"radius_m":r},{"area":{"value":a,"unit":"m2"}},"A = π × r²",[f"A = π × {r}²",f"A = {a} m2"])

def orient(a: tuple[float,float],b: tuple[float,float],c: tuple[float,float])->float:
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def crosses(a: tuple[float,float],b: tuple[float,float],c: tuple[float,float],d: tuple[float,float])->bool:
    e=1e-12; x,y,z,w=orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
    return ((x>e and y< -e) or (x< -e and y>e)) and ((z>e and w< -e) or (z< -e and w>e))

def polygon(d: Mapping[str, Any]) -> dict[str, Any]:
    u=unit(d); raw=d["vertices"]
    if not isinstance(raw,Sequence) or isinstance(raw,(str,bytes)) or not 3<=len(raw)<=500: raise ValueError("Polygon needs 3 to 500 coordinate pairs")
    pts=[]
    for i,p in enumerate(raw):
        if not isinstance(p,Sequence) or len(p)!=2: raise ValueError(f"vertices[{i}] must contain x and y")
        pts.append((parse_number(p[0])*LENGTH_TO_METRES[u],parse_number(p[1])*LENGTH_TO_METRES[u]))
    if len(set(pts))!=len(pts): raise ValueError("Polygon contains duplicate vertices")
    n=len(pts)
    for i in range(n):
        for j in range(i+1,n):
            if j in (i,(i+1)%n) or i==(j+1)%n: continue
            if crosses(pts[i],pts[(i+1)%n],pts[j],pts[(j+1)%n]): raise ValueError("Polygon must not self-intersect")
    twice=sum(pts[i][0]*pts[(i+1)%n][1]-pts[(i+1)%n][0]*pts[i][1] for i in range(n)); area=abs(twice)/2
    if area<=1e-12: raise ValueError("Polygon area is degenerate")
    return result("area.polygon",{"vertices_m":pts},{"area":{"value":area,"unit":"m2"}},"Shoelace formula",[f"Shoelace sum over {n} vertices",f"A = {area} m2"],["Vertices must describe a simple planar polygon in boundary order."])

def prism(d: Mapping[str, Any]) -> dict[str, Any]:
    u=unit(d); dims={k:to_metres(d[k],u,field=k) for k in ("length","width","height")}; v=math.prod(dims.values())
    return result("volume.rectangular_prism",{k+"_m":x for k,x in dims.items()},{"volume":{"value":v,"unit":"m3"},"litres":{"value":v*1000,"unit":"L"}},"V = length × width × height",[f"V = {v} m3"])

def cylinder(d: Mapping[str, Any]) -> dict[str, Any]:
    u=unit(d); r=to_metres(d["radius"],u,field="radius"); h=to_metres(d["height"],u,field="height"); v=math.pi*r*r*h
    return result("volume.cylinder",{"radius_m":r,"height_m":h},{"volume":{"value":v,"unit":"m3"},"litres":{"value":v*1000,"unit":"L"}},"V = π × r² × h",[f"V = {v} m3"])

def scale(d: Mapping[str, Any]) -> dict[str, Any]:
    direction=d["direction"]; ratio=positive(d.get("ratio",100),field="ratio"); src=str(d.get("unit","mm")); dst=str(d.get("output_unit","m" if direction=="drawing_to_real" else "mm"))
    if direction not in ("drawing_to_real","real_to_drawing"): raise ValueError("Invalid scale direction")
    if src not in LENGTH_TO_METRES or dst not in LENGTH_TO_METRES: raise ValueError("Unsupported scale unit")
    value=positive(d["value"],field="value"); m=value*LENGTH_TO_METRES[src]; out=(m*ratio if direction=="drawing_to_real" else m/ratio)/LENGTH_TO_METRES[dst]
    return result("scale.converter",{"value":value,"input_unit":src,"direction":direction,"scale":f"1:{ratio:g}"},{"converted":{"value":out,"unit":dst}},"Drawing-to-real multiplies by N; real-to-drawing divides by N",[f"Result = {out} {dst}"])

def stairs(d: Mapping[str, Any]) -> dict[str, Any]:
    u=unit(d); rise=to_metres(d["total_rise"],u,field="total_rise"); target=to_metres(d.get("target_riser",.17),u,field="target_riser"); tread=to_metres(d.get("tread_depth",.28),u,field="tread_depth")
    n=max(1,math.ceil(rise/target)); actual=rise/n; nt=max(0,n-1); run=nt*tread; pitch=math.degrees(math.atan2(rise,run)) if run else 90.; blondel=2*actual+tread
    warnings=[DISCLAIMER]
    if not .60<=blondel<=.66: warnings.append("2R + T is outside the commonly used preliminary range 0.60–0.66 m; verify local requirements.")
    if actual>.20: warnings.append("Calculated riser exceeds 200 mm; verify suitability and local requirements.")
    return result("stair.geometry",{"total_rise_m":rise,"target_riser_m":target,"tread_depth_m":tread},{"riser_count":{"value":n,"unit":"count"},"actual_riser_height":{"value":actual,"unit":"m"},"tread_count":{"value":nt,"unit":"count"},"total_horizontal_run":{"value":run,"unit":"m"},"pitch_angle":{"value":pitch,"unit":"degree"},"blondel_2r_plus_t":{"value":blondel,"unit":"m"}},"n = ceil(total rise / target riser); run = (n - 1) × tread",[f"n = {n}",f"Actual riser = {actual} m",f"Run = {run} m",f"2R + T = {blondel} m"],["Straight stair flight assumed; treads = risers - 1."],warnings)

def ramp(d: Mapping[str, Any]) -> dict[str, Any]:
    u=unit(d); rise=to_metres(d["rise"],u,field="rise"); run=to_metres(d["horizontal_run"],u,field="horizontal_run"); slope=rise/run*100; length=math.hypot(rise,run); angle=math.degrees(math.atan2(rise,run)); warnings=[DISCLAIMER]
    if slope>100/12: warnings.append("Slope exceeds 1:12 (8.33%); verify applicable accessibility requirements.")
    return result("ramp.geometry",{"rise_m":rise,"horizontal_run_m":run},{"slope_percent":{"value":slope,"unit":"%"},"slope_ratio":{"value":run/rise,"unit":"horizontal:vertical"},"angle":{"value":angle,"unit":"degree"},"sloped_length":{"value":length,"unit":"m"}},"Slope = rise / horizontal run × 100; length = √(rise² + run²)",[f"Slope = {slope}%",f"Sloped length = {length} m"],["Input is horizontal run, not sloped surface length."],warnings)

def room(d: Mapping[str, Any]) -> dict[str, Any]:
    u=unit(d); l=to_metres(d["length"],u,field="length"); w=to_metres(d["width"],u,field="width"); factor=positive(d.get("gross_up_factor",1),field="gross_up_factor"); spaces=d.get("space_areas",[])
    if not isinstance(spaces,list): raise ValueError("space_areas must be a list")
    total=sum(non_negative(x,field="space area") for x in spaces); area=l*w
    return result("room.planner",{"length_m":l,"width_m":w,"gross_up_factor":factor,"space_areas_m2":spaces},{"area":{"value":area,"unit":"m2"},"perimeter":{"value":2*(l+w),"unit":"m"},"grossed_up_area":{"value":area*factor,"unit":"m2"},"space_program_total":{"value":total,"unit":"m2"},"remaining_area":{"value":area-total,"unit":"m2"}},"Area = length × width; perimeter = 2(length + width)",[f"Area = {area} m2",f"Gross-up = {area*factor} m2"],["Gross-up factor is explicit; default is 1.0."],["Space program exceeds room area."] if total>area else [])

def wall(d: Mapping[str, Any]) -> dict[str, Any]:
    u=unit(d); w=to_metres(d["width"],u,field="width"); h=to_metres(d["height"],u,field="height"); gross=w*h; openings=d.get("openings",[])
    if not isinstance(openings,list): raise ValueError("openings must be a list of m2 values")
    deduction=sum(non_negative(x,field="opening") for x in openings)
    if deduction>gross: raise ValueError("Opening deductions exceed gross wall area")
    return result("wall.area",{"width_m":w,"height_m":h,"opening_deductions_m2":openings},{"gross_area":{"value":gross,"unit":"m2"},"deductions":{"value":deduction,"unit":"m2"},"net_area":{"value":gross-deduction,"unit":"m2"}},"Net area = width × height − opening deductions",[f"Gross = {gross} m2",f"Net = {gross-deduction} m2"])

def flooring(d: Mapping[str, Any]) -> dict[str, Any]:
    area=positive(d["area"],field="area"); waste=non_negative(d.get("waste_percent",0),field="waste_percent")
    if waste>100: raise ValueError("waste_percent must not exceed 100")
    required=area*(1+waste/100); out={"net_area":{"value":area,"unit":"m2"},"waste_percent":{"value":waste,"unit":"%"},"required_area":{"value":required,"unit":"m2"}}; steps=[f"Required area = {required} m2"]
    if "package_coverage" in d:
        coverage=positive(d["package_coverage"],field="package_coverage"); count=math.ceil(required/coverage); out["package_count"]={"value":count,"unit":"package"}; out["purchased_coverage"]={"value":count*coverage,"unit":"m2"}; steps.append(f"Packages = ceil({required}/{coverage}) = {count}")
    return result("flooring.quantity",{"net_area_m2":area,"waste_percent":waste,"package_coverage_m2":d.get("package_coverage")},out,"Required = net area × (1 + waste%); packages = ceil(required / coverage)",steps)

def paint(d: Mapping[str, Any]) -> dict[str, Any]:
    walls=non_negative(d.get("wall_area",0),field="wall_area"); ceiling=non_negative(d.get("ceiling_area",0),field="ceiling_area")
    if walls+ceiling<=0: raise ValueError("At least one surface area must be positive")
    openings=non_negative(d.get("opening_deductions",0),field="opening_deductions")
    if openings>walls: raise ValueError("Opening deductions exceed wall area")
    coats_n=positive(d.get("coats",1),field="coats")
    if not coats_n.is_integer(): raise ValueError("coats must be a whole number")
    coats=int(coats_n); coverage=positive(d["coverage_m2_per_litre"],field="coverage_m2_per_litre"); waste=non_negative(d.get("waste_percent",0),field="waste_percent")
    if waste>100: raise ValueError("waste_percent must not exceed 100")
    net=walls+ceiling-openings; theoretical=net*coats/coverage; required=theoretical*(1+waste/100); out={"net_surface_area":{"value":net,"unit":"m2"},"theoretical_paint":{"value":theoretical,"unit":"L"},"required_paint":{"value":required,"unit":"L"}}
    steps=[f"Net area = {net} m2",f"Theoretical paint = {theoretical} L",f"With waste = {required} L"]
    if "container_litres" in d:
        size=positive(d["container_litres"],field="container_litres"); count=math.ceil(required/size); out["container_count"]={"value":count,"unit":"container"}; out["purchased_volume"]={"value":count*size,"unit":"L"}; steps.append(f"Containers = {count}")
    return result("paint.quantity",{"wall_area_m2":walls,"ceiling_area_m2":ceiling,"opening_deductions_m2":openings,"coats":coats,"coverage_m2_per_litre":coverage,"waste_percent":waste},out,"Litres = net surface area × coats / coverage rate; add explicit waste",steps)

TOOLS: dict[str,Callable[[Mapping[str,Any]],dict[str,Any]]] = {
    "area.rectangle":rectangle,"area.triangle":triangle,"area.circle":circle,"area.polygon":polygon,
    "volume.rectangular_prism":prism,"volume.cylinder":cylinder,"scale.converter":scale,
    "stair.geometry":stairs,"ramp.geometry":ramp,"room.planner":room,"wall.area":wall,
    "flooring.quantity":flooring,"paint.quantity":paint,
}

def calculate(tool: str, inputs: Mapping[str, Any]) -> dict[str, Any]:
    if tool not in TOOLS: raise ValueError(f"Unsupported calculation tool: {tool}")
    if not isinstance(inputs,Mapping): raise ValueError("inputs must be an object")
    try: return TOOLS[tool](inputs)
    except KeyError as exc: raise ValueError(f"Missing required input: {exc.args[0]}") from exc
