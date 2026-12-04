# Frame (3D print)

A box frame around the LED panel. Its rear is 0.8 mm behind the magnet faces, so the clock can hang
from a steel strip by its top magnets. Two feet are part of the end pieces: on a shelf the clock
stands on them and leans back 7°.

| File in `build/` | What it is |
|---|---|
| `end_board.stl` | End piece at the MatrixPortal end: cover over the board, USB-C opening, holes for RESET/UP/DOWN, foot |
| `end_plain.stl` | End piece at the other end, with foot |
| `bar_top.stl` | Top bar, 216 mm |
| `bar_bottom.stl` | Bottom bar, 216 mm, with the SHT40 chamber |

Seen from the front, the frame is 286 × 144 mm: 15 mm wide at the ends, 8 mm at the top and bottom.
It is 28 mm deep. The front band covers the panel edge by 0.5 mm.

Screws in the panel's six M3 inserts hold the pieces. Each screw presses a 1.6 mm flange of the frame
onto the panel. The top three inserts take the magnet screws, the bottom three take plain M3 screws.
The clock hangs by the top magnets only.

The SHT40 sits in its own chamber in the bottom bar, 70 mm from the MatrixPortal end. A wall
separates the chamber from the panel, with a 2 mm air gap. The chamber is open to the rear and has
slots in the bottom face. When the clock stands, the bottom bar is 2.5 to 6 mm above the shelf.

The STEMMA QT cable (100 mm) leaves the board cover through a notch at the bottom and enters the
chamber from the top.

## Parts to buy

- 3 screws M3 for the bottom inserts. Length: 1.6 mm flange plus the thread depth of the insert.
  The head sits in a 15.5 mm tube, so it needs no washer.
- 2 screws M2.5 × 5, self-tapping, for the SHT40 board.

## Print

Material: PETG is recommended (more heat-resistant than PLA).
The STL files are in print orientation: each piece lies on its outer face.
The parts are designed to print without supports; this is not yet checked in a slicer.

## Assembly

The panel is not dropped into the frame: the frame is built around it. Each piece slides on from
its own side and has 0.3 mm play to the panel; the screws then press its flanges onto the rear.

1. Unscrew the magnet screws. Unplug the USB cable. Leave the MatrixPortal plugged into the panel.
2. Slide the end pieces onto the panel ends: the one with the cover from the
   MatrixPortal end, over the board. Slide the bars onto the top and bottom edges. The order does not matter.
3. Screw the three magnet screws into the top inserts, and three M3 screws into the bottom inserts.
4. Screw the SHT40 to the posts in the chamber, components to the rear. Plug in the STEMMA QT cable.

## Build and check

```sh
./build.sh                                                                        # FreeCAD 1.1 headless
PYOPENGL_PLATFORM=egl uvx --with pyrender --with trimesh python render_preview.py  # PNGs in build/preview/
```

`housing.py` holds all dimensions at the top. `build.sh` writes STEP and STL files, the assembly
`build/frame_assembly.FCStd` (open it in FreeCAD) and `build/check_report.txt`. It fails if a check fails.
The checks are:

- no overlap of the frame with the panel, the top magnets, the MatrixPortal M4 and the SHT40 (Adafruit STEP models)
- no overlap between the pieces
- 0.3 mm gap between the frame and the panel at the front
- each piece slides on from its side without touching the panel or the MatrixPortal M4
- the frame stays behind the magnet faces
- a 15 × 9 mm USB-C overmould fits through the opening
- standing on the feet, the clock tips over only beyond 10° (masses estimated, see `housing.py`)
- the STEMMA QT cable can reach the sensor
- each piece is one solid and fits a 250 mm print bed

## Sources (`ref/`)

- `MatrixPortalM4_4745.step`, `SHT40_4885.step`: [adafruit/Adafruit_CAD_Parts](https://github.com/adafruit/Adafruit_CAD_Parts), MIT licence
- `RGB-Matrix-P4-64x32-2D.dwg`: [waveshareteam/RGB-Matrix-Px-xx](https://github.com/waveshareteam/RGB-Matrix-Px-xx/tree/main/hardware/dimensions/RGB-Matrix-Pxx-64x32), Apache-2.0 licence.
  Positions of the M3 inserts. Convert with `dwg2dxf` from `libredwg-tools`.
