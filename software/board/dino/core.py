"""Dino: everything a behaviour can read and control. The reference for behaviour writers is
software/API.md; keep the two in step.

The host fills a Reading from the hardware each frame and passes it to Dino._frame(), which turns raw
readings into the things behaviours ask for (which way is up, shaken, falling, height, heading...).
Nothing here touches hardware."""
import math

from . import colour
from .leds import Leds
from .touch import Pad, Slider

PAD_NAMES = ("snout", "tail", "front_flipper", "rear_flipper")
DEFAULT_BRIGHTNESS = 0.3
BEEP_HZ = 4000                  # the buzzer's own pitch (MLT-5020, 4 kHz): its loudest
SEA_LEVEL = 1013.25

# Thresholds for the movement events. Free fall is tuned on a recording of real jumps with the board
# in the hand (2026-12-11, tests/data/jumps.txt); the rest on the simulator only.
# In the air a hand-held board does not read nothing: the arm moves, and it wobbles between 0 and
# 0.8 g. So a fall starts when it is clearly light, and lasts until it lands with a bump or has been
# back to normal for a moment. (The first version ended at the first reading over 0.35 g, and timed
# jumps of 0.3 to 0.45 s as 0.1 s.)
FALL_BELOW_G = 0.5              # total acceleration under this ...
FALL_AFTER = 0.05               # ... for this long, is free fall
LAND_G = 1.3                    # it ends with a bump harder than this,
CALM_G, CALM_FOR = 0.75, 0.1    # or when the acceleration has been back over CALM_G for this long
SHAKE_FULL = 1.5                # change of acceleration per frame, in g, that counts as shaking flat out
SHAKE_ON, SHAKE_OFF = 0.5, 0.25
TAP_JERK = 0.8
MOVING_JERK, MOVING_SPIN = 0.05, 8.0


class Vec:
    """Three numbers with names: .x .y .z"""

    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = x, y, z

    def _set(self, v):
        self.x, self.y, self.z = v

    def __repr__(self):
        return "(%.2f, %.2f, %.2f)" % (self.x, self.y, self.z)


class My:
    """An empty object for a behaviour's own variables: dino.my.score = 0"""


class Compass:
    """Finds the compass chip's own offset, so that dino.heading and dino.magnet mean something.

    The chip reads the Earth's field plus a fixed field from the board itself (the chip's own zero, the
    cell, the buzzer's magnet). On the first board measured (2026-12-11, tests/data/tumble.txt) that
    fixed part was about 39 microtesla, against the Earth's 19 across the ground: enough to stop the
    heading ever going all the way round. As the board is turned about, the readings lie on a ball whose
    middle is the fixed part and whose size is the Earth's field. add() takes readings while the board
    is turning and keeps a running least-squares fit of that ball. Readings that are far off the ball
    (a magnet nearby) are left out once the ball is known."""
    SCALE = 50.0                # readings are divided by this for the sums: small floats on the board
    FORGET = 0.997              # each new reading makes the old ones count this much: about 300 remembered
    RIDGE = 2.0                 # holds whatever the readings do not settle at what was believed before
    OUTLIER = 15.0              # microtesla off the ball: a magnet, not the Earth
    APART = 1.5                 # microtesla a reading must differ from the last one used

    def __init__(self):
        self.centre = [0.0, 0.0, 0.0]       # the fixed part, microtesla
        self.strength = 0.0                 # the Earth's field here; 0 until it has been worked out
        self._clear()

    def _clear(self):
        self._a = [0.0] * 10                # sums for the fit: the top half of a 4 by 4 table
        self._b = [0.0] * 4
        self._n = 0.0
        self._ref = None                    # readings are measured from here in the sums
        self._last = None
        self._bad = 0
        self._open = 0                      # readings still to take without asking if they fit
        self._due = 0

    def set(self, centre, strength=0.0):
        """Start from an offset worked out before (kept by the host between sessions)."""
        self.centre = [float(v) for v in centre[:3]]
        self.strength = float(strength)
        self._clear()

    def add(self, m):
        """One reading (x, y, z in microtesla), taken while the board is being turned. True if it was used."""
        last = self._last
        if last is not None and abs(m[0] - last[0]) + abs(m[1] - last[1]) + abs(m[2] - last[2]) < self.APART:
            return False
        self._last = m
        c = self.centre
        if self.strength > 0 and self._open <= 0:
            off = math.sqrt((m[0] - c[0]) ** 2 + (m[1] - c[1]) ** 2 + (m[2] - c[2]) ** 2) - self.strength
            if abs(off) > self.OUTLIER:
                self._bad += 1
                if self._bad > 100:         # nothing fits any more: something on the board changed. Learn again
                    self._clear()
                    self._open = 150
                return False
            if self._bad > 0:
                self._bad -= 1
        elif self._open > 0:
            self._open -= 1
        if self._ref is None:
            self._ref = (c[0], c[1], c[2])
        ref, k = self._ref, self.FORGET
        px, py, pz = (m[0] - ref[0]) / self.SCALE, (m[1] - ref[1]) / self.SCALE, (m[2] - ref[2]) / self.SCALE
        f = (2 * px, 2 * py, 2 * pz, 1.0)
        y = px * px + py * py + pz * pz
        a, at = self._a, 0
        for i in range(4):
            for j in range(i, 4):
                a[at] = a[at] * k + f[i] * f[j]
                at += 1
            self._b[i] = self._b[i] * k + f[i] * y
        self._n = self._n * k + 1
        self._due += 1
        if self._due >= 10:
            self._due = 0
            self._solve()
        return True

    def _solve(self):
        """The ball that fits best: |p - q|^2 = rho^2, written as p.p = 2 q.p + (rho^2 - q.q), which is a
        straight-line fit for q and the bracket."""
        ref, c, s = self._ref, self.centre, self.SCALE
        q = [(c[i] - ref[i]) / s for i in range(3)]
        rho = (self.strength or 45.0) / s
        before = q + [rho * rho - q[0] * q[0] - q[1] * q[1] - q[2] * q[2]]
        rows, at = [[0.0] * 5 for _ in range(4)], 0
        for i in range(4):
            for j in range(i, 4):
                rows[i][j] = rows[j][i] = self._a[at]
                at += 1
            rows[i][i] += self.RIDGE
            rows[i][4] = self._b[i] + self.RIDGE * before[i]
        for i in range(4):                  # Gaussian elimination, biggest number first
            big = i
            for r in range(i + 1, 4):
                if abs(rows[r][i]) > abs(rows[big][i]):
                    big = r
            if abs(rows[big][i]) < 1e-9:
                return
            rows[i], rows[big] = rows[big], rows[i]
            for r in range(i + 1, 4):
                k = rows[r][i] / rows[i][i]
                for j in range(i, 5):
                    rows[r][j] -= k * rows[i][j]
        t = [0.0] * 4
        for i in (3, 2, 1, 0):
            t[i] = (rows[i][4] - sum(rows[i][j] * t[j] for j in range(i + 1, 4))) / rows[i][i]
        size = t[3] + t[0] * t[0] + t[1] * t[1] + t[2] * t[2]
        if size <= 0 or self._n < 30:
            return
        strength = s * math.sqrt(size)
        if not 20.0 <= strength <= 75.0:    # the Earth's field is 22 to 67 everywhere: this is not it
            return
        self.centre = [ref[i] + s * t[i] for i in range(3)]
        self.strength = strength


class Reading:
    """What the hardware reports each frame, already in the dinosaur's own directions and units.
    x points out of the nose, y out of the back (the LED edge), z out of the picture side."""

    def __init__(self):
        self.pads = {name: False for name in PAD_NAMES}
        self.slider_touched = False
        self.slider_pos = 0.5               # 0 head to 1 tail
        self.accel = (0.0, 1.0, 0.0)        # g; the direction pointing at the sky reads +1 (here: standing)
        self.spin = (0.0, 0.0, 0.0)         # degrees per second
        self.mag = (20.0, -43.0, 0.0)       # microtesla
        self.temperature = 20.0             # degrees C
        self.humidity = 50.0                # percent
        self.pressure = SEA_LEVEL           # hPa
        self.lux = 200.0
        self.battery = 1.0                  # 0 to 1
        self.plugged_in = False
        self.tapped = None                  # True / False from a hardware tap detector; None = work it out here


def height_between(p0, p):
    """Metres climbed going from pressure p0 to pressure p (hPa): the international barometric formula."""
    return 44330.0 * ((p0 / SEA_LEVEL) ** 0.1903 - (p / SEA_LEVEL) ** 0.1903)


class Dino:
    def __init__(self, n_leds=18):
        self.leds = Leds(n_leds)
        self.snout, self.tail = Pad(), Pad()
        self.front_flipper, self.rear_flipper = Pad(), Pad()
        self.slider = Slider(n_leds)
        self.accel, self.spin = Vec(0.0, 1.0, 0.0), Vec()
        self.field = Vec(20.0, -43.0, 0.0)
        self.compass = Compass()            # kept from one behaviour to the next
        self.saved = {}
        self._last_accel = None
        self._mag_seen = None
        self._upward = None                 # which way is up, smoothed: for the heading
        self._turning = 0.0
        self._reset()

    # ---- used by the host --------------------------------------------------------------------------
    def _reset(self):
        """Fresh start for a behaviour. Touch and movement carry on; time, memory and lights start again."""
        self.time, self.dt = 0.0, 1.0 / 30
        self.my = My()
        self.leds.clear()
        self._eye = (0.0, 0.0, 0.0)
        self._brightness = DEFAULT_BRIGHTNESS
        self._sound = None                  # ("tone", hz, seconds) or ("quiet",) waiting for the host
        self.up = "spine"
        self.shake, self.shaken, self.tapped = 0.0, False, False
        self._shaking = False
        self.still = 0.0
        self.falling, self.airtime = False, 0.0
        self._low_g, self._calm, self._since_tap = 0.0, 0.0, 1.0
        self.temperature, self.humidity, self.pressure = 20.0, 50.0, SEA_LEVEL
        self.lux, self.light = 200.0, 0.5
        self.heading, self.magnet = 0.0, 45.0
        self.battery, self.plugged_in = 1.0, False
        self._zero_pressure = None
        self.height = 0.0

    def _frame(self, r, dt):
        """Take one Reading and move time on by dt seconds."""
        self.dt = dt
        self.time += dt
        for name in PAD_NAMES:
            getattr(self, name)._update(r.pads.get(name, False), dt)
        self.slider._update(r.slider_touched, r.slider_pos, dt)
        self._movement(r, dt)
        self.temperature, self.humidity, self.pressure = r.temperature, r.humidity, r.pressure
        if self._zero_pressure is None:
            self._zero_pressure = r.pressure
        self.height = height_between(self._zero_pressure, r.pressure)
        self.lux = r.lux if r.lux > 0 else 0.0
        self.light = min(math.log(1.0 + self.lux) / math.log(30001.0), 1.0)   # 0 dark, 1 at 30,000 lux
        self._magnetism(r.mag)
        self.battery, self.plugged_in = r.battery, r.plugged_in

    def _magnetism(self, mag):
        if mag != self._mag_seen:                        # a new reading from the compass chip
            self._mag_seen = mag
            if self._turning > 15.0:                     # being turned: this is how the chip's offset is found
                self.compass.add(mag)
        c = self.compass.centre
        fx, fy, fz = mag[0] - c[0], mag[1] - c[1], mag[2] - c[2]
        self.field._set((fx, fy, fz))
        self.magnet = math.sqrt(fx * fx + fy * fy + fz * fz)
        # The heading: where the nose points, measured on the ground, whatever the tilt. `up` is which way
        # is up; the part of the field across the ground points north. In these axes (x nose, y back,
        # z out of the picture) east is up x field, worked out the usual way.
        ux, uy, uz = self._upward or (0.0, 0.0, 1.0)
        along = fx * ux + fy * uy + fz * uz
        east, north = uy * fz - uz * fy, fx - along * ux
        if abs(east) + abs(north) > 2.0:                 # else the nose is straight up or down: keep the last
            self.heading = math.degrees(math.atan2(east, north)) % 360.0

    def _movement(self, r, dt):
        ax, ay, az = r.accel
        self.accel._set(r.accel)
        self.spin._set(r.spin)
        big = max(abs(ax), abs(ay), abs(az))
        if big > 0.5:                                    # otherwise keep the last answer
            if big == abs(ax):
                self.up = "nose" if ax > 0 else "tail"
            elif big == abs(ay):
                self.up = "spine" if ay > 0 else "belly"
            else:
                self.up = "face" if az > 0 else "underside"
        total = math.sqrt(ax * ax + ay * ay + az * az)
        if 0.7 < total < 1.3:                            # near enough at rest: this is which way is up
            u = self._upward or (0.0, 0.0, 0.0)
            k = 1.0 - math.exp(-dt / 0.2)                # steadied, so a wobble does not swing the heading,
            if self._upward is None or (abs(total - 1.0) < 0.12 and (u[0] * ax + u[1] * ay + u[2] * az) / total < 0.94):
                k = 1.0                                  # but turned right over (20 degrees or more): believe it at once
            u = (u[0] + (ax / total - u[0]) * k, u[1] + (ay / total - u[1]) * k, u[2] + (az / total - u[2]) * k)
            size = math.sqrt(u[0] * u[0] + u[1] * u[1] + u[2] * u[2])
            if size > 0.2:
                self._upward = (u[0] / size, u[1] / size, u[2] / size)
        # free fall: clearly light for long enough to be sure, until a bump or a moment back at normal
        if not self.falling:
            self._low_g = self._low_g + dt if total < FALL_BELOW_G else 0.0
            if self._low_g >= FALL_AFTER:
                self.falling, self._calm = True, 0.0
        else:
            self._low_g += dt
            self._calm = self._calm + dt if total > CALM_G else 0.0
            if total > LAND_G or self._calm >= CALM_FOR:
                self.airtime = self._low_g - self._calm
                self.falling, self._low_g = False, 0.0
        # shaking and tapping: how much the acceleration changed since the last frame
        last = self._last_accel or r.accel
        self._last_accel = r.accel
        jerk = math.sqrt((ax - last[0]) ** 2 + (ay - last[1]) ** 2 + (az - last[2]) ** 2)
        was_calm = self.shake < 0.3
        self.shake += (min(jerk / SHAKE_FULL, 1.0) - self.shake) * (1.0 - math.exp(-dt / 0.15))
        self.shaken = False
        if not self._shaking and self.shake > SHAKE_ON:
            self._shaking = self.shaken = True
        elif self._shaking and self.shake < SHAKE_OFF:
            self._shaking = False
        self._since_tap += dt
        if r.tapped is None:
            self.tapped = jerk > TAP_JERK and was_calm and self._since_tap > 0.25
        else:
            self.tapped = bool(r.tapped)
        if self.tapped:
            self._since_tap = 0.0
        turning = self._turning = math.sqrt(r.spin[0] ** 2 + r.spin[1] ** 2 + r.spin[2] ** 2)
        self.still = 0.0 if (jerk > MOVING_JERK or turning > MOVING_SPIN) else self.still + dt

    def _take_sound(self):
        s, self._sound = self._sound, None
        return s

    # ---- for behaviours ----------------------------------------------------------------------------
    @property
    def eye(self):
        r, g, b = self._eye
        return (int(r), int(g), int(b))

    @eye.setter
    def eye(self, c):
        self._eye = colour.parse(c)

    @property
    def brightness(self):
        return self._brightness

    @brightness.setter
    def brightness(self, v):
        self._brightness = 0.0 if v < 0 else 1.0 if v > 1 else float(v)

    def every(self, seconds):
        """True on one update every so many seconds."""
        if seconds <= 0:
            return True
        return int(self.time / seconds) != int((self.time - self.dt) / seconds)

    def wave(self, seconds):
        """A number that swings smoothly 0 -> 1 -> 0 once in that many seconds."""
        if seconds <= 0:
            return 0.0
        return (1.0 - math.cos(2.0 * math.pi * self.time / seconds)) / 2.0

    def hsv(self, hue, sat=1.0, val=1.0):
        return colour.hsv(hue, sat, val)

    def mix(self, a, b, amount):
        return colour.mix(a, b, amount)

    def beep(self, seconds=0.1):
        """A beep at the buzzer's loudest pitch."""
        self._sound = ("tone", BEEP_HZ, seconds)

    def tone(self, hz, seconds=0.2):
        """A beep at another pitch. Returns at once; the host stops it when its time is up."""
        self._sound = ("tone", min(max(float(hz), 50.0), 12000.0), seconds)

    def quiet(self):
        self._sound = ("quiet",)

    def zero_height(self):
        """Make dino.height zero here."""
        self._zero_pressure = self.pressure
        self.height = 0.0
