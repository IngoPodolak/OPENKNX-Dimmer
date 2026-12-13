#!/bin/bash
# Verdrahtung mit Freerouting 1.9 (https://github.com/freerouting/freerouting/releases, Pfad in FREEROUTING_JAR)
# route.sh <projektordner>
set -e
cd "$(dirname "$0")/.."
P=${1%/}; N=$(basename $P); B=$P/$N.kicad_pcb
FR=${FREEROUTING_JAR:-$HOME/tools/freerouting.jar}
python3 gen/setup_pro.py $P/$N.kicad_pro
python3 gen/fanout.py $B
W0=$(python3 -c "import pcbnew;b=pcbnew.LoadBoard('$B');print(pcbnew.ToMM(b.GetBoardEdgesBoundingBox().GetRight()))")
H0=$(python3 -c "import pcbnew;b=pcbnew.LoadBoard('$B');print(pcbnew.ToMM(b.GetBoardEdgesBoundingBox().GetBottom()))")
W1=$(python3 -c "print($W0+1)"); WM=$(python3 -c "print($W0-0.6)"); HM=$(python3 -c "print($H0-0.6)"); H1=$(python3 -c "print($H0+1)")
KEEP="-1,-1,$W1,0.6;-1,$HM,$W1,$H1;-1,-1,0.6,$H1;$WM,-1,$W1,$H1" python3 gen/route_step.py export $B /tmp/$N.dsn "*" 2>/dev/null
rm -f /tmp/$N.ses
timeout ${FRTIME:-1500} xvfb-run -a java -jar $FR -de /tmp/$N.dsn -do /tmp/$N.ses -mp ${PASSES:-30} -mt ${FRMT:-1} > /tmp/$N.fr.log 2>&1 || true
test -f /tmp/$N.ses || { echo "Freerouting ohne Ergebnis, siehe /tmp/$N.fr.log"; exit 1; }
python3 gen/route_step.py import $B /tmp/$N.ses 2>/dev/null
W=$(python3 -c "import pcbnew;b=pcbnew.LoadBoard('$B');bb=b.GetBoardEdgesBoundingBox();print(pcbnew.ToMM(bb.GetRight()))")
python3 gen/pour.py $B GND:0.3,0.3,$(python3 -c "print($W-0.3)"),$(python3 -c "print($H0-0.3)") +3V3:0.3,0.3,$(python3 -c "print($W-0.3)"),$(python3 -c "print($H0-0.3)")
python3 gen/setup_pro.py $P/$N.kicad_pro
echo FERTIG
