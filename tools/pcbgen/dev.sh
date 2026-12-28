#!/bin/bash
# dev helper: schematic + placement + power routing only (no autorouting)
set -e
G="$(cd "$(dirname "$0")" && pwd)"; PROJ="$G/../../MotorcycleBLC"; ST="$G/stage"
KICAD_DIR="${KICAD_DIR:-C:/Program Files/KiCad/10.0}"; export KICAD_DIR
KC="$KICAD_DIR/bin/kicad-cli.exe"; KP="$KICAD_DIR/bin/python.exe"
rm -rf "$ST"; mkdir -p "$ST"
cp -r "$PROJ"/{AEGIS.3dshapes,AEGIS.pretty,MotorcycleBLC.kicad_dru,MotorcycleBLC.kicad_pcb,MotorcycleBLC.kicad_prl,MotorcycleBLC.kicad_pro,fp-lib-table,sym-lib-table} "$ST/"
cd "$G"
python -I gensch.py "$ST"
"$KC" sch upgrade "$ST/MotorcycleBLC.kicad_sch" >/dev/null
"$KC" sym upgrade "$ST/AEGIS.kicad_sym" -o "$ST/AEGIS_up.kicad_sym" >/dev/null && mv "$ST/AEGIS_up.kicad_sym" "$ST/AEGIS.kicad_sym"
"$KC" sch erc --severity-all -o "$ST/erc.rpt" "$ST/MotorcycleBLC.kicad_sch" | grep Found
"$KC" sch export netlist --format kicadsexpr -o "$ST/net.net" "$ST/MotorcycleBLC.kicad_sch" >/dev/null
"$KP" pcbplace.py "$ST" 2>&1 | grep -v 'memory leak'
[ "$1" = "noroute" ] || "$KP" route_power.py "$ST/MotorcycleBLC.kicad_pcb"
