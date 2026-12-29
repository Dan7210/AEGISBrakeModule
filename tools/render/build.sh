#!/bin/bash
# Website renders: KiCad board -> pcb2blender .pcb3d -> Blender Cycles -> docs/img/*.webp
#   ./build.sh            rev 5 board and enclosure images (the older revisions' images are kept)
# Needs: KiCad 10, Blender 4.4 with the pcb2blender importer (v2.17.2, Blender 4.2-4.4) installed as an
# extension, and the pcb2blender exporter (v2.17.5) unpacked in $P2B_EXPORTER (its folder with plugins/ in it).
# https://github.com/30350n/pcb2blender/releases
set -e
cd "$(dirname "$0")"
KP="${KICAD_DIR:-/c/Program Files/KiCad/10.0}/bin/python.exe"
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 4.4/blender.exe}"
: "${P2B_EXPORTER:?set P2B_EXPORTER to the unpacked pcb2blender exporter folder}"
OUT=out; mkdir -p "$OUT"
W() { cygpath -w "$1"; }
"$KP" export_pcb3d.py "$P2B_EXPORTER" ../../MotorcycleBLC/MotorcycleBLC.kicad_pcb "$OUT/rev5.pcb3d"
render() {  # name view samples width height [enclosure]
  "$B" -b --factory-startup --addons bl_ext.user_default.pcb3d_importer --python "$(W render.py)" -- \
    "$(W "$OUT/rev5.pcb3d")" "$(W "$OUT/$1.png")" "$2" "$3" "${6:--}" "$4" "$5" | grep -E "RENDERED|Error"
}
ENC="$(W ../../mechanical/export)"
render rev5_hero iso 1024 2400 1560            # also used for rev 5 in the timeline (same angle as revs 1-4)
render rev5_top top 1024 2400 1800
render case_open case_open 1024 2400 1680 "$ENC"
render case_closed case_closed 1024 2400 1680 "$ENC"
"$KP" towebp.py "$OUT" ../../docs rev5_hero rev5_top case_open case_closed
