from typing_extensions import TypedDict
from typing import Any
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
import catia_bridge as cad
import engineering as eng

mcp = FastMCP("CATIA Plastic Engineering", instructions=(
    "Use only actual tool results. Ask for missing engineering inputs. "
    "CATIA tools use active selection; never invent measurements. "
    "Calculators are preliminary and use supplied values, not measured geometry. "
    "CAD changes require explicit local approval and are never saved automatically."))
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)

class Pair(TypedDict):
    point_a: list[float]
    point_b: list[float]
    normal_a: list[float]
    normal_b: list[float]

@mcp.tool(annotations=READ, structured_output=True)
def catia_status() -> dict[str, Any]:
    """Check connection to running CATIA V5 with an active CATPart."""
    return cad.status()

@mcp.tool(annotations=READ, structured_output=True)
def inspect_selection() -> dict[str, Any]:
    """Read selected feature names, types and references from the active CATPart."""
    return cad.inspect_selection()

@mcp.tool(annotations=READ, structured_output=True)
def inspect_geometry_tree() -> dict[str, Any]:
    """List geometrical sets and names of their features (limited depth and count)."""
    return cad.geometry_tree()

@mcp.tool(annotations=WRITE, structured_output=True)
def create_surface_offset(distance_mm: float, reverse_orientation: bool) -> dict[str, Any]:
    """Create an offset from one selected surface. For candidate Class B, user must choose orientation and verify thickness. Requires GSD and local confirmation."""
    return cad.operation("offset", distance_mm=distance_mm, reverse_orientation=reverse_orientation)

@mcp.tool(annotations=WRITE, structured_output=True)
def extract_surface_boundary() -> dict[str, Any]:
    """Create the boundary of a selected surface in a new geometrical set. Does not count individual open edges."""
    return cad.operation("boundary")

@mcp.tool(annotations=WRITE, structured_output=True)
def join_surfaces(tolerance_mm: float = .001) -> dict[str, Any]:
    """Join 2–12 selected compatible surfaces with connectivity/manifold checks and requested deviation. Review output geometrically."""
    return cad.operation("join", tolerance_mm=tolerance_mm)

@mcp.tool(annotations=WRITE, structured_output=True)
def fill_closed_boundary() -> dict[str, Any]:
    """Create a Fill from 1–12 selected curves already forming a closed contour. Can assist closure, not automatic whole Class C generation."""
    return cad.operation("fill")

@mcp.tool(annotations=READ, structured_output=True)
def screen_draft_angles(normals: list[list[float]], pull_direction: list[float], min_draft_deg: float) -> dict[str, Any]:
    """Screen signed draft at user-supplied XYZ normal vectors. Pull direction and threshold required. Does not extract CAD normals or detect undercuts."""
    return eng.draft(normals,pull_direction,min_draft_deg)

@mcp.tool(annotations=READ, structured_output=True)
def screen_surface_continuity(pairs: list[Pair], gap_tolerance_mm: float, tangent_tolerance_deg: float) -> dict[str, Any]:
    """Compare matched points and normals (user supplied). Sampled G0/G1 screening only, not G2 or full seam certification."""
    return eng.continuity(pairs,gap_tolerance_mm,tangent_tolerance_deg)

@mcp.tool(annotations=READ, structured_output=True)
def screen_rib_wall(wall_mm: float, rib_mm: float, min_ratio: float=.4, max_ratio: float=.6) -> dict[str, Any]:
    """Preliminary rib-to-wall geometric rule, using configurable ratio band (not a material specification)."""
    return eng.rib_screen(wall_mm,rib_mm,min_ratio,max_ratio)

@mcp.tool(annotations=READ, structured_output=True)
def screen_wall_thickness(thicknesses_mm: list[float], nominal_mm: float, tolerance_mm: float) -> dict[str, Any]:
    """Check supplied thickness measurements against nominal ± tolerance. Not automatic CATIA measurement."""
    return eng.wall_screen(thicknesses_mm, nominal_mm, tolerance_mm)

@mcp.tool(annotations=READ, structured_output=True)
def estimate_snap_fit(length_mm: float, width_mm: float, thickness_mm: float, deflection_mm: float, modulus_mpa: float) -> dict[str, Any]:
    """Estimate tip force, root nominal bending stress and strain for an ideal rectangular small-deflection cantilever snap-fit. Not FEA."""
    return eng.snap_fit(length_mm,width_mm,thickness_mm,deflection_mm,modulus_mpa)

@mcp.tool(annotations=READ, structured_output=True)
def screen_notch_radius(radius_mm: float, wall_mm: float, minimum_ratio: float) -> dict[str, Any]:
    """Screen potential stress-concentration locations using supplied radius/wall ratio and an explicit engineering threshold; not actual stresses."""
    return eng.notch_screen(radius_mm,wall_mm,minimum_ratio)

@mcp.tool(annotations=READ, structured_output=True)
def screen_assembly_clearance(gap_mm: float, required_mm: float) -> dict[str, Any]:
    """Compare measured signed assembly clearance with required clearance. No CAD collision detection."""
    return eng.clearance(gap_mm, required_mm)

@mcp.tool(annotations=READ, structured_output=True)
def estimate_clamp_force(projected_area_mm2: float, cavity_pressure_mpa: float, cavity_count: int, margin_factor: float, runner_area_mm2: float) -> dict[str, Any]:
    """Estimate injection mold clamping force using projected area per cavity and estimated cavity pressure, plus total runner area and margin factor."""
    return eng.clamp_force(projected_area_mm2,cavity_pressure_mpa,cavity_count,margin_factor,runner_area_mm2)

@mcp.resource("surface://scope/v0.1")
def scope() -> str:
    return ("Actual CATIA: active document selection/tree, offset, surface boundary, join, fill. "
            "Engineering screens: supplied normals, paired samples, thickness, ribs, snap-fit, notch radius, clearance, clamp force. "
            "Not implemented: automatic surface sampling, curvature/G2, full Class C, topology repair, solid creation, feature templates, CAE, mold-flow simulation. Use test copies.")

if __name__ == "__main__":
    mcp.run(transport="stdio")
