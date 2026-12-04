# Status

## Housing (`CAD/`), 2026-12-04

Done: first version of the parametric model (`CAD/housing.py`): end cap with sensor pod, two magnetic
table feet, two spacer rings. `CAD/build.sh` builds it and all checks pass.

Open, in this order:

1. Measure `PANEL_T`, `MAG_D` and `BOARD_OVERHANG` (see `CAD/README.md`), update `housing.py`, rebuild.
2. Check the STL files in the slicer (supports, bridges at the magnet flanges).
3. Test print the cap and check the fit on the panel.
4. Compare the SHT40 reading with a reference thermometer while the display runs.
