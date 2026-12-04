# Housing (3D print)

A modular housing for the clock: the panel back stays open, so the panel does not trap heat.

| File in `build/` | Count | What it is |
|---|---|---|
| `endcap_with_sensor_pod.stl` | 1 | Cap over the MatrixPortal M4 at the panel end, with the SHT40 pod below the bottom edge |
| `foot_x2.stl` | 2 | Table foot. It holds one bottom magnet with a steel washer. The panel leans back 15°. |
| `spacer_ring_x2.stl` | 2 | Goes under the two magnets at the other end, so all four magnet faces are level |

The cap has:

- an opening for the USB-C plug (overmould up to 15 × 9 mm). Straight and angled plugs fit.
- three holes for RESET, UP and DOWN. Press the buttons with a pin.
- a flange under each of the two magnets at that end. The magnet screws clamp the cap to the panel.
  The flange lifts these magnets by 1.6 mm; the spacer rings lift the other two by the same amount.
- a sensor pod 3 mm below the panel's bottom edge. It is open to the front, and has holes to the rear and the bottom.
  The STEMMA QT cable (100 mm) goes from the cap into the pod.

On the steel rail, the four magnets hold the clock. The cap stays 0.8 mm behind the magnet faces.

## Parts to buy

- 2 steel washers DIN 9021 M5 (15 mm outside diameter), galvanised steel, not stainless steel.
  Glue one into the pocket of each foot. The pocket is 1.2 mm deep; suppliers sell 1.2 mm and 1.5 mm
  thick washers. For another thickness, set `WASHER_T` in `housing.py`.
- 2 screws M2.5 × 6, self-tapping, for the SHT40 board (or a drop of hot glue).

## Print

Material: PETG is recommended (more heat-resistant than PLA).
The STL files are already in print orientation: the cap lies on its rear face, the feet stand on their base.
The parts are designed to print without supports; this is not yet checked in a slicer.

## Assembly

1. Unscrew the four magnets.
2. Put the cap over the MatrixPortal end. Screw the two magnets at that end through the cap flanges.
3. Put the spacer rings under the two magnets at the other end and screw them in.
4. Screw the SHT40 to the posts in the pod, components to the front. Plug in the STEMMA QT cable
   through the opening between cap and pod.

## Build and check

```sh
./build.sh                                                        # FreeCAD 1.1 headless
uvx --with numpy-stl --with matplotlib python render_preview.py   # PNGs in build/preview/
```

`housing.py` holds all dimensions at the top. `build.sh` writes STEP and STL files, the assembly
`build/housing_assembly.FCStd` (open it in FreeCAD to look at the parts in place) and
`build/check_report.txt`. It fails if a check fails. The checks are:

- no overlap of the cap with the panel, the MatrixPortal M4, the SHT40 and the magnets (Adafruit STEP models)
- the cap stays behind the magnet faces
- a 15 × 9 mm USB-C overmould fits through the opening
- the feet touch nothing but the magnets, and the panel's centre of mass is over the feet
- the STEMMA QT cable can reach the sensor

## Values still to measure

`housing.py` marks estimates with `CHECK`. Measure these before printing:

- `PANEL_T`: panel thickness from LED face to the rear of the plastic frame (now 14.0, retailer data)
- `MAG_D`: magnet diameter (now 14.0, from a photo)
- `BOARD_OVERHANG`: how far the USB edge of the MatrixPortal sticks out past the panel edge (now 10.5, from a photo)

## Sources (`ref/`)

- `MatrixPortalM4_4745.step`, `SHT40_4885.step`: [adafruit/Adafruit_CAD_Parts](https://github.com/adafruit/Adafruit_CAD_Parts), MIT licence
- `RGB-Matrix-P4-64x32-2D.dwg`: [waveshareteam/RGB-Matrix-Px-xx](https://github.com/waveshareteam/RGB-Matrix-Px-xx/tree/main/hardware/dimensions/RGB-Matrix-Pxx-64x32), Apache-2.0 licence.
  Positions of the M3 inserts. Convert with `dwg2dxf` from `libredwg-tools`.
