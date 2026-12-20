"""Rebuild pump model with real GuiDocument visibility, then save and exit."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import FreeCAD as App
import FreeCADGui as Gui
import build_pump_model as m

SAVE = "/home/sfeldma/Work/sandwellpump/cad/sand_well_pump.FCStd"


def set_vis(obj, vis):
    if obj is None:
        return
    try:
        if hasattr(obj, "Visibility"):
            obj.Visibility = vis
    except Exception:
        pass
    if getattr(obj, "ViewObject", None) is not None:
        obj.ViewObject.Visibility = vis
    if hasattr(obj, "Group"):
        for child in obj.Group:
            set_vis(child, vis)


# Close only our project docs if already open
for name in list(App.listDocuments().keys()):
    if "SandWell" in name or "sand_well" in name.lower():
        App.closeDocument(name)

doc, summary = m.build_model("SandWellPump", save_path=None)
print("BUILT", summary["part_count"], "parts")

# Section cutaway on, full assembly off (working view)
set_vis(doc.getObject("Full_Assembly"), False)
set_vis(doc.getObject("Section_Cutaway"), True)
set_vis(doc.getObject("Well_Reference"), False)
well = doc.getObject("Well_Casing_1_5in_Sch40")
if well and well.ViewObject:
    well.ViewObject.Visibility = False
    if hasattr(well, "Visibility"):
        well.Visibility = False

# Double-check key solids are shown
for n in (
    "Top_Cap_Integral_PEX_Barb",
    "Coil_Bobbin_Threaded_Core",
    "Inlet_CheckValve_Housing",
    "Sand_Strainer_Basket",
    "Outer_Steel_Flux_Shell",
):
    o = doc.getObject(n)
    if o:
        set_vis(o, True)

# Avoid ViewFit / activeView — hangs under QT_QPA_PLATFORM=offscreen
doc.saveAs(SAVE)
print("SAVED", SAVE)

vis = []
for o in doc.Objects:
    vo = getattr(o, "ViewObject", None)
    if vo is not None and vo.Visibility:
        if o.Name.startswith("Origin") or "Axis" in o.Name or "Plane" in o.Name:
            continue
        vis.append(o.Name)
print("VISIBLE", len(vis))
for n in vis:
    print(" ", n)

App.closeDocument(doc.Name)
print("DONE")
Gui.getMainWindow().close() if hasattr(Gui, "getMainWindow") else None
