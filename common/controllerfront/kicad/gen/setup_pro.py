"""Netzklassen und Regeln in das von pcbnew gespeicherte Projekt eintragen: setup_pro.py <kicad_pro>"""
import json, sys
p = sys.argv[1]
d = json.load(open(p))
d["board"]["design_settings"]["rules"]["min_copper_edge_clearance"] = 0.3
d["board"]["design_settings"]["rules"]["min_hole_clearance"] = 0.25
base = d["net_settings"]["classes"][0]
def cls(name, clr, tw, vd, vdr):
    c = dict(base); c.update({"name": name, "clearance": clr, "track_width": tw, "via_diameter": vd, "via_drill": vdr})
    return c
d["net_settings"]["classes"] = [cls("Default", 0.15, 0.2, 0.6, 0.3), cls("PWR", 0.2, 0.4, 0.6, 0.3)]
d["net_settings"]["netclass_patterns"] = [{"netclass": "PWR", "pattern": x} for x in
                                          ["+5V", "+3V3", "VBUS", "KNX+", "3V3_*", "5V_BCU", "DVDD"]]
sev = d["board"]["design_settings"].setdefault("rule_severities", {})
for k in ("lib_footprint_issues", "lib_footprint_mismatch", "text_height", "silk_overlap", "silk_over_copper", "silk_edge_clearance"):
    sev[k] = "ignore"
json.dump(d, open(p, "w"), indent=2)
print("ok", p)
