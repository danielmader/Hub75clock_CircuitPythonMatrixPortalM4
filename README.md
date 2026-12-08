# Hub75clock_CircuitPythonMatrixPortalM4

https://github.com/danielmader/Hub75clock_CircuitPythonMatrixPortalM4

A simple clock for a 64x32 HUB75 LED matrix display powered by Adafruit's MatrixPortal M4 with NTP sync and a Sensirion SHT40 ambient sensor.

Upper left and right corners show a status indicator.

Left:
  * no indicator: OK (i.e. last sync within due interval)
  * blinking: never synced with NTP OR currently syncing
  * permanent amber: NTP is overdue

Right:
  * no network connection

# Hardware

## Adafruit MatrixPortal M4
I'm still using the original MatrixPortal (25,90€):
- https://www.berrybase.de/adafruit-matrix-portal-circuitpython-powered-internet-display

## RGB LED matrix 64x32
The display (23,95€) is from WaveShare (and was much cheaper than the similar product from Adafruit):
- https://www.waveshare.com/wiki/RGB-Matrix-P4-64x32
- https://eckstein-shop.de/WaveShare-RGB-Full-Color-LED-Matrix-Panel-64x32-Pixels-4mm-Pitch-Adjustable-Brightness

Here I've found very valuable information about how to use this kind of display:
- https://www.bigmessowires.com/2018/05/24/64-x-32-led-matrix-programming/
- https://www.sparkfun.com/news/2650

## I²C temperature and pressure sensor
The sensor (7.95€) came on a convenient break-out board from Adafruit:
- https://learn.adafruit.com/adafruit-sht40-temperature-humidity-sensor
- https://eckstein-shop.de/AdafruitSensirionSHT40Temperature26HumiditySensor-STEMMAQT2FQwiic

# Installation (host)

This repository is a [uv](https://docs.astral.sh/uv/) project. You need `uv`
on the host; it gets Python 3.11 itself if needed (`.python-version`).

    uv sync                                          ## creates .venv from pyproject.toml + uv.lock
    uv run circuitpython_setboard matrixportal_m4    ## board pins for the `board` stubs

`uv sync` installs the locked versions of:

* `circuitpython-stubs` — type stubs for the CircuitPython core modules
  (`board`, `displayio`, `rgbmatrix`, `rtc`, ...), packaged as regular
  PEP-561 stub packages — unlike MicroPython, **no custom typeshed is needed**
* the typed Adafruit libraries (`adafruit-circuitpython-*`) plus Blinka —
  these give the checkers the real APIs of `adafruit_display_text` & Co.
  They are host copies; the board gets its libraries through circup.
* `circup` (libraries for the board), `basedpyright` (same engine as
  Pylance), `ty`, `ruff`, `mpremote` (brings pyserial and its terminal
  `pyserial-miniterm`)

Run every tool with `uv run <tool>`; there is no venv to activate.

**Important:** `circuitpython_setboard matrixportal_m4` copies the
MatrixPortal-M4 pin definitions into the `board` stubs inside the venv.
Run it again after every `uv sync` that reinstalls `circuitpython-stubs`
(for example `uv sync --upgrade`), otherwise `board.MTX_R1` etc. are unknown
to the checkers.

# Install CircuitPython on the MatrixPortal M4 (once)

1. Download the `.uf2` for the board from
   [circuitpython.org/board/matrixportal_m4](https://circuitpython.org/board/matrixportal_m4/).
   `FW/` holds local copies of earlier downloads (gitignored).
2. Connect the board by USB and double-click the **Reset** button. The
   NeoPixel turns green and the drive `MATRIXBOOT` appears.
3. Copy the `.uf2` onto `MATRIXBOOT`. The board restarts, and the drive
   `CIRCUITPY` appears.

# Write the code to the board

The board shows up as the USB drive `CIRCUITPY`. The commands below assume
it is mounted at `/run/media/$USER/CIRCUITPY`; `lsblk -o LABEL,MOUNTPOINT`
shows the real mount point.

1. Install the libraries listed in `requirements.txt` into `CIRCUITPY/lib`.
   circup finds the drive itself:

       uv run circup install -r requirements.txt

   If it does not, give the path with `--path` (before the command):

       uv run circup --path /run/media/$USER/CIRCUITPY install -r requirements.txt

   `uv run circup list` shows outdated libraries, `uv run circup update`
   updates them.

2. Create `src/settings.toml` (gitignored) with the Wi-Fi credentials and the
   other settings. `code.py` reads `CIRCUITPY_WIFI_SSID` and
   `CIRCUITPY_WIFI_PASSWORD` with `os.getenv()`:

       CIRCUITPY_WIFI_SSID = "<SSID>"
       CIRCUITPY_WIFI_PASSWORD = "<password>"

3. Copy the program, its helper module, the fonts, the logo and the settings
   onto the drive:

       cp src/code.py src/datetime_util.py \
          src/IBMPlexMono-Medium-24_jep.bdf src/helvR10.bdf src/Python-logo_64x32.bmp \
          src/settings.toml /run/media/$USER/CIRCUITPY/
       sync

# Run code

Without the SHT40 (or without a usable I2C bus) the clock runs, shows
`--.-°  --.-%` and prints a line starting with `!!` at startup. Without
Wi-Fi credentials it runs offline on the board's RTC.

CircuitPython runs `code.py` from the drive. It restarts it by itself every
time a file on `CIRCUITPY` changes. To run one of the other scripts
(`code_Network+Display.py`, `code_scrolling text.py`, ...), copy it to the
drive as `code.py`.

The serial console shows the output of `print()` and the errors:

    uv run pyserial-miniterm /dev/ttyACM0 115200

In the console, Ctrl-C stops the program ("Press any key to enter the REPL.
Use CTRL-D to reload."), Ctrl-D restarts `code.py`, Ctrl-] closes the
terminal. Your user needs to be in the group `dialout` to open the port.

`board_test.ipynb` goes through these steps on the board, cell by cell, and
checks the output (how to use: its first cell).

# Development: linting & type checking

## Running the checkers

    uv run basedpyright src       ## config: pyrightconfig.json
    uv run ty check               ## config: pyproject.toml [tool.ty]
    uv run ruff check src         ## config: pyproject.toml [tool.ruff]

All three must pass without errors. Notes:

* `src/_archive_/` (dated snapshots) is excluded from checking.
* A few upstream stub quirks are deliberately suppressed with comments in the
  code or overrides in `pyproject.toml`:
  * `adafruit_bitmap_font` names the `get_glyph` parameter `code_point`, the
    `FontProtocol` of circuitpython-stubs expects `codepoint` → ty override.
  * `adafruit_display_text` annotates `bounding_box` as `Tuple[int, int]`,
    but it returns 4 values → per-line `# pyright: ignore`.
  * The `rgbmatrix` stubs declare the pin parameters as `DigitalInOut`,
    but the real API (and every official example) takes `microcontroller.Pin`
    → file-level suppression in `code_scrolling text.py`.
* The on-device `secrets.py` (gitignored) shadows the CPython stdlib module
  `secrets` — the example carries per-line ignores for this.

## VSCode

Recommended extensions: **Pylance** (or basedpyright) and **ty**.
`.vscode/settings.json` points the extensions to `.venv/bin/python` and makes
them use the checkers from the venv.
