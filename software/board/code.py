"""The Mosasauraboard's main program: start the host and never return.
The behaviours are in /behaviours; what they ask to keep is in /saved. See software/README.md."""
import glow
glow.on()                 # something to see while the rest loads (a couple of seconds)
import os
from dino.hw_board import Board
from dino.host import Host

glow.release()
board = Board()
# A flat battery: do not light anything, sleep until USB arrives. Otherwise each start-up dips the
# supply, the supervisor resets the module and the board loops (NOTES.md, "For firmware").
if board.battery_volts() < 3.5 and not board.vbus.value:
    board.sleep_until_plugged_in()
host = Host(board, "/behaviours", "/saved")

# Wi-Fi, if settings.toml names a network (the website's "Set up Wi-Fi" box writes it). Not on a low
# battery: the radio's bursts are the heaviest load on the board. Failing to join must not stop anything.
wifi_name = os.getenv("DINO_WIFI_NAME")
if wifi_name and (board.vbus.value or board.battery_volts() > 3.6):
    try:
        from dino import net
        net.join(host, wifi_name, os.getenv("DINO_WIFI_PASSWORD") or "", os.getenv("DINO_NAME") or "dino")
        board.show([(0, 0, 0)] * 18, (0, 0, 60))        # a blue eye: it is on the network
        board.sleep(0.4)
    except Exception as e:
        print("Wi-Fi:", e)
host.run()
