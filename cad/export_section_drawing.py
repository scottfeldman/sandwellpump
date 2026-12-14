#!/usr/bin/env python3
"""Export a colored 2D XZ cross-section PDF of SandWellPump with part callouts.

Run inside FreeCAD (Gui or Cmd) OR: FreeCAD dumps JSON, then this script
renders the PDF when executed as plain Python with --render <json>.
"""
from __future__ import annotations

import json
import math
import os
import sys

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(OUT_DIR, "section_drawing_data.json")
PDF_PATH = os.path.join(OUT_DIR, "sand_well_pump_section.pdf")

# Fallback RGB when ViewObject colors are unavailable (headless extract)
RGB = {
    "Top_Cap_Integral_PEX_Barb": (0.18, 0.48, 0.72),
    "Top_Cap_ORing": (0.14, 0.14, 0.16),
    "Outer_Steel_Flux_Shell": (0.36, 0.39, 0.43),
    "SS316_Cylinder_Liner": (0.76, 0.78, 0.81),
    "Coil_A_Upper_Plus": (0.82, 0.45, 0.18),
    "Coil_B_Lower_Minus": (0.68, 0.34, 0.13),
    "Coil_Bobbin_Threaded_Core": (0.24, 0.56, 0.78),
    "Bumper_Lower_Viton": (0.14, 0.14, 0.16),
    "Bumper_Upper_Viton": (0.14, 0.14, 0.16),
    "Submersible_Cable_14_2": (0.92, 0.45, 0.08),
    "Center_Steel_Pole_Shoe": (0.36, 0.39, 0.43),
    "Plunger_Lower_Piston_Head": (0.18, 0.48, 0.72),
    "Plunger_Magnet_Can": (0.18, 0.48, 0.72),
    "Urethane_UCup_Seal_MUU_14x20x4_8": (0.86, 0.70, 0.22),
    "CV2_Seat_ORing": (0.14, 0.14, 0.16),
    "CV2_Viton_Ball_6_35mm": (0.14, 0.14, 0.16),
    "CV2_Stop_Pin": (0.76, 0.78, 0.81),
    "Inlet_CheckValve_Housing": (0.18, 0.48, 0.72),
    "Inlet_Housing_ORing": (0.14, 0.14, 0.16),
    "CV1_Seat_ORing": (0.14, 0.14, 0.16),
    "CV1_Viton_Ball_6_35mm": (0.14, 0.14, 0.16),
    "CV1_Stop_Pin": (0.76, 0.78, 0.81),
    "Sand_Strainer_Basket": (0.18, 0.48, 0.72),
    "Sand_Screen_100Mesh_SS": (0.64, 0.68, 0.72),
}
for _i in range(1, 6):
    RGB["Magnet_Lower_%d" % _i] = (0.86, 0.87, 0.90) if _i % 2 else (0.72, 0.74, 0.78)
    RGB["Magnet_Upper_%d" % _i] = (0.86, 0.87, 0.90) if _i % 2 else (0.72, 0.74, 0.78)

# Short callout names (balloon legend)
SHORT = {
    "Top_Cap_Integral_PEX_Barb": "Top cap + 1/2\" PEX barb (PETG)",
    "Top_Cap_ORing": "Top-cap Viton O-ring",
    "Outer_Steel_Flux_Shell": "1018 DOM flux shell",
    "SS316_Cylinder_Liner": "316 SS cylinder liner",
    "Coil_A_Upper_Plus": "Coil A (+) upper",
    "Coil_B_Lower_Minus": "Coil B (−) lower",
    "Coil_Bobbin_Threaded_Core": "Coil bobbin (PETG, M28)",
    "Bumper_Lower_Viton": "Lower Viton stroke bumper",
    "Bumper_Upper_Viton": "Upper Viton stroke bumper",
    "Submersible_Cable_14_2": "14/2 submersible cable",
    "Center_Steel_Pole_Shoe": "1018 steel pole shoe (15×10×10)",
    "Plunger_Lower_Piston_Head": "Piston head + CV2 (PETG)",
    "Plunger_Magnet_Can": "Magnet can wall + flow tube (PETG)",
    "Urethane_UCup_Seal_MUU_14x20x4_8": "MUU-14×20×4.8 urethane U-seal",
    "CV2_Seat_ORing": "CV2 Viton seat O-ring",
    "CV2_Viton_Ball_6_35mm": "CV2 1/4\" Viton ball",
    "CV2_Stop_Pin": "CV2 Ø2 mm SS ball-stop pin",
    **{"Magnet_Lower_%d" % i: "Lower N48 ring %d/5 (15×10×5)" % i for i in range(1, 6)},
    **{"Magnet_Upper_%d" % i: "Upper N48 ring %d/5 (15×10×5)" % i for i in range(1, 6)},
    "Inlet_CheckValve_Housing": "Inlet CV1 housing (PETG)",
    "Inlet_Housing_ORing": "Inlet housing Viton O-ring",
    "CV1_Seat_ORing": "CV1 Viton seat O-ring",
    "CV1_Viton_Ball_6_35mm": "CV1 1/4\" Viton ball",
    "CV1_Stop_Pin": "CV1 Ø2 mm SS ball-stop pin",
    "Sand_Strainer_Basket": "Sand strainer basket (PETG)",
    "Sand_Screen_100Mesh_SS": "100-mesh 316 SS screen",
}

# Paint large envelopes first so small internals stay visible
PAINT_ORDER = [
    "Outer_Steel_Flux_Shell",
    "Sand_Strainer_Basket",
    "Inlet_CheckValve_Housing",
    "Coil_Bobbin_Threaded_Core",
    "Top_Cap_Integral_PEX_Barb",
    "SS316_Cylinder_Liner",
    "Coil_B_Lower_Minus",
    "Coil_A_Upper_Plus",
    "Sand_Screen_100Mesh_SS",
    "Submersible_Cable_14_2",
    "Plunger_Magnet_Can",
    "Center_Steel_Pole_Shoe",
    *[("Magnet_Lower_%d" % i) for i in range(1, 6)],
    *[("Magnet_Upper_%d" % i) for i in range(1, 6)],
    "Plunger_Lower_Piston_Head",
    "Urethane_UCup_Seal_MUU_14x20x4_8",
    "Bumper_Lower_Viton",
    "Bumper_Upper_Viton",
    "CV2_Stop_Pin",
    "CV1_Stop_Pin",
    "CV2_Viton_Ball_6_35mm",
    "CV1_Viton_Ball_6_35mm",
    "CV2_Seat_ORing",
    "CV1_Seat_ORing",
    "Top_Cap_ORing",
    "Inlet_Housing_ORing",
]


def _discretize_wire_xz(wire, deflection=0.08):
    """Sample wire edges into an (x,z) polyline (handles circles/arcs)."""
    pts = []
    edges = list(getattr(wire, "OrderedEdges", None) or wire.Edges)
    for edge in edges:
        try:
            samples = edge.discretize(Deflection=deflection)
        except Exception:
            try:
                samples = edge.discretize(NumberOfPoints=48)
            except Exception:
                samples = [v.Point for v in edge.Vertexes]
        for p in samples:
            pts.append((round(p.x, 4), round(p.z, 4)))
    if len(pts) < 3:
        return None
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) > 1e-3:
        pts.append(pts[0])
    cleaned = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1]) > 1e-3:
            cleaned.append(p)
    if len(cleaned) < 4:
        return None
    return cleaned


def _wire_xz_loops(shape):
    """Return list of closed (x,z) loops from a near-Y=0 slice of shape."""
    loops = []
    wires = []
    # Exact Y=0 fails on some threaded solids; try a few offsets
    for y in (0.0, 0.02, -0.02, 0.05):
        try:
            wires = shape.slice(App.Vector(0, 1, 0), y)
        except Exception:
            wires = []
        if wires:
            break
    if not wires:
        try:
            import Part
            slab = Part.makeBox(80.0, 0.2, 320.0, App.Vector(-40.0, -0.1, -20.0))
            common = shape.common(slab)
            if not common.isNull() and common.Volume > 1e-9:
                for face in common.Faces:
                    for w in face.Wires:
                        wires.append(w)
        except Exception:
            return loops

    for w in wires:
        cleaned = _discretize_wire_xz(w)
        if cleaned:
            loops.append(cleaned)
    return loops


def extract_from_freecad():
    import FreeCAD as App  # noqa: F401 — used by _wire_xz_loops via global
    global App
    import FreeCAD as _App
    App = _App

    doc = App.ActiveDocument
    if doc is None:
        raise RuntimeError("No active FreeCAD document")

    full = doc.getObject("Full_Assembly")
    if full is None:
        raise RuntimeError("Full_Assembly not found")

    parts = []
    for obj in full.Group:
        # App::Part containers
        children = obj.Group if hasattr(obj, "Group") else [obj]
        for o in children:
            if not o.isDerivedFrom("Part::Feature"):
                continue
            if o.Shape is None or o.Shape.isNull():
                continue
            vo = getattr(o, "ViewObject", None)
            if o.Name in RGB:
                rgb = list(RGB[o.Name])
            elif vo is not None:
                rgb = list(vo.ShapeColor[:3])
            else:
                rgb = [0.7, 0.7, 0.7]
            loops = _wire_xz_loops(o.Shape)
            if not loops:
                continue
            # Attachment: rightmost sample near mid-height of the part
            z_mid = 0.5 * (o.Shape.BoundBox.ZMin + o.Shape.BoundBox.ZMax)
            candidates = []
            for loop in loops:
                for x, z in loop:
                    candidates.append((x, z))
            if not candidates:
                continue
            # Prefer points close to mid-Z on the +X side
            right = [p for p in candidates if p[0] >= 0]
            pool = right if right else candidates
            pool.sort(key=lambda p: (abs(p[1] - z_mid), -p[0]))
            attach = list(pool[0])
            # Nudge slightly outward for leader clearance
            if attach[0] >= 0:
                attach[0] += 0.3
            else:
                attach[0] -= 0.3
            parts.append({
                "name": o.Name,
                "label": o.Label,
                "short": SHORT.get(o.Name, o.Label),
                "rgb": [round(c, 4) for c in rgb],
                "loops": loops,
                "attach": [round(attach[0], 3), round(attach[1], 3)],
                "zmin": round(o.Shape.BoundBox.ZMin, 2),
                "zmax": round(o.Shape.BoundBox.ZMax, 2),
            })

    # Stable callout order: bottom → top by attach Z
    parts_sorted = sorted(parts, key=lambda p: p["attach"][1])
    for i, p in enumerate(parts_sorted, start=1):
        p["callout"] = i

    data = {
        "title": "Sand Well Pump — Axial Cross-Section (XZ)",
        "subtitle": "Colors match FreeCAD model · Mid-stroke · Scale approximate",
        "units": "mm",
        "parts": parts_sorted,
    }
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f)
    print("WROTE", JSON_PATH, "parts", len(parts_sorted))
    return JSON_PATH


def render_pdf(json_path=JSON_PATH, pdf_path=PDF_PATH):
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl-sandwell")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Polygon
    from matplotlib.lines import Line2D

    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    parts = data["parts"]
    by_name = {p["name"]: p for p in parts}

    # Figure: tall portrait, section left-center, legend right
    fig = plt.figure(figsize=(11, 17), dpi=150)
    fig.patch.set_facecolor("#f7f5f0")

    ax = fig.add_axes([0.06, 0.06, 0.48, 0.88])  # section
    ax.set_facecolor("#eef2f5")
    ax.set_aspect("equal")
    ax.set_xlabel("X (mm)", fontsize=8)
    ax.set_ylabel("Z (mm)", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.axvline(0, color="#9aa3ad", lw=0.4, ls="--", zorder=0)
    ax.grid(True, which="major", color="#d5dde4", lw=0.3)

    # Paint order
    order = [n for n in PAINT_ORDER if n in by_name]
    order += [p["name"] for p in parts if p["name"] not in order]

    for name in order:
        p = by_name[name]
        rgb = p["rgb"]
        edge = tuple(max(0, c - 0.18) for c in rgb)
        for loop in p["loops"]:
            poly = Polygon(
                loop, closed=True, facecolor=rgb, edgecolor=edge,
                linewidth=0.35, alpha=0.95, zorder=2,
            )
            ax.add_patch(poly)

    # Bounds
    all_x, all_z = [], []
    for p in parts:
        for loop in p["loops"]:
            for x, z in loop:
                all_x.append(x)
                all_z.append(z)
    xmin, xmax = min(all_x), max(all_x)
    zmin, zmax = min(all_z), max(all_z)
    pad_x = max(8, (xmax - xmin) * 0.15)
    pad_z = max(8, (zmax - zmin) * 0.03)
    ax.set_xlim(xmin - pad_x - 28, xmax + pad_x + 8)
    ax.set_ylim(zmin - pad_z, zmax + pad_z)

    # Leaders / balloons — stack on both sides with Z collision avoidance
    left_x = xmin - 20
    right_x = xmax + 8
    # Assign sides: outer envelopes left, internals right-ish by radius
    spaced = []
    min_gap = max(4.5, (zmax - zmin) / 55.0)
    used_l, used_r = [], []

    def _place(z_list, z_desired):
        z = z_desired
        for _ in range(80):
            if all(abs(z - u) >= min_gap for u in z_list):
                z_list.append(z)
                return z
            # push up, then down
            z = z_desired + (len(z_list) % 2 * 2 - 1) * (1 + len(z_list) // 2) * (min_gap * 0.55)
        z_list.append(z_desired)
        return z_desired

    for p in parts:
        n = p["callout"]
        ax0, az = p["attach"]
        # Outer shell / bobbin / housings → left; fine internals → right
        outerish = p["name"] in {
            "Outer_Steel_Flux_Shell", "Coil_Bobbin_Threaded_Core", "Coil_A_Upper_Plus",
            "Coil_B_Lower_Minus", "Inlet_CheckValve_Housing", "Sand_Strainer_Basket",
            "Top_Cap_Integral_PEX_Barb", "Sand_Screen_100Mesh_SS", "Submersible_Cable_14_2",
            "SS316_Cylinder_Liner",
        }
        side_right = not outerish
        tx = right_x if side_right else left_x
        if ax0 < 0:
            ax0 = abs(ax0)
        bz = _place(used_r if side_right else used_l, az)
        ax.plot([ax0, (ax0 + tx) * 0.5, tx], [az, az, bz], color="#222", lw=0.45, zorder=5)
        circ = plt.Circle((tx, bz), 2.15, facecolor="white", edgecolor="#111", lw=0.7, zorder=6)
        ax.add_patch(circ)
        ax.text(tx, bz, str(n), ha="center", va="center", fontsize=5.5, fontweight="bold", zorder=7)

    ax.set_title(data["title"], fontsize=11, pad=8, fontweight="bold")

    # Legend panel
    axl = fig.add_axes([0.56, 0.06, 0.40, 0.88])
    axl.set_xlim(0, 1)
    axl.set_ylim(0, 1)
    axl.axis("off")
    axl.set_facecolor("#f7f5f0")

    axl.text(0.0, 0.985, "PART CALL-OUTS", fontsize=11, fontweight="bold", va="top")
    axl.text(0.0, 0.955, data["subtitle"], fontsize=7, color="#444", va="top")
    axl.text(
        0.0, 0.925,
        "Section plane: Y = 0 (through axis)  ·  Units: mm",
        fontsize=7, color="#555", va="top",
    )

    # Color swatch + number + name
    n_parts = len(parts)
    y0 = 0.90
    dy = min(0.028, 0.88 / max(n_parts, 1))
    for p in parts:
        y = y0 - (p["callout"] - 1) * dy
        if y < 0.04:
            break
        rgb = p["rgb"]
        axl.add_patch(
            FancyBboxPatch(
                (0.00, y - dy * 0.35), 0.045, dy * 0.7,
                boxstyle="round,pad=0.002,rounding_size=0.006",
                facecolor=rgb, edgecolor="#333", linewidth=0.4,
            )
        )
        axl.text(0.055, y, f"{p['callout']:2d}", fontsize=7, fontweight="bold",
                 va="center", fontfamily="monospace")
        axl.text(0.12, y, p["short"], fontsize=6.5, va="center")

    # Title block
    axl.add_patch(
        FancyBboxPatch(
            (0.0, 0.005), 0.98, 0.055,
            boxstyle="square,pad=0",
            facecolor="#fff", edgecolor="#333", linewidth=0.6,
        )
    )
    axl.text(0.02, 0.042, "SAND WELL PUMP", fontsize=8, fontweight="bold", va="top")
    axl.text(0.02, 0.022, "≤30 ft / 12 V / ~1 GPM · 1-1/2\" Sch 40 fit", fontsize=6, va="top", color="#333")
    axl.text(0.98, 0.022, "DWG: SECTION-XZ", fontsize=6, ha="right", va="top", color="#555")

    fig.savefig(pdf_path, format="pdf", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print("WROTE", pdf_path)
    return pdf_path


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--render":
        src = sys.argv[2] if len(sys.argv) >= 3 else JSON_PATH
        render_pdf(src, PDF_PATH)
        return
    # FreeCAD path
    extract_from_freecad()
    # Try render inside FreeCAD if matplotlib exists
    try:
        render_pdf()
    except Exception as e:
        print("Render deferred:", e)
        print("Run: python3 export_section_drawing.py --render")


if __name__ == "__main__":
    main()
