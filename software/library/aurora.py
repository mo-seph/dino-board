"""Aurora: northern lights drift slowly along its back, for watching and doing nothing. Tip it and the
colours flow downhill. Cover its nose and they go deep and dark. Tap it to send a ripple. Slide a finger
along the back to set how bright: towards the head is dimmer. It remembers. No sounds."""
import math

NAME = "Aurora"
COLOUR = "cyan"


def init(dino):
    my = dino.my
    my.phase = 0.0               # how far the bands have drifted
    my.flow = 0.0                # drift speed, smoothed
    my.base = None               # the room's light, followed slowly; set on the first update
    my.deep = 0.0                # 0 normal to 1 deep (nose covered)
    my.ripples = []              # [centre position, age in seconds]


def update(dino):
    my = dino.my
    if my.base is None:
        my.base = dino.light
    my.base += (dino.light - my.base) * min(dino.dt / 20.0, 1)
    if dino.light > my.base:
        my.base = dino.light
    deep = min(max((my.base - dino.light) / 0.2, 0.0), 1.0)    # darker than the room: deepen
    my.deep += (deep - my.deep) * min(dino.dt / 1.0, 1)

    if dino.slider.touched:
        dino.saved["bright"] = round(0.06 + 0.5 * dino.slider.pos, 2)
    dino.brightness = dino.saved.get("bright", 0.25)

    tilt = min(max(dino.accel.x, -1.0), 1.0)          # nose down is negative: flow towards the head
    my.flow += (0.03 + 0.25 * tilt - my.flow) * min(dino.dt / 1.5, 1)
    my.phase += my.flow * dino.dt
    if dino.tapped and len(my.ripples) < 3:
        my.ripples.append([0.5, 0.0])

    t, d, p = dino.time, my.deep, my.phase
    for r in my.ripples:
        r[1] += dino.dt
    my.ripples = [r for r in my.ripples if r[1] < 1.5]
    for i in range(18):
        x = i / 17.0 - p
        band = 0.5 + 0.5 * math.sin(x * 9.0 + t * 0.4) * math.sin(x * 4.0 - t * 0.23)
        hue = 0.36 + 0.14 * math.sin(x * 3.0 + t * 0.1) + 0.12 * band     # greens, teals, blues
        hue += 0.25 * d                                                   # deep: towards blue and purple
        val = 0.15 + 0.85 * band * band
        sat = 0.75 + 0.25 * d
        val *= 1.0 - 0.4 * d
        c = dino.hsv(hue, sat, val)
        for r in my.ripples:                                              # a ring spreading out from the middle
            k = 1.0 - abs(abs(i / 17.0 - r[0]) - r[1] * 0.4) * 8.0
            if k > 0:
                c = dino.mix(c, (180, 230, 255), k * (1.0 - r[1] / 1.5))
        dino.leds[i] = c
    dino.eye = dino.hsv(0.45 + 0.25 * d, 1, 0.15)
