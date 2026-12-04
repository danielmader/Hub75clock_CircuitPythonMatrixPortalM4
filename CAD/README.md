# Frame (3D print)

A box frame around the LED panel. Its rear is 0.8 mm behind the magnet faces, so the clock can hang
from a steel strip by its top magnets. Two feet are part of the frame ends: on a shelf the clock
stands on them and leans back 7°.

| File in `build/` | What it is |
|---|---|
| `half_board.stl` | Half at the MatrixPortal end: cover over the board, USB-C opening, holes for RESET/UP/DOWN, SHT40 chamber, foot |
| `half_plain.stl` | Half at the other end, with foot and the alignment key for the seam |

Seen from the front, the frame is 286 × 144 mm: 15 mm wide at the ends, 8 mm at the top and bottom.
It is 28 mm deep. The front band covers the panel edge by 0.5 mm.

The frame is split in two halves at the panel centre, so there is one seam at the top and one at the
bottom. Screws in the panel's six M3 inserts hold the halves. Each screw presses a 1.6 mm flange of the
frame onto the panel. The top three inserts take the magnet screws, the bottom three take plain M3 screws.
The clock hangs by the top magnets only.

At the centre inserts, each half has half a flange, and one screw presses both: it holds the seam
together. The corner holes are slots (±0.75 mm along the panel), so the halves can be pushed together
even if the print shrinks a little. An L-shaped key on `half_plain` reaches 6 mm into the other half,
behind the front band, and lines up both halves.

The SHT40 sits in its own chamber in the bottom of the frame, 70 mm from the MatrixPortal end. A wall
separates the chamber from the panel, with a 2 mm air gap. The chamber is open to the rear and has
slots in the bottom face. When the clock stands, the bottom of the frame is 2.5 to 6 mm above the shelf.

The STEMMA QT cable (100 mm) leaves the board cover through a notch at the bottom and enters the
chamber from the top.

## Parts to buy

- 3 screws M3 for the bottom inserts. Length: 1.6 mm flange plus the thread depth of the insert.
- 2 washers M3 for the two bottom corners, where the holes are slots. They sit in a 15.5 mm tube.
- 2 screws M2.5 × 5, self-tapping, for the SHT40 board.

## Print

Material: PETG is recommended (more heat-resistant than PLA).
The STL files are in print orientation: each half stands on its end face. Footprint 40 × 150 mm,
height 143 mm (`half_board`) and 149 mm (`half_plain`, with the key). A brim helps the tall walls.
The parts are designed to print without supports: a 45° gusset carries each centre tube, which
would otherwise start in mid-air at the top of the print. This is not yet checked in a slicer.

## Assembly

The panel is not dropped into the frame: the frame is built around it. Each half slides on from
its end of the panel and has 0.3 mm play to the panel; the screws then press its flanges onto the rear.

1. Unscrew the magnet screws. Unplug the USB cable. Leave the MatrixPortal plugged into the panel.
2. Slide `half_board` on from the MatrixPortal end, over the board. Slide `half_plain` on from the
   other end, so that its key goes into `half_board`.
3. Screw the magnet screw into the top centre insert and an M3 screw into the bottom centre insert,
   loosely. Push the halves together until the seams are closed.
4. Screw the magnet screws into the top corners, and M3 screws with washers into the bottom corners.
   Tighten all screws.
5. Screw the SHT40 to the posts in the chamber, components to the rear. Plug in the STEMMA QT cable.

## Build and check

```sh
./build.sh                                                                        # FreeCAD 1.1 headless
PYOPENGL_PLATFORM=egl uvx --with pyrender --with trimesh python render_preview.py  # PNGs in build/preview/
```

`housing.py` holds all dimensions at the top. `build.sh` writes STEP and STL files, the assembly
`build/frame_assembly.FCStd` (open it in FreeCAD) and `build/check_report.txt`. It fails if a check fails.
The checks are:

- no overlap of the frame with the panel, the top magnets, the MatrixPortal M4 and the SHT40 (Adafruit STEP models)
- no overlap between the halves
- 0.3 mm gap between the frame and the panel at the front
- each half slides on from its end without touching the panel or the MatrixPortal M4
- the frame stays behind the magnet faces
- a 15 × 9 mm USB-C overmould fits through the opening
- standing on the feet, the clock tips over only beyond 10° (masses estimated, see `housing.py`)
- the STEMMA QT cable can reach the sensor
- each half is one solid and fits in 250 mm in every direction

## Sources (`ref/`)

- `MatrixPortalM4_4745.step`, `SHT40_4885.step`: [adafruit/Adafruit_CAD_Parts](https://github.com/adafruit/Adafruit_CAD_Parts), MIT licence
- `RGB-Matrix-P4-64x32-2D.dwg`: [waveshareteam/RGB-Matrix-Px-xx](https://github.com/waveshareteam/RGB-Matrix-Px-xx/tree/main/hardware/dimensions/RGB-Matrix-Pxx-64x32), Apache-2.0 licence.
  Positions of the M3 inserts. Convert with `dwg2dxf` from `libredwg-tools`.
