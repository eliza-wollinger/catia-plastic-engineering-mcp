from math import sqrt, asin, acos, degrees, isfinite, hypot

def positive(value, name):
    v = float(value)
    if not isfinite(v) or v <= 0:
        raise ValueError(f"{name} must be finite and > 0.")
    return v

def vector(v, name):
    if len(v) != 3 or not all(isfinite(float(x)) for x in v):
        raise ValueError(f"{name} must have three finite components.")
    return tuple(float(x) for x in v)

def unit(v, name):
    v = vector(v, name)
    norm = hypot(*v)
    if norm == 0:
        raise ValueError(f"{name} cannot be zero.")
    return tuple(x/norm for x in v)

def dot(a,b):
    return max(-1.,min(1.,sum(x*y for x,y in zip(a,b))))

def draft(normals, pull_direction, min_draft_deg):
    limit = positive(min_draft_deg, "minimum draft")
    if limit > 90 or not normals or len(normals) > 10000:
        raise ValueError("Use 1–10000 normals and a threshold up to 90 degrees.")
    direction = unit(pull_direction, "pull direction")
    values = [degrees(asin(dot(unit(n, "normal"), direction))) for n in normals]
    rows = [{"sample":i+1,"signed_draft_deg":round(a,5),
             "classification":"below_minimum" if abs(a)<limit else ("positive_side" if a>=0 else "negative_side")}
            for i,a in enumerate(values)]
    return {"method":"sampled_normal_dot_product", "source":"user supplied normals; not extracted from CATIA",
            "threshold_deg":limit,"samples":rows,
            "below_threshold":sum(abs(a)<limit for a in values),
            "note":"Signed draft depends on outward normal orientation and chosen pull direction. Negative sign alone does not prove an undercut. Occlusion/demoldability not evaluated."}

def continuity(pairs, gap_tolerance_mm, tangent_tolerance_deg):
    gtol=positive(gap_tolerance_mm,"gap tolerance")
    atol=positive(tangent_tolerance_deg,"tangent tolerance")
    if not pairs or len(pairs)>10000 or atol>90:
        raise ValueError("Supply 1–10000 matched samples and tangent tolerance <= 90.")
    rows=[]
    for i,p in enumerate(pairs):
        a,b=vector(p["point_a"],"point_a"),vector(p["point_b"],"point_b")
        na,nb=unit(p["normal_a"],"normal_a"),unit(p["normal_b"],"normal_b")
        gap=hypot(*(x-y for x,y in zip(a,b)))
        angle=degrees(acos(abs(dot(na,nb))))
        rows.append({"sample":i+1,"gap_mm":round(gap,7),"tangent_plane_angle_deg":round(angle,6),
                     "within_g0_tolerance":gap<=gtol,"within_g1_tolerance":gap<=gtol and angle<=atol})
    return {"method":"matched point and tangent-plane screening", "source":"user supplied paired samples",
            "samples":rows,"all_sampled_g0":all(r["within_g0_tolerance"] for r in rows),
            "all_sampled_g1":all(r["within_g1_tolerance"] for r in rows),
            "g2":"not evaluated", "note":"Discrete samples do not certify continuity along the whole seam. Normal sign is ignored for tangent-plane angle."}

def rib_screen(wall_mm, rib_mm, min_ratio=.4,max_ratio=.6):
    wall=positive(wall_mm,"wall"); rib=positive(rib_mm,"rib")
    lo=positive(min_ratio,"min ratio"); hi=positive(max_ratio,"max ratio")
    if lo>hi or hi>1:
        raise ValueError("Use 0 < min_ratio <= max_ratio <= 1.")
    r=rib/wall
    return {"method":"configurable geometric heuristic", "wall_mm":wall,"rib_mm":rib,"ratio":r,
            "screening_band":[lo,hi], "finding":"potential_sink_mark_risk" if r>hi else ("verify_strength_and_fill" if r<lo else "within_screening_band"),
            "note":"Not a mold-flow simulation. Supplier/material rules, texture, processing, geometry and actual filling govern acceptability."}

def wall_screen(thicknesses_mm, nominal_mm, tolerance_mm):
    nom=positive(nominal_mm,"nominal"); tol=positive(tolerance_mm,"tolerance")
    if not thicknesses_mm or len(thicknesses_mm)>10000:
        raise ValueError("Supply 1–10000 thickness measurements.")
    v=[positive(x,"measurement") for x in thicknesses_mm]
    return {"source":"user supplied wall thickness measurements","nominal_mm":nom,"tolerance_mm":tol,
            "min_mm":min(v),"max_mm":max(v),"mean_mm":sum(v)/len(v),
            "out_of_tolerance_indices":[i+1 for i,x in enumerate(v) if abs(x-nom)>tol],
            "note":"Does not determine actual CAD wall thickness or predict warpage."}

def snap_fit(length_mm, width_mm, thickness_mm, deflection_mm, modulus_mpa):
    L,b,t,d,E=[positive(v,n) for v,n in zip((length_mm,width_mm,thickness_mm,deflection_mm,modulus_mpa),("length","width","thickness","deflection","modulus"))]
    return {"method":"small-deflection Euler-Bernoulli rectangular cantilever",
            "force_n": E*b*t**3*d/(4*L**3),
            "root_bending_stress_mpa":3*E*t*d/(2*L**2),
            "root_outer_fiber_strain_percent":100*3*t*d/(2*L**2),
            "warnings":["Use only for slender, constant-section linear elastic cantilevers; ideal fixed root and end load.",
                        "No stress concentration, creep, contact, friction, nonlinear polymer behavior or safety assessment."]
                        + (["Geometry/deflection outside conservative slender/small-deflection screening. Treat values as unreliable."] if L/t<10 or d/L>.1 else [])}

def notch_screen(radius_mm, wall_mm, minimum_ratio):
    r=positive(radius_mm,"radius"); t=positive(wall_mm,"wall"); target=positive(minimum_ratio,"minimum ratio")
    ratio=r/t
    return {"method":"user-configured radius/wall ratio screening", "radius_wall_ratio":ratio,
            "threshold":target,"finding":"potential_stress_concentration_review" if ratio<target else "within_input_rule",
            "note":"Does not estimate local stress or stress concentration factor. Requires load, material, geometry and FEA/experiment."}

def clearance(gap_mm, required_mm):
    if not isfinite(gap_mm):
        raise ValueError("Gap must be finite.")
    required=positive(required_mm,"required clearance")
    return {"source":"user supplied signed gap","gap_mm":gap_mm,"required_mm":required,
            "finding":"potential_interference" if gap_mm<0 else ("insufficient_clearance" if gap_mm<required else "within_input_rule"),
            "note":"No automatic collision or tolerance-stack calculation."}

def clamp_force(projected_area_mm2, cavity_pressure_mpa, cavity_count, margin_factor, runner_area_mm2):
    area=positive(projected_area_mm2,"area per cavity"); pressure=positive(cavity_pressure_mpa,"cavity pressure")
    margin=positive(margin_factor,"margin factor")
    if not isinstance(cavity_count,int) or cavity_count<1 or margin<1 or not isfinite(runner_area_mm2) or runner_area_mm2<0:
        raise ValueError("Cavities >= 1, margin >= 1 and nonnegative runner area required.")
    kn=(area*cavity_count+runner_area_mm2)*pressure*margin/1000
    return {"method":"uniform estimated cavity pressure times total projected area times margin",
            "estimated_clamping_force_kn":kn,"estimated_tonnes_force":kn/9.80665,
            "note":"Cavity pressure is not injection machine pressure. Verify pressure distribution, runner area and machine/supplier requirements."}
