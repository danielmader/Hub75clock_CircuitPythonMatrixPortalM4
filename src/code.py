"""
MatrixClock - a HUB75 LED matrix clock driven by Adafruit's MaxtrixPortal M4.

* Synchronization with NTP.
* Temperature/humidity ambient sensor (Sensirion SHT40).

@author: mada
@version: 2026-05-06
"""

import asyncio
import os
import time

## Network ---------------------------------------------------------------------
import adafruit_connection_manager
import adafruit_imageload
import board
import busio
import digitalio
import displayio
import neopixel
import terminalio
from adafruit_bitmap_font import bitmap_font
from adafruit_display_text.label import Label
from adafruit_esp32spi import adafruit_esp32spi

## Display ---------------------------------------------------------------------
from adafruit_matrixportal.matrix import Matrix
from adafruit_ntp import NTP

## NTP & RTC -------------------------------------------------------------------
from rtc import RTC

## Clock -----------------------------------------------------------------------
import datetime_util

##******************************************************************************
##******************************************************************************

## DEBUG mode
DEBUG = False
# DEBUG = True

## Blinking colon
BLINK = True
## NTP sync interval
NTP_INTERVAL = 3600 * 6  # 3600s * 6 = 60min * 6 = 6h
NTP_INTERVAL = 3600  # 3600s = 60min = 1h
## NTP retry interval after failure
NTP_RETRY_INTERVAL = 300  # 5 minutes
NTP_RETRY_INTERVAL = 30  # 30 Sekunden
## Last NTP sync
ts_lastntpsync = None
## Clock counter starts at 00:00:00 UTC
ts_clocktick = time.time()

MAX_CONSECUTIVE_FAILURES = 12
consecutive_failures = 0

WIFI_CONNECT_TIMEOUT = 20
WIFI_RETRY_DELAY = 2
WIFI_OFFLINE_RETRY_INTERVAL = 15
WIFI_ATTEMPT_TIMEOUT = 3
I2C_LOCK_TIMEOUT = 1.0
I2C_LOCK_RETRY_DELAY = 0.01
SENSOR_READ_INTERVAL = 10
STATUS_MARKER_SIZE = 2

last_sensor_read_monotonic = 0.0
last_sensor_reading = (None, None)

next_wifi_attempt_monotonic = 0.0
next_ntp_attempt_monotonic = 0.0
ntp_sync_in_progress = False
last_neopixel_color = None

pool = None
ntp = None
rtc = RTC()

##******************************************************************************
##******************************************************************************


##==============================================================================
print("\n****************************")
print(  "**** Settings & Secrets ****")
print(  "****************************")

## Read credentials and more from a settings.toml file
settings = {
    "CIRCUITPY_WIFI_SSID": os.getenv("CIRCUITPY_WIFI_SSID"),
    "CIRCUITPY_WIFI_PASSWORD": os.getenv("CIRCUITPY_WIFI_PASSWORD"),
    # "TIMEZONE": getenv("TIMEZONE"),
    # "NTP_INTERVAL": getenv("NTP_INTERVAL"),
    }
CIRCUITPY_WIFI_SSID = settings["CIRCUITPY_WIFI_SSID"]
CIRCUITPY_WIFI_PASSWORD = settings["CIRCUITPY_WIFI_PASSWORD"]


##==============================================================================
print("\n***********************")
print(  "**** Network Setup ****")
print(  "***********************")

esp32_cs = digitalio.DigitalInOut(board.ESP_CS)
esp32_busy = digitalio.DigitalInOut(board.ESP_BUSY)
esp32_reset = digitalio.DigitalInOut(board.ESP_RESET)
spi = busio.SPI(board.SCK, board.MOSI, board.MISO)

esp = adafruit_esp32spi.ESP_SPIcontrol(spi, esp32_cs, esp32_busy, esp32_reset)

if esp.status == adafruit_esp32spi.WL_IDLE_STATUS:
    print("\n## ESP32 found and in idle mode")
print("## Firmware vers.", esp.firmware_version)
print("## MAC addr:", ":".join("%02X" % byte for byte in esp.MAC_address))
print("## IP addr:", esp.pretty_ip(esp.ip_address))

try:
    status_neopixel = neopixel.NeoPixel(board.NEOPIXEL, 1, brightness=0.08, auto_write=True)
except Exception as e:
    print("!! NeoPixel status LED unavailable:", e)
    status_neopixel = None

## Scan networks (=> slow !!!)
# for ap in esp.scan_networks():
#     print("\t%-23s RSSI: %d" % (ap.ssid, ap.rssi))

print(">> Startup continues in offline-first mode; Wi-Fi connect runs in background.")


##==============================================================================
print("\n*******************")
print(  "**** NTP & RTC ****")
print(  "*******************")

print("## Current RTC time:", rtc.datetime)


##------------------------------------------------------------------------------
def init_ntp_client():
    """Initialize socket pool and NTP client when Wi-Fi is available."""
    global pool
    global ntp

    if ntp is not None:
        return True

    if not esp.is_connected:
        return False

    try:
        pool = adafruit_connection_manager.get_radio_socketpool(esp)
        ntp = NTP(pool, tz_offset=0, cache_seconds=NTP_INTERVAL, server="pool.ntp.org")
        return True
    except Exception as e:
        print("!! Could not initialize NTP client:", e)
        pool = None
        ntp = None
        return False


##------------------------------------------------------------------------------
async def sync_time_via_ntp():
    """Synchronize RTC and ts_clocktick with NTP."""
    global ts_clocktick
    global ts_lastntpsync
    global consecutive_failures
    global next_ntp_attempt_monotonic
    global ntp_sync_in_progress
    global ntp
    global pool

    now_monotonic = time.monotonic()
    if now_monotonic < next_ntp_attempt_monotonic:
        return

    print("\n>> Syncing time via NTP...")

    if not esp.is_connected:
        print("!! Wi-Fi disconnected; postponing NTP sync.")
        next_ntp_attempt_monotonic = now_monotonic + NTP_RETRY_INTERVAL
        return

    if not init_ntp_client() or ntp is None:
        next_ntp_attempt_monotonic = now_monotonic + NTP_RETRY_INTERVAL
        return

    ntp_sync_in_progress = True
    update_display()

    try:
        ## Cache ntp.datetime once to avoid two blocking network calls
        ntp_now = ntp.datetime
        rtc.datetime = ntp_now
        ts_clocktick = time.mktime(ntp_now)
        ts_lastntpsync = now_monotonic
        next_ntp_attempt_monotonic = now_monotonic + NTP_INTERVAL
        print("<< Time synchronized successfully.")
        consecutive_failures = 0  # reset on success
    except Exception as e:
        consecutive_failures += 1
        print(f"!! Error while syncing time: {e} (fail #{consecutive_failures})")
        ## Schedule next retry after NTP_RETRY_INTERVAL, not on every tick
        next_ntp_attempt_monotonic = now_monotonic + NTP_RETRY_INTERVAL
        ## Drop client so a fresh socket/NTP object is created on next successful Wi-Fi attempt
        pool = None
        ntp = None

        ## Keep running offline even on repeated failures
        if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
            print("!! Too many consecutive failures, resetting ESP module and continuing offline.")
            try:
                esp.reset()
            except Exception as reset_error:
                print("!! ESP reset failed:", reset_error)
            consecutive_failures = 0
    finally:
        ntp_sync_in_progress = False


##------------------------------------------------------------------------------
async def reconnect_wifi(max_wait_s=20):
    """Try to reconnect to Wi-Fi within a bounded timeout."""
    if not CIRCUITPY_WIFI_SSID or not CIRCUITPY_WIFI_PASSWORD:
        print("!! Missing Wi-Fi credentials in settings.toml.")
        return False

    deadline = time.monotonic() + max_wait_s
    while (not esp.is_connected) and (time.monotonic() < deadline):
        try:
            esp.connect_AP(CIRCUITPY_WIFI_SSID, CIRCUITPY_WIFI_PASSWORD)
        except OSError as e:
            print("!! Could not reconnect to Wi-Fi, retrying:", e)
            ## Yield control to the event loop instead of blocking
        await asyncio.sleep(WIFI_RETRY_DELAY)

    if esp.is_connected:
        ap_info = esp.ap_info  # Optional laut Stubs, daher lokale Variable mit Guard
        if ap_info is not None:
            print("## Connected to", ap_info.ssid, "\tRSSI:", ap_info.rssi, "\tIP addr:", esp.pretty_ip(esp.ip_address))
        return True

    print("!! Reconnect timeout.")
    try:
        esp.reset()
    except Exception as reset_error:
        print("!! ESP reset after reconnect timeout failed:", reset_error)
    return False


##------------------------------------------------------------------------------
async def maintain_wifi_connection():
    """Reconnect periodically while keeping clock updates non-blocking."""
    global next_wifi_attempt_monotonic

    if esp.is_connected:
        return True

    now_monotonic = time.monotonic()
    if now_monotonic < next_wifi_attempt_monotonic:
        return False

    connected = await reconnect_wifi(max_wait_s=WIFI_ATTEMPT_TIMEOUT)
    if connected:
        next_wifi_attempt_monotonic = now_monotonic + WIFI_RETRY_DELAY
        return True

    next_wifi_attempt_monotonic = now_monotonic + WIFI_OFFLINE_RETRY_INTERVAL
    return False


##==============================================================================
print("\n***********************")
print(  "**** Display Setup ****")
print(  "***********************")

matrix = Matrix(
    # width=64, height=32,
    # rotation=180,
    )
time.sleep(1)  # show the Adafruit logo for 1 second
display = matrix.display

## Load Python logo from a BMP file
image, palette = adafruit_imageload.load("Python-logo_64x32.bmp")
assert palette is not None  # BMP ist palettenbasiert, load() liefert hier immer eine Palette
tile_grid = displayio.TileGrid(image, pixel_shader=palette)
group = displayio.Group()
group.append(tile_grid)
display.root_group = group
time.sleep(2)  # show the Python logo for 2 seconds

# text = "Hello\nred!"
# text_area = Label(terminalio.FONT, text=text, color=0x440000)
# text_area.x = 1
# text_area.y = 8
# display.root_group = text_area
# time.sleep(1)  # show the text for 1 second

# text = "Hello\ngreen!"
# text_area = Label(terminalio.FONT, text=text, color=0x004400)
# text_area.x = 28
# text_area.y = 8
# display.root_group = text_area
# time.sleep(1)  # show the text for 1 second

## Color values (plain ints; Palette[i] would return `int | None` for the checkers)
color = (
    0x000000,  # 0: black background
    0x400000,  # 1: red
    # 0xAA0000,  # 1: red (night mode – dim but visible)
    0xCC4000,  # 2: amber
    0x404000,  # 3: greenish
    0x0846e4,  # 4: blueish
)

status_palette = displayio.Palette(3)
status_palette[0] = color[0]
status_palette[1] = color[2]  # amber: NTP overdue
status_palette[2] = color[1]  # red: no network
status_palette.make_transparent(0)
status_bitmap = displayio.Bitmap(display.width, display.height, len(status_palette))
status_tile_grid = displayio.TileGrid(status_bitmap, pixel_shader=status_palette)

# ## Create a bitmap object (width, height, bit depth)
# bitmap = displayio.Bitmap(64, 32, 5)
# ## Set all pixels to black
# for i in range(64):
#     for j in range(32):
#         bitmap[i, j] = 0

# ## Draw a blueish crosshair in the middle
# for i in range(64):
#     bitmap[i, 15] = 4
# for j in range(32):
#     bitmap[32, j] = 4

# ## Create a Group
# group = displayio.Group()
# ## Create a TileGrid using the Bitmap and Palette
# tile_grid = displayio.TileGrid(bitmap, pixel_shader=color)
# ## Add the TileGrid to the Group
# group.append(tile_grid)
# display.root_group = group
# time.sleep(2)  # show the blueish line for 1 second


##==============================================================================
print("\n*********************************************")
print(  "**** SHT40 Temperature & Pressure Sensor ****")
print(  "*********************************************")

## To use default I2C bus (most boards)
## Without a usable bus (board.I2C() raises, e.g. when no pull-ups are found)
## or without the SHT40 the clock runs and shows no sensor values.
try:
    i2c_bus = board.I2C()  # uses board.SCL and board.SDA
    # i2c_bus = board.STEMMA_I2C()  # For using the built-in STEMMA QT connector on a microcontroller
except Exception as e:
    print("!! I2C bus not available:", e)
    i2c_bus = None
sht40_enabled = i2c_bus is not None

def lock_i2c_with_timeout(timeout_s=I2C_LOCK_TIMEOUT):
    """Try to acquire I2C lock and return True on success, False on timeout."""
    if i2c_bus is None:
        return False
    started = time.monotonic()
    while not i2c_bus.try_lock():
        if time.monotonic() - started >= timeout_s:
            return False
        time.sleep(I2C_LOCK_RETRY_DELAY)
    return True


SHT40_SENSOR = 0x44  # i2c_devices[1]

if i2c_bus is None:
    print("!! SHT40 readout disabled.")
elif lock_i2c_with_timeout():
    try:
        i2c_devices = i2c_bus.scan()
        print("\n## I2C device addresses found:")
        print(">", [(device_address, hex(device_address)) for device_address in i2c_devices])
    finally:
        i2c_bus.unlock()
    if SHT40_SENSOR not in i2c_devices:
        print("!! SHT40 not found at", hex(SHT40_SENSOR), "- SHT40 readout disabled.")
        sht40_enabled = False
else:
    print("!! I2C lock timeout during startup scan; continuing without scan.")
SHT40_MODES = (
    ("SERIAL_NUMBER", 0x89, "Serial number", 0.01),
    ("NOHEAT_HIGHPRECISION", 0xFD, "No heater, high precision", 0.01),
    ("NOHEAT_MEDPRECISION", 0xF6, "No heater, med precision", 0.005),
    ("NOHEAT_LOWPRECISION", 0xE0, "No heater, low precision", 0.002),
    ("HIGHHEAT_1S", 0x39, "High heat, 1 second", 1.1),
    ("HIGHHEAT_100MS", 0x32, "High heat, 0.1 second", 0.11),
    ("MEDHEAT_1S", 0x2F, "Med heat, 1 second", 1.1),
    ("MEDHEAT_100MS", 0x24, "Med heat, 0.1 second", 0.11),
    ("LOWHEAT_1S", 0x1E, "Low heat, 1 second", 1.1),
    ("LOWHEAT_100MS", 0x15, "Low heat, 0.1 second", 0.11),
    )


##------------------------------------------------------------------------------
def sht40_crc(data):
    """Compute Sensirion CRC-8 for a two-byte SHT40 payload."""
    crc = 0xFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x80:
                crc = ((crc << 1) ^ 0x31) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
    return crc


##------------------------------------------------------------------------------
def validate_sht40_crc(rx_bytes):
    """Validate both CRC bytes returned by the SHT40 sensor."""
    if sht40_crc(rx_bytes[0:2]) != rx_bytes[2]:
        raise RuntimeError("SHT40 temperature CRC mismatch")
    if sht40_crc(rx_bytes[3:5]) != rx_bytes[5]:
        raise RuntimeError("SHT40 humidity CRC mismatch")


##------------------------------------------------------------------------------
def read_sensor():
    """
    Read measurement data from Sensirion SHT40.

    Returns
    -------
    * t_degC : float
    * rh_pRH : float
    """
    mode = SHT40_MODES[1]  # NOHEAT_HIGHPRECISION

    if not sht40_enabled:
        return None, None
    assert i2c_bus is not None  # sht40_enabled implies a bus
    if not lock_i2c_with_timeout():
        raise RuntimeError("I2C lock timeout while reading SHT40")

    try:
        # print ("\n## Reading sensor data...")
        i2c_bus.writeto(SHT40_SENSOR, bytearray([mode[1]]))
        time.sleep(mode[-1])
        rx_bytes = bytearray(6)
        i2c_bus.readfrom_into(SHT40_SENSOR, rx_bytes)
        validate_sht40_crc(rx_bytes)
        # print('>', rx_bytes, len(rx_bytes))
        t_ticks = rx_bytes[0] * 256 + rx_bytes[1]
        rh_ticks = rx_bytes[3] * 256 + rx_bytes[4]
        t_degC = -45 + 175 * t_ticks / 65535  # 2^16 - 1 = 65535
        rh_pRH = -6 + 125 * rh_ticks / 65535
        if (rh_pRH > 100):
            rh_pRH = 100
        if (rh_pRH < 0):
            rh_pRH = 0
        # print('> temperature:', t_degC)
        # print('> humidity:', rh_pRH)

        return t_degC, rh_pRH

    finally:
        i2c_bus.unlock()


print("\n## Reading sensor data...")
try:
    t_degC, rh_pRH = read_sensor()
    last_sensor_reading = (t_degC, rh_pRH)
    last_sensor_read_monotonic = time.monotonic()
    print('> temperature:', t_degC)
    print('> humidity:', rh_pRH)
except Exception as e:
    print("!! Initial sensor read failed:", e)


##==============================================================================
print("\n**********************")
print(  "**** Matrix Clock ****")
print(  "**********************")

## Define fonts
font_clock_day = bitmap_font.load_font("IBMPlexMono-Medium-24_jep.bdf")
# font_sensor_day = bitmap_font.load_font("6x10.bdf")  # ugly
font_sensor_day = bitmap_font.load_font("helvR10.bdf")
font_sensor_night = terminalio.FONT
font_clock_night = terminalio.FONT
font_sensor_night = font_sensor_day
font_clock_night = font_sensor_day

## Create labels for the display text
clock_label = Label(font_clock_day)
sensor_label = Label(font_sensor_day)
clock_label.color = color[4]
sensor_label.color = color[4]
## Place the labels
clock_label.y = display.height // 3
sensor_label.y = 26

## Create a display group for the labels
group = displayio.Group()
display.root_group = group
## Add the labels to the group
group.append(clock_label)
group.append(sensor_label)
group.append(status_tile_grid)


##------------------------------------------------------------------------------
def set_status_corner(left, color_index):
    """Render a small square marker in the requested top corner."""
    if left:
        start_x = 0
    else:
        start_x = display.width - STATUS_MARKER_SIZE

    for x in range(start_x, start_x + STATUS_MARKER_SIZE):
        for y in range(STATUS_MARKER_SIZE):
            status_bitmap[x, y] = color_index


##------------------------------------------------------------------------------
def update_status_markers(now_monotonic):
    """Show top-corner status markers for stale NTP sync and missing network."""
    blink_phase_on = (not BLINK) or (int(now_monotonic) % 2 == 1)
    ntp_never_synced = ts_lastntpsync is None
    ntp_overdue = (
        ts_lastntpsync is not None
        and now_monotonic > ts_lastntpsync + NTP_INTERVAL
    )
    no_network = not esp.is_connected

    left_marker_on = False
    if ntp_sync_in_progress or ntp_never_synced:
        left_marker_on = blink_phase_on
    elif ntp_overdue:
        left_marker_on = True

    set_status_corner(True, 1 if left_marker_on else 0)
    set_status_corner(False, 2 if no_network else 0)
    update_status_neopixel(blink_phase_on, ntp_never_synced, ntp_overdue, no_network)


##------------------------------------------------------------------------------
def update_status_neopixel(blink_phase_on, ntp_never_synced, ntp_overdue, no_network):
    """Mirror network/NTP status on the built-in NeoPixel."""
    global last_neopixel_color

    if status_neopixel is None:
        return

    if ntp_sync_in_progress:
        color_rgb = (0, 0, 32) if blink_phase_on else (0, 0, 0)      # blue blink
    elif no_network:
        color_rgb = (48, 0, 0)                                         # red
    elif ntp_never_synced:
        color_rgb = (48, 20, 0) if blink_phase_on else (0, 0, 0)       # amber blink
    elif ntp_overdue:
        color_rgb = (48, 20, 0)                                         # amber
    else:
        color_rgb = (0, 8, 0)                                           # dim green

    if color_rgb != last_neopixel_color:
        status_neopixel[0] = color_rgb
        last_neopixel_color = color_rgb


##------------------------------------------------------------------------------
def update_display(*, now: time.struct_time | tuple | None=None):
    """Update the clock display with the current time and sensor readings."""
    global last_sensor_read_monotonic
    global last_sensor_reading

    ## Compare the different time sources for debugging purposes (and fun)
    # now_monotonic = time.monotonic()
    now_time = time.time()
    now_monotonic = time.monotonic()
    now_rtc = rtc.datetime
    # print(f"## Monotonic: {now_monotonic}")
    # print(f"## Time:      {now_time}")
    # print(f"## UTC @ Time: {time.localtime(now_time)}")
    # print(f"## UTC @ RTC:  {now_rtc}")
    print()
    print(f"## CET @ Time: {datetime_util.localtime_toString(time.localtime(now_time))}")
    print(f"## CET @ RTC:  {datetime_util.localtime_toString(now_rtc)}")

    if now is None:
        ## Use the RTC (already NTP-synced) for display – avoids blocking network calls
        offset = datetime_util.daylightSavingOffset(now_time)  # TZ offset in seconds (CET/CEST)
        now = time.localtime(time.mktime(now_rtc) + offset)  # CET/CEST
    hours = now[3]
    minutes = now[4]
    seconds = now[5]
    weekday = now[6]
    if weekday in [5, 6]:  # Saturday or Sunday
        wakeup_hour = 8
    else:
        wakeup_hour = 7

    if int(hours) >= 20 or int(hours) < wakeup_hour:
        ## Evening hours to morning
        clock_label.font = font_clock_night
        clock_label.color = color[1]
        sensor_label.font = font_sensor_night
        sensor_label.color = color[1]
    else:
        ## Daylight hours
        clock_label.font = font_clock_day
        clock_label.color = color[3]
        sensor_label.font = font_sensor_day
        sensor_label.color = color[3]

    if BLINK:
        colon = ":" if seconds % 2 else " "
    else:
        colon = ":"

    ## Format the time string --------------------------------------------------
    time_str_display = "{:d}{}{:02d}".format(hours, colon, minutes)
    # time_str_stdout = "{}:{:02d}".format(time_str_display, seconds)
    clock_label.text = time_str_display
    ## bounding_box liefert 4 Werte; die Annotation in adafruit_display_text ist falsch (Tuple[int, int])
    bbx, bby, bbwidth, bbh = clock_label.bounding_box  # pyright: ignore

    clock_label.x = round(display.width / 2 - bbwidth / 2)  # centered
    clock_label.y = display.height // 3
    if DEBUG:
        print("## clock_label bounding box: {},{},{},{}".format(bbx, bby, bbwidth, bbh))
        print("## clock_label x: {} y: {}".format(clock_label.x, clock_label.y))

    ## Format the sensor string ------------------------------------------------
    if now_monotonic - last_sensor_read_monotonic >= SENSOR_READ_INTERVAL:
        try:
            last_sensor_reading = read_sensor()
            last_sensor_read_monotonic = now_monotonic
        except Exception as e:
            print("!! Sensor read failed:", e)

    t_degC, rh_pRH = last_sensor_reading
    if t_degC is None or rh_pRH is None:
        sensor_str = "--.-°  --.-%"
    else:
        sensor_str = "{:.1f}°  {:.1f}%".format(t_degC, rh_pRH)

    sensor_label.text = sensor_str
    ## bounding_box liefert 4 Werte; die Annotation in adafruit_display_text ist falsch (Tuple[int, int])
    bbx, bby, bbwidth, bbh = sensor_label.bounding_box  # pyright: ignore
    sensor_label.x = round(display.width / 2 - bbwidth / 2)  # centered
    sensor_label.y = 26
    update_status_markers(now_monotonic)
    if DEBUG:
        print("## sensor_label bounding box: {},{},{},{}".format(bbx, bby, bbwidth, bbh))
        print("## sensor_label x: {} y: {}".format(sensor_label.x, sensor_label.y))


##------------------------------------------------------------------------------
async def clocktick():
    """Check if NTP sync is due and update the clock display."""
    if not DEBUG:
        await maintain_wifi_connection()
        await sync_time_via_ntp()
    update_display()


##******************************************************************************
##******************************************************************************

##==============================================================================
async def main():
    """Clock main routine."""
    ## Display whatever time is on the board
    update_display()

    ## Init co-routines (cooperative tasks) for basic clock function
    # asyncio.create_task(_clocktick())
    # asyncio.create_task(_update_clock(lock))
    # asyncio.create_task(_sync_time_NTP(lock, ntp))

    while True:
        try:
            await clocktick()
        except Exception as e:
            print("!! Unhandled error in main loop:", e)
        ## Drift compensation:
        ## Compute how many milliseconds are left until the next full second.
        ## This prevents the display from slowly "drifting".
        # now_mono = time.monotonic()
        # ms_in_second = (now_mono % 1) * 1000  # Extract millisecond fraction
        # ms_to_next_second = 1000 - ms_in_second
        # await asyncio.sleep(ms_to_next_second / 1000)
        ## Simple fixed delay (no drift compensation)
        await asyncio.sleep(1)


# try:
#     asyncio.run(main())
# finally:
#     ## Clear retained state
#     _ = asyncio.new_event_loop()
asyncio.run(main())
