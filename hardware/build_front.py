"""Frontplatine: Platzierung + Ebenen, Export für Autorouter."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from place_front import build, W, H
from place_power import XS

F, B, I1, I2, I3, I4 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def make(stage="route"):
    bd = build()
    b = bd.b
    bd.rules(clearance=0.15, track=0.2, via_d=0.3, via_s=0.55)
    # 6 Lagen: F Signal | In1 GND | In2 Signal | In3 Signal | In4 +3V3 | B Signal
    b.SetLayerType(I1, pcbnew.LT_POWER)
    b.SetLayerType(I2, pcbnew.LT_SIGNAL)
    b.SetLayerType(I3, pcbnew.LT_SIGNAL)
    b.SetLayerType(I4, pcbnew.LT_POWER)
    m = 0.4
    bd.zone(rect(m, m, W - m, H - m), I1, "GND", clearance=0.25, name="GND_PLANE")
    bd.zone(rect(m, m, W - m, H - m), I4, "+3V3", clearance=0.25, name="3V3_PLANE")
    if stage != "route":
        bd.zone(rect(m, m, W - m, H - m), F, "GND", clearance=0.25, full=False, name="GND_TOP")
        bd.zone(rect(m, m, W - m, H - m), B, "GND", clearance=0.25, full=False, name="GND_BOT")
    else:
        e = 0.6
        for pts in (rect(0, 0, W, e), rect(0, H - e, W, H), rect(0, 0, e, H), rect(W - e, 0, W, H)):
            bd.keepout(pts, (F, B, I1, I2, I3, I4), tracks=True, vias=True, name="EDGE")
    if stage == "route":
        from pcbtool import fanout
        print("Fanout", fanout(bd, {"GND", "+3V3"}, 0.3, 0.55, 0.2))
    T = pcbnew.F_SilkS
    for i, x in enumerate(XS, 1):
        bd.text(str(i), x, 8.0, 0.8, T)
    bd.text("PROG", 3.6, 19.6, 0.7, T)
    bd.text("LED-DIMMER 12x  Front  V1.2", 51.4, 21.0, 1.0, T)
    return bd


if __name__ == "__main__":
    bd = make()
    bd.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "front_pre.kicad_pcb"))
    print("ok")
