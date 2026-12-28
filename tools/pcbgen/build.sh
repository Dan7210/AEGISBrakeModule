#!/bin/bash
# Regenerate the AEGIS schematic, board and JLC files from design.py.
#
#   ./build.sh fromses            rebuild using the saved autorouter session (board.ses): reproduces the committed routing
#   ./build.sh route              re-run Freerouting from scratch (needs FREEROUTING_JAR), then save the new board.ses
#   ./build.sh <mode> install     also copy the result into ../../MotorcycleBLC
#
# Everything is built in a staging copy (tools/pcbgen/stage, git-ignored) so a failed run never touches the project.
# GND is autorouted too; the pours, stitching vias, fanout vias and gndfix.py then join any GND islands.
# Environment: KICAD_DIR (default C:/Program Files/KiCad/10.0), FREEROUTING_JAR (path to freerouting-2.x.jar).
set -e
MODE="${1:-fromses}"; INSTALL="$2"
G="$(cd "$(dirname "$0")" && pwd)"
PROJ="$G/../../MotorcycleBLC"
ST="$G/stage"
KICAD_DIR="${KICAD_DIR:-C:/Program Files/KiCad/10.0}"; export KICAD_DIR
GERBER_ZIP=AEGIS_rev5_gerbers.zip
KC="$KICAD_DIR/bin/kicad-cli.exe"; KP="$KICAD_DIR/bin/python.exe"
[ -x "$KC" ] || KC="$KICAD_DIR/bin/kicad-cli"
[ -x "$KP" ] || KP="$KICAD_DIR/bin/python"

# fresh staging copy of the project (the board file supplies the outline, logo and design rules)
rm -rf "$ST"; mkdir -p "$ST"
cp -r "$PROJ"/{AEGIS.3dshapes,AEGIS.pretty,MotorcycleBLC.kicad_dru,MotorcycleBLC.kicad_pcb,MotorcycleBLC.kicad_prl,MotorcycleBLC.kicad_pro,fp-lib-table,sym-lib-table} "$ST/"
cd "$G"

echo "== schematic"
python -I gensch.py "$ST"
"$KC" sch upgrade "$ST/MotorcycleBLC.kicad_sch" >/dev/null
"$KC" sym upgrade "$ST/AEGIS.kicad_sym" -o "$ST/AEGIS_up.kicad_sym" >/dev/null && mv "$ST/AEGIS_up.kicad_sym" "$ST/AEGIS.kicad_sym"
"$KC" sch erc --severity-all -o "$ST/erc.rpt" "$ST/MotorcycleBLC.kicad_sch" | grep Found
"$KC" sch export netlist --format kicadsexpr -o "$ST/net.net" "$ST/MotorcycleBLC.kicad_sch" >/dev/null

echo "== placement and power routing"
"$KP" pcbplace.py "$ST" 2>&1 | grep -v 'memory leak'
"$KP" route_power.py "$ST/MotorcycleBLC.kicad_pcb"

echo "== signal routing ($MODE)"
if [ "$MODE" = "route" ]; then
  [ -f "$FREEROUTING_JAR" ] || { echo "set FREEROUTING_JAR to the Freerouting jar"; exit 1; }
  "$KP" dsn.py "$ST/MotorcycleBLC.kicad_pcb" export "$ST/board.dsn" >/dev/null
  # Freerouting is not deterministic: retry (up to 5 runs) until every connection is routed
  for try in 1 2 3 4 5; do
    java -jar "$FREEROUTING_JAR" --gui.enabled=false -de "$ST/board.dsn" -do "$ST/board.ses" -mp 60 -mt 4 > "$ST/fr.log" 2>&1
    left=$(grep -o 'incomplete connections: [0-9]*' "$ST/fr.log" | tail -1 | grep -o '[0-9]*$')
    echo "  run $try: incomplete connections ${left:-?}"
    [ "$left" = "0" ] && break
  done
  cp "$ST/board.ses" "$G/board.ses"
fi
"$KP" dsn.py "$ST/MotorcycleBLC.kicad_pcb" import "$G/board.ses" >/dev/null
"$KP" postroute.py "$ST/MotorcycleBLC.kicad_pcb"
"$KP" pour.py "$ST/MotorcycleBLC.kicad_pcb"
"$KP" gndfix.py "$ST/MotorcycleBLC.kicad_pcb" 2>&1 | grep -v 'memory leak' | tail -1
"$KP" post10.py "$ST" 2>&1 | grep -v 'memory leak'

echo "== checks"
"$KC" pcb drc --schematic-parity --severity-all -o "$ST/drc.rpt" "$ST/MotorcycleBLC.kicad_pcb" | grep Found
grep -E '^\[' "$ST/drc.rpt" | sed 's/:.*//' | sort | uniq -c || true

echo "== JLC BOM + CPL"
"$KP" jlc.py "$ST/MotorcycleBLC.kicad_pcb" "$ST/jlcpcb" 2>&1 | grep -E 'BOM lines|residual=0\.[3-9]|residual=[1-9]' || true

if [ "$INSTALL" = "install" ]; then
  echo "== installing into $PROJ"
  cp "$ST"/{MotorcycleBLC.kicad_sch,MotorcycleBLC.kicad_pcb,AEGIS.kicad_sym} "$PROJ/"
  cp "$ST/AEGIS.pretty/AEGIS_Logo.kicad_mod" "$PROJ/AEGIS.pretty/"
  rm -rf "$PROJ/AEGIS.3dshapes"; cp -r "$ST/AEGIS.3dshapes" "$PROJ/"
  cp "$ST"/jlcpcb/AEGIS_{BOM,CPL}_JLCPCB.csv "$PROJ/jlcpcb/"
  echo "== Gerbers + drill -> jlcpcb/$GERBER_ZIP"
  rm -f "$PROJ"/Gerbers/MotorcycleBLC-*
  "$KC" pcb export gerbers -l F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask -o "$PROJ/Gerbers/" "$PROJ/MotorcycleBLC.kicad_pcb" >/dev/null
  "$KC" pcb export drill --excellon-separate-th --excellon-units mm --generate-map --map-format gerberx2 -o "$PROJ/Gerbers/" "$PROJ/MotorcycleBLC.kicad_pcb" >/dev/null
  (cd "$PROJ/Gerbers" && "$KP" -c "import zipfile,glob,sys; z=zipfile.ZipFile(sys.argv[1],'w',zipfile.ZIP_DEFLATED); [z.write(f) for f in sorted(glob.glob('MotorcycleBLC-*')) if not f.endswith('-drl_map.gbr')]" "../jlcpcb/$GERBER_ZIP")
fi
