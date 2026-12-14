"""Rebuild sand_well_pump.FCStd with Section_Cutaway visible (needs FreeCAD GUI / xvfb)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import FreeCAD as App
import FreeCADGui as Gui
import build_pump_model as m

SAVE = "/home/sfeldma/Work/sandwellpump/cad/sand_well_pump.FCStd"


def set_tree_vis(obj, vis):
    if getattr(obj, "ViewObject", None) is not None:
        obj.ViewObject.Visibility = vis
    if hasattr(obj, "Group"):
        for child in obj.Group:
            set_tree_vis(child, vis)


doc, summary = m.build_model("SandWellPump", save_path=None)
print("BUILT", summary)

g_sec = doc.getObject("Section_Cutaway")
g_full = doc.getObject("Full_Assembly")
g_well = doc.getObject("Well_Reference")
set_tree_vis(g_full, False)
set_tree_vis(g_sec, True)
if g_well is not None:
    set_tree_vis(g_well, False)

# Hide any leftover well casing by name
for o in doc.Objects:
    if "Well" in o.Name or "Casing" in o.Name:
        if getattr(o, "ViewObject", None) is not None:
            o.ViewObject.Visibility = False

Gui.SendMsgToActiveView("ViewFit")
doc.saveAs(SAVE)
print("SAVED", SAVE)

vis = sum(
    1
    for o in doc.Objects
    if getattr(o, "ViewObject", None) is not None and o.ViewObject.Visibility
)
print("VISIBLE_OBJECTS", vis)
App.closeDocument(doc.Name)
