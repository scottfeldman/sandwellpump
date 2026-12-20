import math
import os
import FreeCAD as App
import Part

try:
    import FreeCADGui as Gui
    HAS_GUI = bool(getattr(App, "GuiUp", False))
except Exception:
    Gui = None
    HAS_GUI = False


# ==============================================================================
# PARAMETRIC DIMENSIONS (all units in millimeters)
# Target: 1-1/2" Sch 40 pipe (ID 40.89 mm), 30 ft lift (13 psi), 1 GPM, 12V
# ==============================================================================
P = {
    # Reference 1-1/2" Sch 40 casing
    "casing_od": 48.26,
    "casing_id": 40.89,

    # Outer envelope (COTS 1-3/8" OD x 0.065" wall 1018 DOM steel tube)
    "pump_od": 34.93,
    "shell_id": 31.62,

    # COTS 22 mm OD x 1.0 mm wall 316 SS precision honed cylinder liner
    "liner_od": 22.00,
    "liner_id": 20.00,

    # Coil geometry (counter-wound Coils A + and B - in series, 22 AWG)
    "coil_id": 23.60,
    "coil_od": 31.00,
    "coil_len": 50.0,
    "coil_divider_h": 4.0,

    # Plunger: printed magnet can (outer wall + flow tube) glued onto lower head.
    # One Hercules MUU-14X20X4.8 low on the piston (no grit wiper); clearance OD elsewhere.
    # Apex 15x10x5 N48 rings (5+5) slip onto the tube inside the can (not press-fit).
    "piston_od": 19.60,       # 0.20 mm radial clearance in Ø20 liner (non-seal lands)
    "magnet_can_id": 15.40,   # clearance over Ø15 magnets
    "magnet_od": 15.00,       # Apex 15 x 10 x 5 mm N48 ring magnets
    "magnet_id": 10.00,       # as-bought ID; tube OD below is for slip
    "magnet_h": 5.0,
    "magnet_count_per_side": 5,
    "magnet_stack_h": 25.0,   # 5 x 5 mm
    "pole_shoe_h": 10.0,      # 1018 steel radial flux concentrator
    "flow_tube_od": 9.80,     # slip in Ø10 magnet/pole IDs
    "flow_tube_id": 7.80,     # ~1.0 mm PETG wall
    "stroke": 38.0,           # 1.50" stroke (~5.8 Hz for 1 GPM)

    # Axial Z layout (mm, Z=0 at nose tip of bottom sand strainer)
    # No in-pump damper — soft PWM at the surface handles pulsation.
    #   Screen:   0 .. 52
    #   Inlet:    40 .. ~84  (short hex; shoulder at 70, spigot+O-ring below bobbin ledge)
    #   Liner:    86 .. 216  (130 mm clear honed 316 SS bore)
    #   Actuator: 70 .. 234  (164 mm COTS flux shell + potted bobbin w/ M28 ends)
    #   Top Cap:  short collar + 2-barb 1/2" PEX (spigot + M28 into actuator)
    "z_act_bot": 70.0,
    "z_act_top": 234.0,
    "z_liner_bot": 86.0,
    "z_liner_top": 216.0,

    # ISO 68-1 metric threads (M28x2.5 actuator, M30x2.5 strainer)
    # th_clear = extra diametral clearance beyond basic profile for PETG↔PETG pro fit
    "th_act_nom": 28.0,
    "th_pitch": 2.5,
    "th_clear": 0.20,
    "th_screen_nom": 30.0,

    # Flat cable exit notch at actuator top rim
    "cable_slot_w": 6.0,
    "cable_slot_d": 2.6,
}


def set_color(obj, rgb, transparency=0):
    if HAS_GUI and getattr(obj, "ViewObject", None) is not None:
        obj.ViewObject.ShapeColor = rgb
        obj.ViewObject.Transparency = transparency
        try:
            obj.ViewObject.DisplayMode = "Flat Lines"
        except Exception:
            pass


def add_part(doc, group, name, shape, rgb, transparency=0, label=None):
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    if label:
        obj.Label = label
    if group is not None:
        group.addObject(obj)
    set_color(obj, rgb, transparency)
    return obj


def make_revolved_profile(points_rz):
    """Revolve a closed list of (r, z) points 360 deg around Z axis."""
    pts = [App.Vector(r, 0.0, z) for (r, z) in points_rz]
    if (pts[0] - pts[-1]).Length > 1e-6:
        pts.append(pts[0])
    edges = [Part.makeLine(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    wire = Part.Wire(edges)
    face = Part.Face(wire)
    return face.revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)


def make_tube(r_out, r_in, z0, height):
    outer = Part.makeCylinder(r_out, height, App.Vector(0, 0, z0))
    if r_in > 0.0:
        inner = Part.makeCylinder(r_in, height, App.Vector(0, 0, z0))
        return outer.cut(inner)
    return outer


def make_oring(major_r, tube_r, z_center):
    return Part.makeTorus(major_r, tube_r, App.Vector(0, 0, z_center))


def make_gland_oring(r_bore, r_groove, z_center, cs=2.0, flat_half=None):
    """O-ring drawn at installed size in a male radial gland (no CAD clash).

    Real part is still ~cs cross-section; torus is sized to the gland cavity so
    section views show it seated instead of overlapping the bobbin bore.
    """
    depth = r_bore - r_groove
    tube_r = min(cs / 2.0, depth / 2.0)
    if flat_half is not None:
        tube_r = min(tube_r, flat_half)
    tube_r = max(0.40, tube_r - 0.05)  # small clearance vs groove floor/bore
    major_r = (r_groove + r_bore) / 2.0
    return make_oring(major_r, tube_r, z_center)


def iso_metric_radii(d_nom, pitch, external=True, clear_dia=0.20):
    """ISO 68-1 basic radii with PETG↔PETG diametral clearance split across the pair."""
    H = math.sqrt(3.0) / 2.0 * pitch
    if external:
        # Male slightly under basic major (6g-ish + print clearance)
        r_maj = (d_nom - 0.55 * clear_dia) / 2.0
        r_min = r_maj - 5.0 * H / 8.0
    else:
        # Female slightly over basic major (6H-ish + print clearance)
        r_maj = (d_nom + 0.45 * clear_dia) / 2.0
        r_min = r_maj - 5.0 * H / 8.0
    return r_maj, r_min


def make_thread_rings(r_root, r_crest, z0, length, pitch, external=True, phase_offset=0.0,
                      seg_per_turn=36, lead_at_bottom=True, yaw_min=None, yaw_max=None):
    """ISO 68-1 metric 60-deg right-hand helical thread (machine profile).

    Not Part.makeThread (OCC demo junk) — ISO geometry matching FreeCAD Hole:
    crest flat P/8, root flat P/4, 60-deg flanks. Female uses phase_offset=0.5*pitch
    so crests nest in valleys. Fuse onto minor core (male) or major bore (female).
    lead_at_bottom is reserved for a future lead-in chamfer.

    yaw_min/yaw_max (degrees, from +X toward +Y): if set, only keep wedges in that
    yaw window — used for Section_Cutaway (OCC cannot boolean-cut a full helix).
    """
    r_maj = max(r_root, r_crest)
    r_min = min(r_root, r_crest)
    flank_z = 5.0 * pitch / 16.0
    crest_w = pitch / 8.0
    tooth_h = 2.0 * flank_z + crest_w  # 3P/4; remaining P/4 is root flat
    pad = 0.06
    usable = length - tooth_h
    if usable < pitch * 0.2:
        return None

    n_seg = max(3, int(round((usable / pitch) * seg_per_turn)))
    dz = usable / float(n_seg)
    d_ang = 360.0 * (dz / pitch)
    wedge_ang = d_ang * 1.28

    wedges = []
    for i in range(n_seg + 1):
        z_curr = z0 + phase_offset + i * dz
        if z_curr + tooth_h > z0 + length + 1e-6:
            break
        yaw = (i * d_ang) % 360.0
        if yaw_min is not None and yaw_max is not None:
            # Keep wedges whose mid-angle lies in [yaw_min, yaw_max] (Y>=0 => 0..180)
            mid = (yaw + 0.5 * wedge_ang) % 360.0
            if not (yaw_min - 1e-6 <= mid <= yaw_max + 1e-6):
                continue
        if external:
            rz = [
                (r_min - pad, z_curr),
                (r_maj, z_curr + flank_z),
                (r_maj, z_curr + flank_z + crest_w),
                (r_min - pad, z_curr + tooth_h),
            ]
        else:
            rz = [
                (r_maj + pad, z_curr),
                (r_min, z_curr + flank_z),
                (r_min, z_curr + flank_z + crest_w),
                (r_maj + pad, z_curr + tooth_h),
            ]
        pts = [App.Vector(r, 0.0, z) for (r, z) in rz]
        pts.append(pts[0])
        face = Part.Face(Part.makePolygon(pts))
        wedge = face.revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), wedge_ang)
        if i:
            wedge.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), i * d_ang)
        wedges.append(wedge)

    if not wedges:
        return None
    if len(wedges) == 1:
        helix = wedges[0]
    else:
        helix = wedges[0].multiFuse(wedges[1:]).removeSplitter()
        if getattr(helix, "Solids", None) and len(helix.Solids) == 1:
            helix = helix.Solids[0]

    return helix


def fuse_section_threads(half_body, thread_shapes):
    """Fuse pre-clipped hemi-helix threads onto a section half solid."""
    out = half_body
    for th in thread_shapes:
        if th is None:
            continue
        try:
            fused = out.fuse(th)
            if fused is not None and not fused.isNull() and fused.Volume > out.Volume * 0.9:
                out = fused
        except Exception:
            pass
    return out


def printable_ext_oring_groove(r_spigot, r_groove, z_start, z_end, min_flat=1.6):
    """External O-ring groove with 45-deg upper lip so it prints standing without support.

    Returns list of (r, z) points from spigot OD at z_start through groove to
    spigot OD at z_end. Keeps at least min_flat of square groove floor so a
    ~2 mm CS O-ring sits below the chamfer (not shoved into the bore wall).
    """
    depth = r_spigot - r_groove
    z_land = z_start + 0.6
    z_chamfer0 = z_end - depth  # 45 deg upper wall
    if z_chamfer0 < z_land + min_flat:
        z_chamfer0 = z_land + min_flat  # may steepen slightly if groove is short
    return [
        (r_spigot, z_start),
        (r_spigot, z_land),
        (r_groove, z_land),
        (r_groove, z_chamfer0),
        (r_spigot, z_end),
    ]


def gland_flat_center(z_start, z_end, r_spigot, r_groove, min_flat=1.6):
    """Z center of the square floor in printable_ext_oring_groove."""
    depth = r_spigot - r_groove
    z_land = z_start + 0.6
    z_chamfer0 = z_end - depth
    if z_chamfer0 < z_land + min_flat:
        z_chamfer0 = z_land + min_flat
    return 0.5 * (z_land + z_chamfer0)


def make_capsule_slot_cutter(width, height, depth, z0):
    """Stadium/capsule cutter (rounded both ends) for FDM screen openings.

    Extruded along +X from the origin. Semicircle caps let layers close the
    opening without a flat bridge, nose-down or collar-down.
    """
    r = width / 2.0
    straight = max(0.5, height - 2.0 * r)
    z_bot = z0 + r
    z_top = z0 + r + straight
    axis = App.Vector(1, 0, 0)
    bot = Part.makeCylinder(r, depth, App.Vector(0, 0, z_bot), axis)
    top = Part.makeCylinder(r, depth, App.Vector(0, 0, z_top), axis)
    mid = Part.makeBox(depth, width, straight, App.Vector(0, -r, z_bot))
    return bot.fuse(top).fuse(mid)


def cut_wrench_flats(shape, flat_dist, z0, height):
    """Cut two parallel wrench flats on +Y / -Y sides for tool-assisted servicing."""
    big = 60.0
    half = flat_dist / 2.0
    box_pos = Part.makeBox(big, big, height, App.Vector(-big / 2.0, half, z0))
    box_neg = Part.makeBox(big, big, height, App.Vector(-big / 2.0, -half - big, z0))
    return shape.cut(box_pos).cut(box_neg)


def section_half_shape(shape, cut_box):
    """Solid half-cut for Section_Cutaway (Y>=0 kept)."""
    src = shape.Solids[0] if getattr(shape, "Solids", None) and shape.Solids else shape
    half = src.cut(cut_box)
    # Boolean may return a compound; pick the kept (+Y) solid if needed
    if half is not None and not half.isNull():
        cands = list(half.Solids) if getattr(half, "Solids", None) and half.Solids else [half]
        cands = [s for s in cands if s is not None and not s.isNull()
                 and abs(s.Volume) > max(1.0, 0.05 * abs(src.Volume))
                 and s.BoundBox.YMin > -1.0]
        if len(cands) == 1:
            return cands[0]
        if len(cands) > 1:
            cands.sort(key=lambda s: s.Volume, reverse=True)
            return cands[0]
    # Fallback: intersect with a +Y half-box (helps thin shells when cut fails)
    keep_box = Part.makeBox(120.0, 80.0, 500.0, App.Vector(-60.0, -0.02, -50.0))
    try:
        common = src.common(keep_box)
        if (common is not None and not common.isNull()
                and abs(common.Volume) > max(1.0, 0.05 * abs(src.Volume))
                and abs(common.Volume) < 0.95 * abs(src.Volume)
                and common.BoundBox.YMin > -1.0):
            if getattr(common, "Solids", None) and common.Solids:
                return common.Solids[0]
            return common
    except Exception:
        pass
    # Last resort: keep uncut rather than a wireframe tessellation
    return src.copy()


def cut_cross_pin_hole(shape, z, hole_r):
    """Through-hole along +X for a press-fit ball-stop pin (side insertion)."""
    L = 80.0
    cutter = Part.makeCylinder(hole_r, L, App.Vector(-L / 2.0, 0.0, z), App.Vector(1, 0, 0))
    return shape.cut(cutter)


def make_cross_pin(z, length, pin_r):
    """COTS dowel pin centered on axis, spanning ±length/2 along X."""
    return Part.makeCylinder(pin_r, length, App.Vector(-length / 2.0, 0.0, z), App.Vector(1, 0, 0))


def set_tree_visibility(obj, vis):
    """Set Visibility on object + children (App property and ViewObject when present)."""
    try:
        if hasattr(obj, "Visibility"):
            obj.Visibility = vis
    except Exception:
        pass
    if HAS_GUI and getattr(obj, "ViewObject", None) is not None:
        try:
            obj.ViewObject.Visibility = vis
        except Exception:
            pass
    if hasattr(obj, "Group"):
        for child in obj.Group:
            set_tree_visibility(child, vis)


def build_model(doc_name="SandWellPump", save_path=None):
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)

    # Live motion & explode controls at top of Model tree (scrub values with mouse wheel!)
    ctrl = doc.addObject("App::VarSet", "Pump_Controls")
    ctrl.Label = "Pump_Controls (Scroll values to move)"
    ctrl.addProperty("App::PropertyLength", "Plunger_Stroke_mm", "Motion",
                     "Plunger travel along Z: -19 mm (BDC) to +19 mm (TDC)")
    ctrl.addProperty("App::PropertyLength", "CV1_Ball_Lift_mm", "Motion",
                     "Inlet check-valve ball lift: 0 mm (closed) to 2.5 mm (open)")
    ctrl.addProperty("App::PropertyLength", "CV2_Ball_Lift_mm", "Motion",
                     "Piston check-valve ball lift: 0 mm (closed) to 2.5 mm (open)")
    ctrl.addProperty("App::PropertyLength", "Explode_mm", "Assembly",
                     "Axial explode spacing per stage (0 = assembled, 40 = exploded)")
    ctrl.Plunger_Stroke_mm = 0.0
    ctrl.CV1_Ball_Lift_mm = 0.0
    ctrl.CV2_Ball_Lift_mm = 0.0
    ctrl.Explode_mm = 0.0

    # Pre-helix bodies + hemi-helix threads for Section_Cutaway.
    # OCC cannot boolean-cut a full helical thread solid, so the cutaway uses a
    # smooth half-body fused with threads already clipped to Y>=0 (yaw 0..180).
    section_bodies = {}
    section_threads = {}
    _HEMI = {"yaw_min": 0.0, "yaw_max": 180.0}

    g_full = doc.addObject("App::DocumentObjectGroup", "Full_Assembly")
    g_ref = doc.addObject("App::DocumentObjectGroup", "Well_Reference")
    g_ref.Label = "00_Well_Reference"
    g_cap = doc.addObject("App::Part", "Top_Cap_Assembly")
    g_cap.Label = "01_Top_Cap_Assembly"
    g_act = doc.addObject("App::Part", "Actuator_Cartridge")
    g_act.Label = "02_Actuator_Cartridge"
    g_plg = doc.addObject("App::Part", "Plunger_Assembly")
    g_plg.Label = "03_Plunger_Assembly"
    g_inl = doc.addObject("App::Part", "Inlet_CheckValve_Assembly")
    g_inl.Label = "04a_Inlet_CheckValve_Assembly"
    g_scr = doc.addObject("App::Part", "Sand_Strainer_Assembly")
    g_scr.Label = "04b_Sand_Strainer_Assembly"
    for sub in (g_ref, g_cap, g_act, g_plg, g_inl, g_scr):
        g_full.addObject(sub)
    g_bot = g_inl
    g_sec = doc.addObject("App::DocumentObjectGroup", "Section_Cutaway")

    # Material palette (R, G, B in 0..1)
    C_PVC = (0.85, 0.88, 0.92)
    C_PRINT_PETG = (0.18, 0.48, 0.72)      # 3D-printed PETG/ASA housings
    C_PRINT_ACCENT = (0.24, 0.56, 0.78)    # 3D-printed coil bobbin
    C_PRINT_ORANGE = (0.92, 0.45, 0.12)    # accent (unused currently; was retainer sleeves)
    C_STEEL = (0.36, 0.39, 0.43)           # 1018 DOM steel flux shell / pole
    C_SS316 = (0.76, 0.78, 0.81)           # 316 stainless steel tubing/pins
    C_COPPER_A = (0.82, 0.45, 0.18)        # Coil A (+)
    C_COPPER_B = (0.68, 0.34, 0.13)        # Coil B (-)
    C_MAGNET = (0.86, 0.87, 0.90)          # N48 nickel-plated ring magnets
    C_URETHANE = (0.86, 0.70, 0.22)        # Hercules MUU urethane U-seal
    C_VITON = (0.14, 0.14, 0.16)           # Viton O-rings, balls, bumpers
    C_CABLE = (0.92, 0.45, 0.08)           # 14/2 submersible pump cable
    C_MESH = (0.64, 0.68, 0.72)            # 100-mesh 316 SS wire cloth

    r_od = P["pump_od"] / 2.0              # 17.465 mm
    r_shell_in = P["shell_id"] / 2.0       # 15.81 mm
    r_liner_out = P["liner_od"] / 2.0      # 11.00 mm
    r_liner_in = P["liner_id"] / 2.0       # 10.00 mm

    # Thread radii (M28x2.5 nominal, 0.25 mm print clearance, 1.15 mm tooth height)
    # ISO M28x2.5 — (r_maj, r_min). Male uses crest=maj/root=min; female root=maj/crest=min.
    r_th_ext_crest, r_th_ext_root = iso_metric_radii(
        P["th_act_nom"], P["th_pitch"], external=True, clear_dia=P["th_clear"])
    r_th_in_root, r_th_in_crest = iso_metric_radii(
        P["th_act_nom"], P["th_pitch"], external=False, clear_dia=P["th_clear"])
    r_oring_bore = 13.00                   # 26.0 mm smooth O-ring sealing bore
    r_gland = 11.30                        # groove floor (~15% squeeze on 2 mm CS vs Ø26 bore)
    # Spigot must slip past female M28 crests before male threads engage
    # (female crest ID ≈ 25.38 → Ø25.0 gives ~0.38 mm diametral clearance).
    r_spigot = 12.50

    # ISO M30x2.5 strainer
    r_scr_ext_crest, r_scr_ext_root = iso_metric_radii(
        P["th_screen_nom"], P["th_pitch"], external=True, clear_dia=P["th_clear"])
    r_scr_in_root, r_scr_in_crest = iso_metric_radii(
        P["th_screen_nom"], P["th_pitch"], external=False, clear_dia=P["th_clear"])

    # Well casing is intentionally NOT added as solid geometry: an opaque Sch 40
    # tube surrounds the pump and is all you see when visibility defaults on.
    # Clearance is still audited vs P["casing_id"] (1-1/2" Sch 40 = 40.89 mm ID).
    g_ref.Label = "00_Well_Reference (1-1/2 Sch40 ID 40.89 — no solid, see audit)"

    # ==========================================================================
    # 02. ACTUATOR CARTRIDGE (potted COTS tubes + 3D-printed bobbin)
    # ==========================================================================
    z_act0 = P["z_act_bot"]                # 70.0
    z_act1 = P["z_act_top"]                # 234.0
    z_lin0 = P["z_liner_bot"]              # 86.0
    z_lin1 = P["z_liner_top"]              # 216.0

    # COTS 1-3/8" OD x 0.065" wall 1018 DOM steel flux shell (164 mm)
    # Small notch at top rim (+X) lets the potted 2-wire cable exit into the well annulus
    flux_shell = make_tube(r_od, r_shell_in, z_act0, z_act1 - z_act0)
    rim_notch = Part.makeBox(4.0, P["cable_slot_w"], 7.0,
                             App.Vector(r_od - 3.0, -P["cable_slot_w"] / 2.0, z_act1 - 6.5))
    flux_shell = flux_shell.cut(rim_notch)
    add_part(doc, g_act, "Outer_Steel_Flux_Shell", flux_shell, C_STEEL,
             label="COTS 1-3/8x0.065 1018 DOM Steel Flux Shell")

    # COTS 22 mm OD x 1.0 mm wall 316 SS honed cylinder liner (130 mm)
    ss_liner = make_tube(r_liner_out, r_liner_in, z_lin0, z_lin1 - z_lin0)
    add_part(doc, g_act, "SS316_Cylinder_Liner", ss_liner, C_SS316,
             label="COTS 22x1mm 316 SS Cylinder Liner (20.0mm ID)")

    # Coil A (+) upper and Coil B (-) lower; divider keeps same offset from actuator bottom
    z_div_c = z_act0 + 89.5                # was 171.5 @ act_bot=82
    z_div0 = z_div_c - 2.0
    z_div1 = z_div_c + 2.0
    z_coilB0 = z_div0 - P["coil_len"]
    z_coilA1 = z_div1 + P["coil_len"]

    coil_a = make_tube(P["coil_od"] / 2.0, P["coil_id"] / 2.0, z_div1, P["coil_len"])
    coil_b = make_tube(P["coil_od"] / 2.0, P["coil_id"] / 2.0, z_coilB0, P["coil_len"])
    add_part(doc, g_act, "Coil_A_Upper_Plus", coil_a, C_COPPER_A,
             label="Coil A (+) 22 AWG Potted Winding")
    add_part(doc, g_act, "Coil_B_Lower_Minus", coil_b, C_COPPER_B,
             label="Coil B (-) 22 AWG Counter-Wound Series")

    # 3D-printed Coil Bobbin — print standing on Z (bottom collar on bed).
    # Coil-pocket ceilings and the bottom liner ledge use 45-deg chamfers (no support).
    r_coil = P["coil_id"] / 2.0
    r_bob_od = r_shell_in - 0.08
    coil_ceil_h = r_bob_od - r_coil          # 45 deg: Δz = Δr
    r_liner_seat = r_liner_out + 0.08
    liner_ledge_h = r_oring_bore - r_liner_seat
    bobbin_pts = [
        (r_th_in_root, z_act0),
        (r_bob_od, z_act0),
        (r_bob_od, z_coilB0),
        (r_coil, z_coilB0),
        (r_coil, z_div0 - coil_ceil_h),      # Coil B ceiling starts here
        (r_bob_od, z_div0),                  # 45 deg into divider
        (r_bob_od, z_div1),
        (r_coil, z_div1),                    # Coil A floor (upward face — OK)
        (r_coil, z_coilA1 - coil_ceil_h),
        (r_bob_od, z_coilA1),                # 45 deg Coil A ceiling
        (r_bob_od, z_act1),
        (r_th_in_root, z_act1),
        # Internal profile descending top collar -> O-ring bore -> liner seat -> bottom collar
        (r_th_in_root, z_act1 - 11.5),
        (r_oring_bore, z_act1 - 11.5),
        (r_oring_bore, z_lin1),              # Top liner stop (upward seat — OK)
        (r_liner_seat, z_lin1),
        (r_liner_seat, z_lin0),
        (r_oring_bore, z_lin0 - liner_ledge_h),  # 45 deg underside of bottom liner ledge
        (r_oring_bore, z_act0 + 10.0),
        (r_th_in_root, z_act0 + 10.0),
    ]
    bobbin = make_revolved_profile(bobbin_pts)

    # Potted strain-relief cable exit boss on +X side of top bobbin flange
    wire_boss = Part.makeBox(3.0, 5.4, 7.0, App.Vector(r_od - 2.6, -2.7, z_act1 - 6.0))
    od_clip = Part.makeCylinder(r_od - 0.05, 16.0, App.Vector(0, 0, z_act1 - 8.0))
    bobbin = bobbin.fuse(wire_boss.common(od_clip))

    # Solid cutaway uses pre-helix body + hemi threads (OCC boolean fails on full helix)
    section_bodies["Coil_Bobbin_Threaded_Core"] = bobbin.copy()

    # Internal M28x2.5 threads (offset by +0.5*pitch relative to male threads for clean meshing!)
    th_bot_in = make_thread_rings(r_th_in_root, r_th_in_crest, z_act0, 9.5, P["th_pitch"],
                                  external=False, phase_offset=0.5 * P["th_pitch"])
    th_top_in = make_thread_rings(r_th_in_root, r_th_in_crest, z_act1 - 11.0, 10.5, P["th_pitch"],
                                  external=False, phase_offset=0.5 * P["th_pitch"])
    section_threads["Coil_Bobbin_Threaded_Core"] = [
        make_thread_rings(r_th_in_root, r_th_in_crest, z_act0, 9.5, P["th_pitch"],
                          external=False, phase_offset=0.5 * P["th_pitch"], **_HEMI),
        make_thread_rings(r_th_in_root, r_th_in_crest, z_act1 - 11.0, 10.5, P["th_pitch"],
                          external=False, phase_offset=0.5 * P["th_pitch"], **_HEMI),
    ]
    if th_bot_in:
        bobbin = bobbin.fuse(th_bot_in)
    if th_top_in:
        bobbin = bobbin.fuse(th_top_in)

    add_part(doc, g_act, "Coil_Bobbin_Threaded_Core", bobbin, C_PRINT_ACCENT,
             label="3D-Printed Coil Bobbin w/ Potted M28 Threaded Collars")

    # Soft Viton stroke bumper rings seated cleanly inside ends of 316 SS liner
    bumper_bot = make_tube(r_liner_in - 0.05, 7.0, z_lin0 + 0.5, 3.0)       # Z = 98.5..101.5
    bumper_top = make_tube(r_liner_in - 0.05, 7.0, z_lin1 - 3.5, 3.0)       # Z = 224.5..227.5
    add_part(doc, g_act, "Bumper_Lower_Viton", bumper_bot, C_VITON, label="COTS Viton Lower Stroke Bumper")
    add_part(doc, g_act, "Bumper_Upper_Viton", bumper_top, C_VITON, label="COTS Viton Upper Stroke Bumper")

    # ==========================================================================
    # 03. PLUNGER ASSEMBLY
    # Printed magnet can slips into head sockets (glue); deck traps magnet stack.
    # One low MUU (no grit wiper); clearance OD elsewhere. No SS sleeve / wear band.
    # Pole shoe centered on coil divider.
    # ==========================================================================
    z_p0 = z_act0 + 39.0                              # mid-stroke piston tip
    z_pole0 = z_div_c - P["pole_shoe_h"] / 2.0
    z_mag_bot0 = z_pole0 - P["magnet_stack_h"]        # 141.5 — magnet seat floor in head
    z_mag_top0 = z_pole0 + P["pole_shoe_h"]           # 176.5
    z_mag_top1 = z_mag_top0 + P["magnet_stack_h"]     # 201.5
    r_pis = P["piston_od"] / 2.0                      # 9.80 (Ø19.60 clearance land)
    r_can_id = P["magnet_can_id"] / 2.0               # 7.70 (Ø15.40)
    r_mag = P["magnet_od"] / 2.0                      # 7.50
    r_tube = P["flow_tube_od"] / 2.0                  # 4.90
    r_tube_id = P["flow_tube_id"] / 2.0               # 3.90
    r_mag_id = P["magnet_id"] / 2.0                   # 5.00
    n_mag = int(P["magnet_count_per_side"])
    mag_h = P["magnet_h"]
    can_top_t = 2.0                                   # top deck thickness
    socket_d = 5.0                                    # can walls slip into head
    # Radial budget Ø15 magnet → Ø19.60 land is tight. Split the overlap:
    # 1.00 mm head lip + 0.10 mm glue slip + ~1.00 mm can insert wall.
    lip_t = 1.00                                      # printable head outer socket lip
    glue_r = 0.10                                     # radial slip for epoxy
    r_sock = r_pis - lip_t                            # head socket ID
    r_insert = r_sock - glue_r                        # necked can OD in socket
    r_tube_sock = r_tube + 0.08                       # head bore around tube OD
    z_seat = z_mag_bot0                               # magnet floor / socket bottom
    z_rim = z_seat + socket_d                         # 145.5 — head rim / can steps to full OD
    # Deck underside traps stack (was +2 mm gap); tiny print clearance only
    z_deck = z_mag_top1 + 0.20                        # 201.7
    z_can_top = z_deck + can_top_t                    # 203.7

    # CV2 + single low MUU: seal in former wiper zone; pin above the groove.
    ball_r = 3.175
    ball_lift = 2.5
    pin_r = 1.00                        # COTS Ø2.0 mm 316 SS dowel
    pin_hole_r = 0.92                   # printed undersize for PETG press-fit
    # Hercules MUU-14X20X4.8: groove Ø14.00 × width 5.30 in Ø20 bore
    z_ucup0 = z_p0 + 2.0                              # 123.0 — short lead-in above tip
    z_ucup1 = z_ucup0 + 5.30                          # 128.3
    z_cv2_ball = z_p0 + 5.5                           # closed on seat, inside head
    z_cv2_pin = z_cv2_ball + ball_r + ball_lift       # above MUU, below magnet-seat floor

    # Individual Apex 15x10x5 N48 rings (10-pack). Alternate shade so rings read separately.
    C_MAGNET_B = (0.72, 0.74, 0.78)
    for i in range(n_mag):
        z_i = z_mag_bot0 + i * mag_h
        rgb = C_MAGNET if (i % 2 == 0) else C_MAGNET_B
        add_part(doc, g_plg, "Magnet_Lower_%d" % (i + 1),
                 make_tube(r_mag, r_mag_id, z_i, mag_h), rgb,
                 label="COTS 15x10x5mm N48 Ring (lower %d/%d, S-dn/N-up)" % (i + 1, n_mag))
    for i in range(n_mag):
        z_i = z_mag_top0 + i * mag_h
        rgb = C_MAGNET if (i % 2 == 0) else C_MAGNET_B
        add_part(doc, g_plg, "Magnet_Upper_%d" % (i + 1),
                 make_tube(r_mag, r_mag_id, z_i, mag_h), rgb,
                 label="COTS 15x10x5mm N48 Ring (upper %d/%d, N-dn/S-up)" % (i + 1, n_mag))

    pole_shoe = make_tube(r_mag, r_mag_id, z_pole0, P["pole_shoe_h"])
    add_part(doc, g_plg, "Center_Steel_Pole_Shoe", pole_shoe, C_STEEL,
             label="1018 Steel Radial Flux Pole Shoe (15x10x10mm)")

    # 3D-printed Lower Piston Head: CV2 + low MUU + slip-in sockets for magnet can.
    # Can outer wall + flow tube glue into 5 mm deep sockets; magnets seat on z_seat floor.
    z_seat_oring = z_p0 + 2.5                         # 123.5
    piston_pts = [
        (2.40, z_p0),        # Seat orifice ~4.8 mm ID (< ball)
        (9.50, z_p0),
        (r_pis, z_p0 + 0.8),
        (r_pis, z_ucup0),    # Lead-in land
        (7.00, z_ucup0),     # MUU groove floor Ø14
        (7.00, z_ucup1),
        (r_pis, z_ucup1),
        (r_pis, z_rim),      # OD up to rim (outer lip of can socket)
        (r_sock, z_rim),     # into outer-wall annular socket
        (r_sock, z_seat),
        (r_can_id, z_seat),  # magnet seat floor (outer)
        (r_tube_sock, z_seat),
        (r_tube_sock, z_seat - socket_d),  # tube socket down into head (no upward post)
        (r_tube_id, z_seat - socket_d),
        (r_tube_id, z_ucup1 + 2.0),
        (4.20, z_ucup1 + 2.0),
        (4.20, z_seat_oring + 1.5),  # Ball chamber (~8.4 mm ID)
        (3.40, z_seat_oring + 0.5),  # O-ring seat pocket
        (3.40, z_seat_oring - 0.5),
        (2.40, z_seat_oring - 0.5),
    ]
    piston_head = make_revolved_profile(piston_pts)
    piston_head = cut_cross_pin_hole(piston_head, z_cv2_pin, pin_hole_r)
    add_part(doc, g_plg, "Plunger_Lower_Piston_Head", piston_head, C_PRINT_PETG,
             label="3D-Printed Piston Head (CV2 + MUU + can glue sockets)")

    # Hercules MUU-14X20X4.8 — sole pressure seal, low on piston. Symmetrical → either way up.
    z_seal0 = z_ucup0 + (5.30 - 4.8) / 2.0             # 0.25 mm axial float each side
    z_seal1 = z_seal0 + 4.8
    ucup_pts = [
        (7.05, z_seal0 + 0.25),
        (9.95, z_seal0 + 0.25),
        (10.00, z_seal1 - 0.25),
        (9.15, z_seal1 - 0.25),          # OD lip
        (8.95, z_seal0 + 2.0),
        (8.05, z_seal0 + 2.0),           # heel
        (7.85, z_seal1 - 0.25),
        (7.05, z_seal1 - 0.25),          # ID lip
    ]
    add_part(doc, g_plg, "Urethane_UCup_Seal_MUU_14x20x4_8", make_revolved_profile(ucup_pts),
             C_URETHANE, label="Hercules MUU-14X20X4.8 Urethane Symmetrical U-Seal")

    # CV2: drop ball in from above, then press Ø2 mm pin through from the side (above MUU)
    add_part(doc, g_plg, "CV2_Seat_ORing", make_oring(2.90, 0.70, z_seat_oring), C_VITON,
             label="COTS ~6x1.5mm Viton O-Ring Seat (CV2)")
    add_part(doc, g_plg, "CV2_Viton_Ball_6_35mm", Part.makeSphere(ball_r, App.Vector(0, 0, z_cv2_ball)), C_VITON,
             label="COTS 1/4 in (6.35mm) Viton Ball (CV2)")
    add_part(doc, g_plg, "CV2_Stop_Pin",
             make_cross_pin(z_cv2_pin, 19.5, pin_r), C_SS316,
             label="COTS Ø2x19.5mm 316 SS Press-Fit Ball-Stop Pin (CV2)")

    # Printed magnet can: outer wall + flow tube slip 5 mm into head sockets, then full OD.
    # Deck underside at stack top traps magnets/shoe. Glue the socket lands.
    # Assembly: load magnets onto tube → slip can into head sockets → glue.
    z_can0 = z_seat + 0.05                            # hairline above seat floor
    z_tube0 = z_seat - socket_d + 0.15                # tube slips down into head socket
    can_pts = [
        (r_tube_id, z_tube0),
        (r_tube, z_tube0),                           # tube into head tube-socket
        (r_tube, z_deck),                            # tube up to deck underside
        (r_can_id, z_deck),                          # traps magnet stack
        (r_can_id, z_can0),                          # outer-wall ID
        (r_insert, z_can0),                          # necked OD in socket
        (r_insert, z_rim),
        (r_pis, z_rim),                              # step out flush with head OD
        (r_pis, z_can_top),
        (r_tube_id, z_can_top),                      # top deck to bore
        (r_tube_id, z_tube0),
    ]
    add_part(doc, g_plg, "Plunger_Magnet_Can", make_revolved_profile(can_pts), C_PRINT_PETG,
             transparency=25,
             label="3D-Printed Magnet Can (slip-in glue sockets; traps magnet stack)")

    # ==========================================================================
    # 04. INLET CHECK-VALVE HOUSING & SCREW-ON SAND STRAINER
    # ==========================================================================
    # Short hex; modest stem below ball; pin stays in solid hex above strainer threads.
    # Spigot tip stays below bobbin liner-ledge cone. Print standing on Z.
    z_inlet_bot = 48.0
    z_collar1 = z_inlet_bot + 10.0                    # 58 — ~4 turns M30x2.5
    z_inlet_spigot_top = z_act0 + 13.9                # 83.9 — below bobbin ledge
    z_inlet_gr0, z_inlet_gr1 = z_act0 + 10.0, z_act0 + 13.0  # leave tip for 45° lead
    # Seat ~5.5 mm above orifice; pin ≥4 mm above collar into hex OD
    z_cv1_seat = z_inlet_bot + 5.5                    # 53.5
    z_cv1_ball = z_cv1_seat + 3.0                     # 56.5
    z_cv1_pin = z_cv1_ball + ball_r + ball_lift       # ~62.2 (hex starts at 58)
    z_bore0 = z_cv1_pin + 2.0                         # liner-bore start above pin
    inlet_pts = [
        (2.40, z_inlet_bot),  # Inlet orifice ~4.8 mm ID (< 1/4" ball)
        (r_scr_ext_root, z_inlet_bot),
        (r_scr_ext_root, z_collar1),
        (r_od, z_collar1),    # Full OD wrench-flat body (short hex to shoulder)
        (r_od, z_act0),
        (r_th_ext_root, z_act0),
        (r_th_ext_root, z_inlet_gr0),
    ]
    inlet_pts += printable_ext_oring_groove(r_spigot, r_gland, z_inlet_gr0, z_inlet_gr1)
    z_inlet_oring = gland_flat_center(z_inlet_gr0, z_inlet_gr1, r_spigot, r_gland)
    # 45° tip lead past female crests (spigot OD already clears; tip eases start)
    inlet_pts += [
        (r_spigot, z_inlet_spigot_top - 0.80),
        (r_spigot - 0.80, z_inlet_spigot_top),
        (10.00, z_inlet_spigot_top),  # 20.0 mm ID → liner
        (10.00, z_bore0),
        # 45 deg cone from 20 mm bore down into open ball chamber
        (4.20, z_bore0 - (10.00 - 4.20)),
        (4.20, z_cv1_seat + 1.0),
        (3.40, z_cv1_seat + 0.5),
        (3.40, z_cv1_seat - 0.5),
        (2.40, z_cv1_seat - 0.5),
    ]
    inlet_housing = make_revolved_profile(inlet_pts)
    inlet_housing = cut_wrench_flats(inlet_housing, 31.0, z_collar1 + 1.0, max(z_act0 - z_collar1 - 2.0, 8.0))
    inlet_housing = cut_cross_pin_hole(inlet_housing, z_cv1_pin, pin_hole_r)
    section_bodies["Inlet_CheckValve_Housing"] = inlet_housing.copy()

    th_inlet_top = make_thread_rings(r_th_ext_root, r_th_ext_crest, z_act0, 9.5, P["th_pitch"], external=True)
    th_inlet_bot = make_thread_rings(r_scr_ext_root, r_scr_ext_crest, z_inlet_bot + 0.5, 9.8, P["th_pitch"], external=True)
    section_threads["Inlet_CheckValve_Housing"] = [
        make_thread_rings(r_th_ext_root, r_th_ext_crest, z_act0, 9.5, P["th_pitch"],
                          external=True, **_HEMI),
        make_thread_rings(r_scr_ext_root, r_scr_ext_crest, z_inlet_bot + 0.5, 9.8, P["th_pitch"],
                          external=True, **_HEMI),
    ]
    if th_inlet_top:
        inlet_housing = inlet_housing.fuse(th_inlet_top)
    if th_inlet_bot:
        inlet_housing = inlet_housing.fuse(th_inlet_bot)

    add_part(doc, g_bot, "Inlet_CheckValve_Housing", inlet_housing, C_PRINT_PETG,
             label="3D-Printed Inlet Check-Valve Housing (1/4 in CV1)")

    add_part(doc, g_bot, "Inlet_Housing_ORing",
             make_gland_oring(r_oring_bore, r_gland, z_inlet_oring, cs=2.0, flat_half=0.80),
             C_VITON, label="COTS ~24x2mm Viton Housing Seal O-Ring (in gland)")
    add_part(doc, g_bot, "CV1_Seat_ORing", make_oring(2.90, 0.70, z_cv1_seat), C_VITON,
             label="COTS ~6x1.5mm Viton O-Ring Seat (CV1)")
    add_part(doc, g_bot, "CV1_Viton_Ball_6_35mm", Part.makeSphere(ball_r, App.Vector(0, 0, z_cv1_ball)), C_VITON,
             label="COTS 1/4 in (6.35mm) Viton Ball (CV1)")
    add_part(doc, g_bot, "CV1_Stop_Pin",
             make_cross_pin(z_cv1_pin, 34.9, pin_r), C_SS316,
             label="COTS Ø2x34.9mm 316 SS Press-Fit Ball-Stop Pin (CV1)")

    # 3D-printed Screw-On Sand Strainer Basket (collar mates raised inlet threads).
    # Collar-down or nose-down OK — openings are capsules, not rectangles.
    collar_pts = [
        (r_scr_in_root, z_inlet_bot),
        (r_od, z_inlet_bot),
        (r_od, z_collar1),
        (r_scr_in_root, z_collar1),
    ]
    screen_frame = make_revolved_profile(collar_pts)
    nose_pts = [
        (0.01, 0.0),
        (6.0, 2.0),
        (13.0, 7.0),
        (16.8, 12.5),
        (16.8, 15.0),
        (13.8, 15.0),
        (10.0, 9.5),
        (0.01, 5.5),
    ]
    screen_frame = screen_frame.fuse(make_revolved_profile(nose_pts))

    # Screen shell up to inlet collar; 6 capsule intake slots
    z_shell0 = 14.0
    z_shell1 = z_inlet_bot
    screen_shell = make_tube(16.8, 13.8, z_shell0, z_shell1 - z_shell0)
    slot_w = 7.0
    slot_h = min(18.0, (z_shell1 - z_shell0) - 6.0)
    slot_z0 = z_shell0 + 2.0
    for k in range(6):
        slot = make_capsule_slot_cutter(slot_w, slot_h, 22.0, slot_z0)
        slot.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), k * 60.0)
        screen_shell = screen_shell.cut(slot)
    screen_frame = screen_frame.fuse(screen_shell)
    section_bodies["Sand_Strainer_Basket"] = screen_frame.copy()

    th_scr_in = make_thread_rings(r_scr_in_root, r_scr_in_crest, z_inlet_bot + 0.5, 9.8, P["th_pitch"],
                                  external=False, phase_offset=0.5 * P["th_pitch"])
    section_threads["Sand_Strainer_Basket"] = [
        make_thread_rings(r_scr_in_root, r_scr_in_crest, z_inlet_bot + 0.5, 9.8, P["th_pitch"],
                          external=False, phase_offset=0.5 * P["th_pitch"], **_HEMI),
    ]
    if th_scr_in:
        screen_frame = screen_frame.fuse(th_scr_in)

    add_part(doc, g_scr, "Sand_Strainer_Basket", screen_frame, C_PRINT_PETG,
             label="3D-Printed Screw-On Sand Strainer Basket")
    add_part(doc, g_scr, "Sand_Screen_100Mesh_SS",
             make_tube(17.1, 16.6, 14.5, z_inlet_bot - 15.0), C_MESH, transparency=45,
             label="COTS 100-Mesh 316 SS Wire Cloth Sleeve")

    # ==========================================================================
    # 01. TOP CAP — support-free spigot-down (45° shoulder bevel + 2-barb 1/2" PEX)
    # Print standing on Z: spigot/threads on bed, PEX barb up. All overhangs ≤ 45°.
    # ==========================================================================
    z_cap0 = z_lin1 + 1.0                             # open bore just above liner
    # 45° underside flare from M28 thread root to full OD (eliminates flat cantilever)
    z_cap_od0 = z_act1 + (r_od - r_th_ext_root)       # ≈ 239.1
    z_cap_collar = z_cap_od0 + 7.0                    # 7 mm OD band for eye/wrench
    z_cap_cone1 = z_cap_collar + (r_od - 8.0)         # 45° to barb stem
    # 2-barb PEX stem
    z_barb0 = z_cap_cone1 + (8.0 - 5.30)
    z_crest1 = z_barb0 + 1.4
    z_valley1 = z_crest1 + 2.5
    z_crest2 = z_valley1 + 2.0
    z_cap_tip = z_crest2 + 3.5
    # 45° tip lead + Ø25.0 spigot (clears female M28 crests into Ø26 O-ring bore)
    cap_pts = [
        (5.10, z_cap0),
        (r_spigot - 0.80, z_cap0),
        (r_spigot, z_cap0 + 0.80),
    ]
    # Groove after lead-in; floor length keeps ~2 mm CS under 45° upper lip
    z_cap_gr0, z_cap_gr1 = z_cap0 + 1.0, z_cap0 + 4.9
    cap_pts += printable_ext_oring_groove(r_spigot, r_gland, z_cap_gr0, z_cap_gr1)
    z_cap_oring = gland_flat_center(z_cap_gr0, z_cap_gr1, r_spigot, r_gland)
    cap_pts += [
        (r_spigot, z_cap0 + 5.9),
        (r_th_ext_root, z_cap0 + 5.9),
        (r_th_ext_root, z_act1),
        (r_od, z_cap_od0),    # 45° underside bevel (support-free spigot-down)
        (r_od, z_cap_collar),
        (8.0, z_cap_cone1),
        (5.30, z_barb0),
        (6.05, z_crest1),     # crest 1 (12.1 mm OD for 1/2" PEX)
        (6.05, z_crest1 + 1.0),
        (5.30, z_valley1),
        (6.05, z_crest2),     # crest 2
        (6.05, z_crest2 + 1.0),
        (5.45, z_cap_tip),
        (4.60, z_cap_tip),    # 9.2 mm bore (ASTM F1807 1/2" PEX ID)
        (4.60, z_act1 + 2.0),
        (5.10, z_cap0 + 11.0),
    ]
    top_cap = make_revolved_profile(cap_pts)
    # Run wrench flats cleanly out both 45° cones (no flat horizontal roof)
    top_cap = cut_wrench_flats(top_cap, 31.0, z_act1, (z_cap_collar - z_act1) + 4.0)

    # Cable exit notch on +X rim — extends out upper 45° cone (no flat ceiling)
    cap_wire_notch = Part.makeBox(P["cable_slot_d"] + 2.0, P["cable_slot_w"],
                                  (z_cap_collar - z_act1) + 6.0,
                                  App.Vector(r_od - P["cable_slot_d"], -P["cable_slot_w"] / 2.0, z_act1 - 0.5))
    top_cap = top_cap.cut(cap_wire_notch)

    # Chordal lanyard eye in the OD collar: breaks out on ±Y, stays inside OD.
    eye_r_hole = 2.5                     # Ø5 cord hole
    eye_wall_out = 3.0                   # radial meat between hole and pump OD
    eye_x = -(r_od - eye_r_hole - eye_wall_out)
    eye_z = z_cap_od0 + 3.5              # centered in full-OD collar
    chord_half = math.sqrt(max(r_od * r_od - eye_x * eye_x, 1.0))
    hole_len = 2.0 * chord_half + 6.0
    lug_hole = Part.makeCylinder(
        eye_r_hole, hole_len,
        App.Vector(eye_x, -hole_len / 2.0, eye_z),
        App.Vector(0, 1, 0),
    )
    top_cap = top_cap.cut(lug_hole)
    section_bodies["Top_Cap_Integral_PEX_Barb"] = top_cap.copy()

    th_cap = make_thread_rings(r_th_ext_root, r_th_ext_crest, z_act1 - 11.0, 10.5, P["th_pitch"], external=True)
    section_threads["Top_Cap_Integral_PEX_Barb"] = [
        make_thread_rings(r_th_ext_root, r_th_ext_crest, z_act1 - 11.0, 10.5, P["th_pitch"],
                          external=True, **_HEMI),
    ]
    if th_cap:
        top_cap = top_cap.fuse(th_cap)

    add_part(doc, g_cap, "Top_Cap_Integral_PEX_Barb", top_cap, C_PRINT_PETG,
             label="3D-Printed Top Cap w/ Integral 1/2 in PEX Barb + Lanyard Eye")
    add_part(doc, g_cap, "Top_Cap_ORing",
             make_gland_oring(r_oring_bore, r_gland, z_cap_oring, cs=2.0, flat_half=0.80),
             C_VITON, label="COTS Viton Top Cap Seal O-Ring")

    # COTS flat 2-wire cable exits actuator rim notch into well annulus beside PEX
    c_x = r_od + 0.9
    c_len = 55.0
    c_left = Part.makeCylinder(1.1, c_len, App.Vector(c_x, -1.3, z_act1 - 6.0))
    c_right = Part.makeCylinder(1.1, c_len, App.Vector(c_x, 1.3, z_act1 - 6.0))
    c_web = Part.makeBox(2.2, 2.6, c_len, App.Vector(c_x - 1.1, -1.3, z_act1 - 6.0))
    cable = c_web.fuse(c_left).fuse(c_right)
    add_part(doc, g_act, "Submersible_Cable_14_2", cable, C_CABLE,
             label="COTS Flat 2-Wire Submersible Cable (Well Annulus Run)")

    doc.recompute()

    # Bind live motion & explode expressions to Full_Assembly subassemblies
    g_cap.setExpression("Placement.Base.z", "Pump_Controls.Explode_mm")
    g_plg.setExpression("Placement.Base.z", "Pump_Controls.Plunger_Stroke_mm")
    g_inl.setExpression("Placement.Base.z", "-Pump_Controls.Explode_mm")
    g_scr.setExpression("Placement.Base.z", "-2 * Pump_Controls.Explode_mm")
    doc.getObject("CV1_Viton_Ball_6_35mm").setExpression("Placement.Base.z", "Pump_Controls.CV1_Ball_Lift_mm")
    doc.getObject("CV2_Viton_Ball_6_35mm").setExpression("Placement.Base.z", "Pump_Controls.CV2_Ball_Lift_mm")

    # Build toggleable solid capped half-section cutaway mirroring the same movable subassemblies
    keep_whole = {
        "CV1_Viton_Ball_6_35mm",
        "CV2_Viton_Ball_6_35mm",
        "CV1_Stop_Pin",
        "CV2_Stop_Pin",
        "Submersible_Cable_14_2",
    }
    cut_box = Part.makeBox(120.0, 80.0, 500.0, App.Vector(-60.0, -80.0, -50.0))

    sec_sub_map = [
        (g_cap, "Sec_01_Top_Cap", "Pump_Controls.Explode_mm"),
        (g_act, "Sec_02_Actuator", None),
        (g_plg, "Sec_03_Plunger", "Pump_Controls.Plunger_Stroke_mm"),
        (g_inl, "Sec_04a_Inlet_CheckValve", "-Pump_Controls.Explode_mm"),
        (g_scr, "Sec_04b_Sand_Strainer", "-2 * Pump_Controls.Explode_mm"),
    ]
    source_parts = []
    sec_count = 0
    for src_grp, sec_name, expr in sec_sub_map:
        s_part = doc.addObject("App::Part", sec_name)
        g_sec.addObject(s_part)
        if expr:
            s_part.setExpression("Placement.Base.z", expr)
        for o in src_grp.Group:
            if not o.isDerivedFrom("Part::Feature"):
                continue
            source_parts.append(o)
            rgb = o.ViewObject.ShapeColor[:3] if (HAS_GUI and getattr(o, "ViewObject", None)) else (0.7, 0.7, 0.7)
            transp = o.ViewObject.Transparency if (HAS_GUI and getattr(o, "ViewObject", None)) else 0
            if o.Name == "Plunger_Magnet_Can" and transp == 0:
                transp = 25
            if o.Name in keep_whole:
                sec_shape = o.Shape.copy()
            else:
                # Smooth half-body, then fuse hemi-helix threads (full helix won't cut)
                src_shape = section_bodies.get(o.Name, o.Shape)
                sec_shape = section_half_shape(src_shape, cut_box)
                if o.Name in section_threads:
                    sec_shape = fuse_section_threads(sec_shape, section_threads[o.Name])
            so = add_part(doc, s_part, "Sec_" + o.Name, sec_shape, rgb, transparency=transp,
                          label="Section: " + o.Label)
            if o.Name == "CV1_Viton_Ball_6_35mm":
                so.setExpression("Placement.Base.z", "Pump_Controls.CV1_Ball_Lift_mm")
            elif o.Name == "CV2_Viton_Ball_6_35mm":
                so.setExpression("Placement.Base.z", "Pump_Controls.CV2_Ball_Lift_mm")
            sec_count += 1

    doc.recompute()

    # Automated dimensional & clearance audit (full assembly parts only)
    all_pump_objs = source_parts
    max_r = 0.0
    z_min, z_max = 1e9, -1e9
    for o in all_pump_objs:
        if o.Name == "Submersible_Cable_14_2":
            continue  # annulus run — not part of rigid pump OD envelope
        bb = o.Shape.BoundBox
        r_bb = max(abs(bb.XMin), abs(bb.XMax), abs(bb.YMin), abs(bb.YMax))
        if r_bb > max_r:
            max_r = r_bb
        z_min = min(z_min, bb.ZMin)
        z_max = max(z_max, bb.ZMax)

    summary = {
        "document": doc.Name,
        "part_count": len(all_pump_objs),
        "section_part_count": sec_count,
        "pump_max_od_mm": round(max_r * 2.0, 2),
        "well_id_mm": P["casing_id"],
        "radial_clearance_mm": round((P["casing_id"] - max_r * 2.0) / 2.0, 2),
        "total_length_mm": round(z_max - z_min, 1),
        "total_length_in": round((z_max - z_min) / 25.4, 2),
        "stroke_mm": P["stroke"],
        "bore_mm": P["liner_id"],
    }

    # Visibility: set App Visibility (survives headless save) + ViewObject when GUI is up.
    # Default = Section_Cutaway on, Full_Assembly off (cutaway is the working view).
    set_tree_visibility(g_full, False)
    set_tree_visibility(g_sec, True)
    set_tree_visibility(g_ref, False)
    if HAS_GUI:
        try:
            Gui.ActiveDocument.ActiveView.viewIsometric()
            Gui.SendMsgToActiveView("ViewFit")
        except Exception:
            pass

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        # Never post-process the zip — that corrupts FreeCAD's archive format.
        doc.saveAs(save_path)
        summary["saved_path"] = save_path

    return doc, summary


if __name__ == "__main__":
    out_fcstd = "/home/sfeldma/Work/sandwellpump/cad/sand_well_pump.FCStd"
    _, info = build_model("SandWellPump", save_path=out_fcstd)
    print("BUILD SUMMARY:", info)
