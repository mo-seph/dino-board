"""Binary counter: the lights show a number in binary. Each light is worth double the one after it: the
tail light is 1, the next 2, then 4, 8, 16 and so on; add up the lit ones. Touch the tail to add one,
the rear flipper to take one away, the front flipper to double it. Hold the tail or rear flipper to
count fast. Hold both flippers together for a second to go back to 0. The eye blinks red when it goes
past the end."""
NAME = "Binary counter"
COLOUR = "green"
BITS = 18
TOP = (1 << BITS) - 1            # the biggest number 18 lights can show: 262143


def init(dino):
    my = dino.my
    n = dino.saved.get("n", 0)
    my.n = n if isinstance(n, int) and 0 <= n <= TOP else 0
    my.blink = 0.0               # seconds of eye-blinking left
    my.next = 0.0                # when a held pad counts again
    my.cleared = False


def change(dino, n):
    """Set the number; anything outside 0 to TOP wraps round, and the eye blinks."""
    my = dino.my
    if n < 0 or n > TOP:
        my.blink = 1.0
        dino.tone(1500, 0.3)
    my.n = n & TOP
    dino.saved["n"] = my.n


def repeat(dino, pad, step):
    """Touching a pad counts once; holding it counts on by itself, faster and faster."""
    my = dino.my
    if pad.pressed:
        change(dino, my.n + step)
        dino.tone(3000 if step > 0 else 2200, 0.02)
        my.next = dino.time + 0.5
    elif pad.touched and dino.time >= my.next:
        change(dino, my.n + step)
        my.next = dino.time + max(0.03, 0.2 - 0.05 * pad.held)


def update(dino):
    my = dino.my
    front, rear = dino.front_flipper, dino.rear_flipper
    both = front.touched and rear.touched        # both flippers: going back to 0, so neither counts
    if not front.touched and not rear.touched:
        my.cleared = False
    repeat(dino, dino.tail, 1)
    if not front.touched and not my.cleared:
        repeat(dino, rear, -1)
    if front.pressed and not rear.touched and not my.cleared:
        change(dino, my.n * 2)
        dino.tone(3500, 0.03)
    held = min(front.held, rear.held) if both else 0
    if held >= 1 and not my.cleared:
        change(dino, 0)
        my.cleared = True
        dino.tone(2000, 0.2)
    fading = 1 - min(held, 1) * 0.8 if both and not my.cleared else 1.0     # holding both dims them
    for i in range(BITS):
        bit = BITS - 1 - i                       # LED 17, at the tail, is worth 1
        if (my.n >> bit) & 1:
            dino.leds[i] = dino.hsv(bit / 22.0, 1, fading)    # each place has its own colour
        else:
            dino.leds[i] = "off"                 # an empty place
    if my.blink > 0:
        my.blink -= dino.dt
        dino.eye = "red" if int(my.blink * 6) % 2 == 0 else "off"
    else:
        dino.eye = (0, 25, 0)                    # so that 0, with every light out, still looks alive
