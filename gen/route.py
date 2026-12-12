"""DSN-Export -> Freerouting -> SES-Import."""
import sys, subprocess, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew

def route(pcb_in, pcb_out, passes=40, threads=2, timeout=7000):
    b = pcbnew.LoadBoard(pcb_in)
    dsn = pcb_out.replace(".kicad_pcb", ".dsn")
    ses = pcb_out.replace(".kicad_pcb", ".ses")
    ok = pcbnew.ExportSpecctraDSN(b, dsn)
    print("DSN", ok, dsn)
    cmd = ["xvfb-run", "-a", "java", "-jar", os.environ.get("FREEROUTING_JAR", "freerouting-1.9.0.jar"), "-de", dsn, "-do", ses, "-mp", str(passes)]
    print(" ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    print(r.stdout[-3000:], r.stderr[-2000:])
    return ses

if __name__ == "__main__":
    route(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 40)
