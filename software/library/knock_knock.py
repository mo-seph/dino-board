"""Knock knock: tap a rhythm on the dinosaur, with a knuckle or on the tail pad. Each tap lights
the next light. Stop, and after a moment it plays your rhythm back to you with lights and clicks,
up to 16 taps. Touch the front flipper to hear the last rhythm again."""
NAME = "Knock knock"
COLOUR = "blue"
MOST = 16


def init(dino):
    dino.my.taps = []            # seconds of each tap after the first, while listening
    dino.my.song = []            # the last rhythm heard
    dino.my.state = "listen"
    dino.my.first = 0.0


def play(dino):
    my = dino.my
    my.state, my.began, my.next = "play", dino.time + 0.3, 0
    dino.leds.clear()


def update(dino):
    my = dino.my
    if my.state == "play" or not my.taps:          # while listening, the taps stay lit
        dino.leds.fade(0.85)
    if my.state == "play":
        t = dino.time - my.began
        if my.next < len(my.song) and t >= my.song[my.next]:
            dino.beep(0.03)
            dino.leds.dot(my.next / (MOST - 1.0), dino.hsv(my.next / MOST * 0.8), 0.8)
            dino.eye = "pink"
            my.next += 1
        else:
            dino.eye = dino.mix("off", dino.eye, 0.6)
        if my.next >= len(my.song) and t > my.song[-1] + 0.5:
            my.state = "listen"
            my.taps = []
        return
    knock = dino.tapped or dino.tail.pressed
    if knock and len(my.taps) < MOST:
        if not my.taps:
            my.first = dino.time
            dino.leds.clear()
        my.taps.append(dino.time - my.first)
        k = len(my.taps) - 1
        dino.leds[k] = dino.hsv(k / MOST * 0.8, 0.5)  # paler while listening
        dino.tone(2500, 0.02)
    if my.taps:
        longest = 0.0
        for k in range(1, len(my.taps)):
            longest = max(longest, my.taps[k] - my.taps[k - 1])
        wait = min(max(1.2, 1.6 * longest), 3.0)      # a pause longer than the rhythm's own gaps
        if len(my.taps) >= MOST:
            wait = 0.8
        if dino.time - my.first - my.taps[-1] > wait:
            my.song = my.taps
            play(dino)
            return
    elif dino.front_flipper.pressed and my.song:
        play(dino)
        return
    dino.eye = dino.mix("off", "blue", 0.3) if my.taps else "off"
