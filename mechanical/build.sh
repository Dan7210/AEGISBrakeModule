#!/bin/bash
# Rebuild the AEGIS enclosure in SolidWorks from src/AegisEnclosure.cs.
#   ./build.sh           export the board STEP from KiCad, then rebuild every part, the assembly and the exports
#   ./build.sh nopcba    keep the current AEGIS_PCBA.SLDPRT (enclosure-only changes; much faster)
# Needs SolidWorks 2025 (it is started if not running) and KiCad 10. Close the enclosure files in SolidWorks first.
set -e
cd "$(dirname "$0")"
SWD="${SOLIDWORKS_DIR:-/c/Program Files/SOLIDWORKS Corp/SOLIDWORKS}"
KC="${KICAD_DIR:-/c/Program Files/KiCad/10.0}/bin/kicad-cli.exe"
CSC=/c/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe

mkdir -p bin
cp "$SWD"/SolidWorks.Interop.{sldworks,swconst}.dll bin/
"$CSC" -nologo -platform:x64 '-out:bin\AegisEnclosure.exe' \
  '-r:bin\SolidWorks.Interop.sldworks.dll' '-r:bin\SolidWorks.Interop.swconst.dll' 'src\AegisEnclosure.cs'

if [ "$1" != "nopcba" ]; then
  # board STEP with its centre at the origin (the board outline spans 52..129 x 54.5..116.5 mm in KiCad)
  "$KC" pcb export step --subst-models --no-dnp --user-origin 90.5x85.5mm --force \
    -o AEGIS_PCBA.step ../MotorcycleBLC/MotorcycleBLC.kicad_pcb | grep -v -i vrml
fi
bin/AegisEnclosure.exe . $1
