"""mv.py ein aus REF x y rot [n1=NETZ n2=NETZ]  -> Bauteil versetzen (Platinen-mm), Pad-Netze setzen, Pad-Lagen ausgeben"""
import sys, pcbnew
src, out, ref, x, y, rot = sys.argv[1:7]
b = pcbnew.LoadBoard(src); fp = b.FindFootprintByReference(ref)
fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(float(x) + 100), pcbnew.FromMM(float(y) + 100)))
fp.SetOrientationDegrees(float(rot))
for a in sys.argv[7:]:
    n, net = a.split("="); fp.FindPadByNumber(n).SetNet(b.FindNet(net))
for p in fp.Pads():
    print(ref, p.GetNumber(), p.GetNetname(), round(pcbnew.ToMM(p.GetPosition().x) - 100, 2), round(pcbnew.ToMM(p.GetPosition().y) - 100, 2))
b.Save(out)
