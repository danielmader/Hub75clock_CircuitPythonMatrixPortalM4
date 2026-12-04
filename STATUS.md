# Status

## Housing (`CAD/`), 2026-12-04

Second design modelled in `CAD/housing.py`: box frame in four pieces with integrated feet (variant H2,
40 mm deep). `CAD/build.sh` passes all checks. Mad rejected the first design (end cap, pod below the
panel, feet at 15°) on 2026-12-04; git history keeps it.

Decisions for the second design (Mad, 2026-12-04):

- Box frame around the whole panel, about 29 mm deep, so its rear is level with the magnet faces.
- Frame width seen from the front: 15 mm at both ends, 8 mm at the top and bottom.
- SHT40 in its own chamber in the bottom bar, about 70 mm from the MatrixPortal end, with vents to the
  bottom and the rear. It must not hang below the frame.
- Main use: hanging from a steel strip at a bookshelf, held by the top three magnets. Standing is
  optional, at about 7° tilt, on feet built into the end pieces that reach 11 mm behind the frame (H2).
- Magnet screws go into all six M3 inserts (four corners, two centres); they clamp the frame pieces.
- Panel thickness: 13.8 mm (caliper).

Open:

1. Mad: review the renders in `CAD/build/preview/` and the model in `CAD/build/frame_assembly.FCStd`.
2. Measure `MAG_D`, `BOARD_OVERHANG` and `MAG_MASS` (see `CAD/README.md`).
3. Check in the slicer, test print, and compare the SHT40 with a reference thermometer.
