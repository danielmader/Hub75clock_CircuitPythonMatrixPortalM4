#!/bin/sh
# Build the housing with headless FreeCAD (Flatpak org.freecad.FreeCAD 1.1).
# Writes build/*.step, build/*.stl, build/housing_assembly.FCStd, build/check_report.txt.
set -e
cd "$(dirname "$0")"
if command -v FreeCADCmd >/dev/null 2>&1; then
    FC="FreeCADCmd"
else
    FC="flatpak run --command=FreeCADCmd org.freecad.FreeCAD"
fi
mkdir -p build
$FC -c "exec(open('housing.py').read())" >build/freecad.log 2>&1 || { tail -20 build/freecad.log; exit 1; }
cat build/check_report.txt
grep -q "all checks passed" build/check_report.txt
