"""Warm hands: pinch the very tip of its tail between finger and thumb and keep still. One more light
for every tenth of a degree it warms up, and the eye goes from blue to red. Light all 18 to win! Then
the yellow lights show your time, one for every 3 seconds; purple is the best. Front flipper: start again."""
NAME = "Warm hands"
COLOUR = "red"
STEP = 0.1                       # degrees for each light
PER_LIGHT = 3                    # seconds for each light when showing the time


def init(dino):
    dino.my.base = None          # the temperature at the start; read on the first update


def restart(dino):
    my = dino.my
    my.base = dino.temperature
    my.t = dino.temperature      # smoothed
    my.clock = -1.0              # seconds since you started warming it; -1 = not yet
    my.most = 0                  # the most lights reached this go
    my.won = -1.0                # the time it took; -1 = not won yet


def update(dino):
    my = dino.my
    if my.base is None or dino.front_flipper.pressed:
        if my.base is not None:
            dino.beep(0.05)
        restart(dino)
    my.t += (dino.temperature - my.t) * min(dino.dt / 0.5, 1)
    n = int((my.t - my.base) / STEP + 0.01)            # whole lights earned
    n = min(max(n, 0), 18)

    if my.won >= 0:                                    # show the time until the front flipper is touched
        lights = int(my.won / PER_LIGHT) + 1
        dino.leds.bar(min(lights, 18) / 18.0, (120, 90, 0))
        best = dino.saved.get("best", 0)
        if best > 0:
            b = min(int(best / PER_LIGHT), 17)
            if b != lights - 1:
                dino.leds[b] = (60, 0, 120)
        new_best = best > 0 and my.won <= best
        dino.eye = dino.hsv(dino.time) if new_best else "red"
        return

    if my.clock < 0 and (n >= 1 or dino.tail.touched):
        my.clock = 0.0
    if my.clock >= 0:
        my.clock += dino.dt
    if n > my.most:
        my.most = n
        dino.tone(1500 + 150 * n, 0.04)
    for i in range(18):
        dino.leds[i] = dino.mix("blue", "red", i / 17.0) if i < n else "off"
    dino.eye = dino.mix("blue", "red", n / 18.0)
    if n >= 18:
        my.won = round(my.clock, 1)
        if dino.saved.get("best", 0) <= 0 or my.won < dino.saved["best"]:
            dino.saved["best"] = my.won
        dino.tone(4000, 0.5)
