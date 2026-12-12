"""Minimaler SES-Import (Specctra Session) für KiCad 7 per pcbnew."""
import re, pcbnew

LAYERS = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu,
          "In3.Cu": pcbnew.In3_Cu, "In4.Cu": pcbnew.In4_Cu}


def tokenize(s):
    return re.findall(r'\(|\)|"[^"]*"|[^\s()]+', s)


def parse(tokens):
    stack, cur = [], []
    for t in tokens:
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done = cur
            cur = stack.pop()
            cur.append(done)
        else:
            cur.append(t.strip('"'))
    return cur[0]


def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            yield c


def import_ses(board, path, dedupe=False):
    seen_v = {(round(v.GetPosition().x / 20000), round(v.GetPosition().y / 20000)) for v in board.GetTracks() if v.GetClass() == "PCB_VIA"}
    seen_t = set()
    for t in board.GetTracks():
        if t.GetClass() == "PCB_TRACK":
            a, b = t.GetStart(), t.GetEnd()
            seen_t.add((t.GetLayer(), min((a.x//1000, a.y//1000), (b.x//1000, b.y//1000)), max((a.x//1000, a.y//1000), (b.x//1000, b.y//1000))))
    tree = parse(tokenize(open(path).read()))
    routes = next(find(tree, "routes"))
    res = next(find(routes, "resolution"))
    scale = {"um": 1000, "mil": 25400, "mm": 1000000}[res[1]] / float(res[2])   # -> nm
    nets = {n.GetNetname(): n for n in board.GetNetInfo().NetsByNetcode().values()}
    # Viadurchmesser aus library_out
    vias = {}
    for lib in find(routes, "library_out"):
        for ps in find(lib, "padstack"):
            name = ps[1]
            m = re.search(r"_(\d+):(\d+)_um", name)
            if m:
                vias[name] = (int(m.group(1)) * 1000, int(m.group(2)) * 1000)
    nt = ns = 0
    for netw in find(routes, "network_out"):
        for net in find(netw, "net"):
            ni = nets.get(net[1])
            for w in find(net, "wire"):
                for path in find(w, "path"):
                    layer, width = LAYERS[path[1]], int(float(path[2]) * scale)
                    pts = [(float(path[i]) * scale, -float(path[i + 1]) * scale) for i in range(3, len(path) - 1, 2)]
                    for a, b in zip(pts, pts[1:]):
                        key = (layer, min((int(a[0])//1000, int(a[1])//1000), (int(b[0])//1000, int(b[1])//1000)),
                               max((int(a[0])//1000, int(a[1])//1000), (int(b[0])//1000, int(b[1])//1000)))
                        if dedupe and key in seen_t:
                            continue
                        t = pcbnew.PCB_TRACK(board)
                        t.SetStart(pcbnew.VECTOR2I(int(a[0]), int(a[1])))
                        t.SetEnd(pcbnew.VECTOR2I(int(b[0]), int(b[1])))
                        t.SetWidth(width)
                        t.SetLayer(layer)
                        if ni:
                            t.SetNet(ni)
                        board.Add(t)
                        nt += 1
            for v in find(net, "via"):
                d, dr = vias.get(v[1], (600000, 300000))
                pk = (round(float(v[2]) * scale / 20000), round(-float(v[3]) * scale / 20000))
                if dedupe and pk in seen_v:
                    continue
                via = pcbnew.PCB_VIA(board)
                via.SetPosition(pcbnew.VECTOR2I(int(float(v[2]) * scale), int(-float(v[3]) * scale)))
                via.SetWidth(d)
                via.SetDrill(dr)
                if ni:
                    via.SetNet(ni)
                board.Add(via)
                seen_v.add(pk)
                ns += 1
    return nt, ns
