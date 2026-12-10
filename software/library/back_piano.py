"""Back piano: slide or tap along the back to play notes, low at the tail and high at the head. The
light under your finger shows the note's colour: every C is red, every D orange, and so on. Hold the
front flipper to play an octave higher, or the rear flipper for an octave lower. Tap the tail for a
drum."""
NAME = "Back piano"
COLOUR = "cyan"
SCALE = (0, 2, 4, 5, 7, 9, 11)   # a major scale, in semitones above its first note
LOW = 1046.5                     # C6: the note at the tail. The row reaches F8 at the head
GAP = 0.1                        # seconds between notes at least: a fast slide is a run, not a buzz


def note_hz(n, octave):
    hz = LOW * 2 ** ((12 * (n // 7) + SCALE[n % 7]) / 12.0)
    shifted = hz * 2 ** octave
    return shifted if 500 <= shifted <= 9000 else hz       # past what the buzzer can do: stay put


def init(dino):
    my = dino.my
    my.led = None                # the LED of the note under the finger
    my.due = False               # a note is waiting for the gap to pass
    my.last = -1.0               # when the last note started
    my.glow = [0.0] * 18         # how brightly each key is still glowing after it was played
    my.drum = 0.0
    my.n = 0                     # the last note played: the eye shows its colour


def update(dino):
    my = dino.my
    s = dino.slider
    octave = (1 if dino.front_flipper.touched else 0) - (1 if dino.rear_flipper.touched else 0)
    if s.touched:
        at = s.pos * 17
        if s.pressed or my.led is None or abs(at - my.led) > 0.75:   # the slider is good to about one LED
            led = min(max(int(round(at)), 0), 17)
            if s.pressed or led != my.led:
                my.due = True
            my.led = led
        if dino.front_flipper.pressed or dino.rear_flipper.pressed:
            my.due = True
        if my.due and dino.time - my.last >= GAP:
            dino.tone(note_hz(17 - my.led, octave), 0.35)
            my.last, my.due, my.n = dino.time, False, 17 - my.led
            my.glow[my.led] = 1.0
        my.glow[my.led] = max(my.glow[my.led], 0.6)
    else:
        my.led, my.due = None, False
    if dino.tail.pressed:
        dino.beep(0.015)
        my.drum = 1.0

    pale = 0.35 if octave > 0 else 1.0           # high notes: pale keys; low notes: dark keys
    dark = 0.5 if octave < 0 else 1.0
    for i in range(18):
        g = my.glow[i]
        n = 17 - i
        dino.leds[i] = dino.hsv((n % 7) / 7.0, pale + (1 - pale) * g, (0.06 + 0.94 * g) * dark)
        my.glow[i] = g * 0.88
    dino.eye = dino.mix(dino.hsv((my.n % 7) / 7.0, 1, 0.5), "white", my.drum)
    my.drum *= 0.8
