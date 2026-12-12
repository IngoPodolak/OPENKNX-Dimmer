"""Frontplatine: Platzierung + Ebenen, Export für Autorouter."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from place_front import build, W, H, XC

F, B, I1, I2, I3, I4 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def make(stage="route"):
    bd = build()
    b = bd.b
    bd.rules(clearance=0.13, track=0.15, via_d=0.2, via_s=0.45)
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
        # TESTEN (U101.19) fest zur Massefläche unter dem Chip führen (wird nach dem SES-Import wieder eingesetzt)
        u = b.FindFootprintByReference("U101")
        p19 = [p for p in u.Pads() if p.GetNumber() == "19"][0].GetPosition()
        ep = [p for p in u.Pads() if p.GetNetname() == "GND" and p.GetSize().x > pcbnew.FromMM(1)][0].GetPosition()
        t = pcbnew.PCB_TRACK(b); t.SetStart(p19); t.SetEnd(pcbnew.VECTOR2I(p19.x, ep.y)); t.SetWidth(pcbnew.FromMM(0.2))
        t.SetLayer(B); t.SetNet(b.FindNet("GND")); t.SetLocked(True); b.Add(t)
        from pcbtool import fanout
        print("Fanout", fanout(bd, {"GND", "+3V3"}, 0.2, 0.45, 0.15))
    T = pcbnew.F_SilkS
    for i, x in enumerate(XC, 1):
        bd.text(str(i), x, 2.0, 0.9, T)
    bd.text("KNX", 6.4, 1.6, 0.8, T)
    bd.text("PROG", 5.0, 15.6, 0.6, T)
    bd.text("BOOT", 10.4, 30.8, 0.6, T)
    bd.text("RESET", 10.4, 8.4, 0.6, T)
    bd.text("NETZ", 95.25, 2.0, 0.7, T)
    bd.text("HAND", 95.25, 15.6, 0.7, T)
    bd.text("OpenKNX Controllerfront  LED-Dimmer 12x  V2.0", 60.0, 33.6, 0.9, T)
    return bd


if __name__ == "__main__":
    bd = make()
    bd.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "front_pre.kicad_pcb"))
    print("ok")
