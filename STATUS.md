# Status

## Test `testing` before the merge into `main` (open, 2026-12-08)

`testing` brings the housing (`CAD/`) and changes the host setup (uv) and the
README. It also brings: `src/code.py` disables the SHT40 readout when the
I2C bus or the sensor is missing, instead of trying every 10 s. Also new: the
notebook `board_test.ipynb` and its kernel `ipykernel` in the dev
dependencies. ty and ruff are the only checkers; basedpyright is gone, and
`Hub75clock_CircuitPythonMatrixPortalM4.code-workspace` switches Pylance off
(danielmader, 2026-12-08).

Checked on the host (2026-12-08): ty and ruff pass. Not yet
checked: the MatrixPortal M4 (no host simulation for CircuitPython).

The steps and their checks are in `board_test.ipynb`: run it cell by cell
(how to use: its first cell). Its last cell lists the results; paste them
into the chat.

After the test: report the results; then Claude fixes what failed and
opens the pull request `testing` → `main`.

## Housing (`CAD/`), 2026-12-04

Second design modelled in `CAD/housing.py`: box frame in two halves with integrated feet (variant H2,
40 mm deep). `CAD/build.sh` passes all checks. danielmader rejected the first design (end cap, pod below the
panel, feet at 15°) on 2026-12-04; git history keeps it.

Decisions for the second design (danielmader, 2026-12-04):

- Box frame around the whole panel, about 29 mm deep, so its rear is level with the magnet faces.
- Frame width seen from the front: 15 mm at both ends, 8 mm at the top and bottom.
- SHT40 in its own chamber in the bottom of the frame, about 70 mm from the MatrixPortal end, with vents to the
  bottom and the rear. It must not hang below the frame.
- Main use: hanging from a steel strip at a bookshelf, held by the top three magnets. Standing is
  optional, at about 7° tilt, on feet built into the frame ends that reach 11 mm behind the frame (H2).
- Two halves split at the panel centre, not four pieces: fewer seams, and the centre screws close
  them (danielmader, 2026-12-04). The corner holes are slots; a key on one half lines up the seam.
- Screws in the six M3 inserts clamp the halves: magnet screws in the top three, plain M3 screws
  in the bottom three. danielmader has only three working magnet screws (a fourth has a broken magnet).
- Magnet diameter about 13 mm and about 8 g per magnet screw (danielmader); the model keeps 14 mm.
- The USB edge of the MatrixPortal sticks out 11.1 mm past the panel edge (danielmader, measured).
- Panel thickness: 13.8 mm (caliper).
- Printer: 256 × 256 mm bed, 256 mm build height (danielmader), so the halves can print standing.

Open:

1. danielmader: review the renders in `CAD/build/preview/` and the model in `CAD/build/frame_assembly.FCStd`.
2. Check in the slicer, test print, and compare the SHT40 with a reference thermometer.
