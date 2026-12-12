import sys, itertools, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
fps = list(b.GetFootprints())
n = 0
for a, c in itertools.combinations(fps, 2):
    for L in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        A, C = a.GetCourtyard(L), c.GetCourtyard(L)
        if A.OutlineCount() == 0 or C.OutlineCount() == 0:
            continue
        if A.Collide(C.Outline(0)) or C.Collide(A.Outline(0)):
            n += 1
            print("Overlap", a.GetReference(), c.GetReference(), "B" if L == pcbnew.B_CrtYd else "F")
# THT-Pins gegen SMD auf Unterseite
for f in fps:
    for p in f.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            for g in fps:
                if g is f or not g.IsFlipped():
                    continue
                C = g.GetCourtyard(pcbnew.B_CrtYd)
                if C.OutlineCount() and C.Collide(p.GetPosition()):
                    n += 1
                    print("THT-Pin in Unterseiten-Bauteil", f.GetReference(), p.GetNumber(), g.GetReference())
print("total", n)
