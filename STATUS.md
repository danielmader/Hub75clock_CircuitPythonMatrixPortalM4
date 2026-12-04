# Status

## Housing (`CAD/`), 2026-12-04

The first design (end cap, pod below the panel, feet at 15°) is in `CAD/housing.py`. Mad rejected it on
2026-12-04. A second design is in planning; the code will be replaced.

Decisions for the second design (Mad, 2026-12-04):

- Box frame around the whole panel, about 29 mm deep, so its rear is level with the magnet faces.
- Frame width seen from the front: 15 mm at both ends, 8 mm at the top and bottom.
- SHT40 in its own chamber in the bottom bar, about 70 mm from the MatrixPortal end, with vents to the
  bottom and the rear. It must not hang below the frame.
- Main use: hanging from a steel strip at a bookshelf, held by the top magnets. Standing is optional, at
  about 7° tilt. Feet must be built in or stowable, so that they do not get lost.
- Panel thickness: 13.8 mm (caliper).

Open:

1. Mad: confirm the third top magnet (top centre insert) and the swivel-foot concept.
2. Measure `MAG_D` and `BOARD_OVERHANG` (see `CAD/README.md`).
3. Model, check in the slicer, test print, and compare the SHT40 with a reference thermometer.
