"""Shadow music: play it in the air! Hold your hand over its nose and move it closer and further
away. The closer your hand (the darker its nose), the higher the note and the more lights fill the back.
Take your hand away for silence. It learns how bright your room is, so give it a few waves first."""
NAME = "Shadow music"
COLOUR = "purple"
FORGET = 30                      # seconds to forget the brightest and darkest seen
SPAN = 0.15                      # the least difference (in dino.light) treated as "bright to dark"
NOTES = (1568, 1760, 2093, 2349, 2637, 3136, 3520, 4186, 4699)    # a pentatonic scale, G6 to D8


def init(dino):
    my = dino.my
    my.l = None                          # light at the nose, smoothed a little; set on the first update
    my.note = -1                         # which of NOTES is sounding; -1 silent
    my.since = 0.0                       # seconds since a note was started
    my.amount = 0.0


def update(dino):
    my = dino.my
    if my.l is None:
        my.l = dino.light
        my.hi = dino.light                   # the brightest seen lately
        my.lo = max(dino.light - 0.4, 0.0)   # the darkest: guess a hand's shadow until one is seen
    my.l += (dino.light - my.l) * min(dino.dt / 0.05, 1)
    forget = min(dino.dt / FORGET, 1)
    my.hi = my.l if my.l > my.hi else my.hi - (my.hi - my.l) * forget
    my.lo = my.l if my.lo > my.l else my.lo + (my.l - my.lo) * forget
    my.since += dino.dt

    span = my.hi - my.lo
    if span < SPAN:                      # too dark (or too even) to play: rest quietly
        dino.leds.fade(0.9)
        dino.leds.dot(dino.wave(6), (30, 0, 60), 2)
        dino.eye = (20, 0, 40)
        if my.note >= 0:
            dino.quiet()
            my.note = -1
        return

    shade = (my.hi - my.l) / span        # 0 in the open, 1 in the darkest shadow seen
    shade = min(max(shade, 0.0), 1.0)
    my.amount += (shade - my.amount) * min(dino.dt / 0.08, 1)
    a = my.amount
    c = dino.hsv(0.65 - 0.7 * a)         # blue in the open, through purple, to red and orange up close
    dino.leds.bar((a - 0.1) / 0.9, c)
    dino.eye = c if a > 0.1 else "off"

    if a < 0.1:                          # hand away: silence
        if my.note >= 0:
            dino.quiet()
            my.note = -1
        return
    note = min(int((a - 0.1) / 0.9 * len(NOTES)), len(NOTES) - 1)
    if (note != my.note and my.since > 0.08) or my.since > 0.4:     # a new note, or keep this one going
        dino.tone(NOTES[note], 0.5)
        my.note, my.since = note, 0.0
