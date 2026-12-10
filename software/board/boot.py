"""Runs once at power-on, before USB starts. Decides who may write to the board's files: a computer
(the drive called CIRCUITPY shows up on USB, and the board cannot save anything) or the board itself (no
drive; scores are saved and the website can put behaviours on it over the cable).

The choice is one byte in the chip's non-volatile memory, which the website sets over the cable
(web/board.js, drive()): 1 = show the drive, 2 = hide it. If it has never been set, the drive is shown
only if a file called KEEP_USB_DRIVE is on the board.

Whatever the choice, the drive is shown if the snout is being touched as the board is switched on or
plugged in, or if anything at all goes wrong in here: never lock the owner out."""
import os

try:
    import glow
    glow.on()
except Exception as e:
    print("boot.py glow:", e)

show_drive = True
try:
    import microcontroller
    choice = 0
    try:
        choice = microcontroller.nvm[0]
    except Exception as e:
        print("boot.py nvm:", e)
    show_drive = choice == 1 or (choice != 2 and "KEEP_USB_DRIVE" in os.listdir("/"))
    if not show_drive:
        import time
        import busio
        import adafruit_mpr121
        i2c = busio.I2C(microcontroller.pin.GPIO42, microcontroller.pin.GPIO41, frequency=100000)
        touch = adafruit_mpr121.MPR121(i2c, address=0x5C)
        time.sleep(0.3)                         # let its baselines settle
        show_drive = bool(touch.touched() & (1 << 8))     # electrode 8 is the snout
        i2c.deinit()
except Exception as e:
    print("boot.py:", e)
    show_drive = True

if not show_drive:
    import storage
    storage.disable_usb_drive()
    storage.remount("/", readonly=False)
