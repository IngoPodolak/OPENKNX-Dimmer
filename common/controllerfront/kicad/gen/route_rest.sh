#!/bin/bash
# Zweiter Durchgang nur für noch offene Netze: route_rest.sh <projektordner>
set -e
cd "$(dirname "$0")/.."
P=${1%/}; N=$(basename $P); B=$P/$N.kicad_pcb
FR=${FREEROUTING_JAR:-$HOME/tools/freerouting.jar}
NETS=$(python3 gen/drcpairs.py $B starved_thermal | grep "^unconnected" | grep -oE "\[[^]]+\]" | tr -d '[]' | grep -v -x -e GND -e +3V3 | sort -u | paste -sd, -)
echo "offen: $NETS"
[ -z "$NETS" ] && exit 0
W0=$(python3 -c "import pcbnew;b=pcbnew.LoadBoard('$B');print(pcbnew.ToMM(b.GetBoardEdgesBoundingBox().GetRight()))")
H0=$(python3 -c "import pcbnew;b=pcbnew.LoadBoard('$B');print(pcbnew.ToMM(b.GetBoardEdgesBoundingBox().GetBottom()))")
W1=$(python3 -c "print($W0+1)"); WM=$(python3 -c "print($W0-0.6)"); HM=$(python3 -c "print($H0-0.6)"); H1=$(python3 -c "print($H0+1)")
KEEP="-1,-1,$W1,0.6;-1,$HM,$W1,$H1;-1,-1,0.6,$H1;$WM,-1,$W1,$H1" python3 gen/route_step.py export $B /tmp/${N}_r.dsn "$NETS" 2>/dev/null
rm -f /tmp/${N}_r.ses
timeout ${FRTIME:-900} xvfb-run -a java -jar $FR -de /tmp/${N}_r.dsn -do /tmp/${N}_r.ses -mp ${PASSES:-60} -mt 1 > /tmp/${N}_r.fr.log 2>&1 || true
test -f /tmp/${N}_r.ses && python3 gen/route_step.py import $B /tmp/${N}_r.ses 2>/dev/null
python3 gen/pour.py $B GND:0.3,0.3,$(python3 -c "print($W0-0.3)"),$(python3 -c "print($H0-0.3)") >/dev/null
python3 gen/setup_pro.py $P/$N.kicad_pro >/dev/null
echo FERTIG
