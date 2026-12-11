#!/usr/bin/env python3
"""The printed case for the DinoLight board: a cover over the parts side with a mosasaur's face on it.

    python3 case/make_case.py            # everything: surface, OpenSCAD, checks, pictures
    python3 case/make_case.py --surface  # only the outer surface and its picture (quick, for sculpting)

How it is made. The outer surface is a height map, sculpted here with numpy: one height for every
0.25 mm square, measured up from the parts side of the board. It is written out as a solid
(build/top.stl). case.scad (OpenSCAD) then cuts that solid to the board's outline plus the rim, and takes
away the board's recess, the hollow for the parts, the LED pockets and the holes. The hollow's ceiling is
the same surface moved down by the roof thickness, so the shell is the same thickness everywhere and thin
where it has to glow.

Coordinates. Sculpting is done in board coordinates as KiCad shows the parts side: X to the right (head on
the right), Y DOWN, mm. The model flips Y (model y = -Y) so that it is right-handed with z up, away from
the board: z = 0 is the parts side of the board, the board itself is z = -1.6 to 0. Printed as modelled,
the rim is on the bed and the face is on top.

The numbers that matter are in P below. Board facts come from board.json (tools/case_board.py)."""
import json
import math
import os
import struct
import subprocess
import sys

import numpy as np
from matplotlib.path import Path
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter, minimum_filter
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, 'build')
OPENSCAD = '/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD'

P = dict(
    pitch=0.25,          # mm between heights of the outer surface
    rim=2.0,             # the case goes this far past the board's edge
    slot=0.3,            # gap between the board's edge and the rim, all round
    rim_below=2.4,       # the rim comes down this far beside the board (the board is 1.6 thick)
    ledge=1.8,           # width of the step the board's edge rests against, where no part is in the way
    roof=1.4,            # shell thickness over the hollow
    thin=0.6,            # wall beside and above each spine LED
    led_floor=0.6,       # floor of each LED pocket, the part that glows on the bare face of the board
    eye_wall=0.6,        # wall over the eye LED
    eye_r=2.9,           # the wall over the eye is thin out to about here, then thickens to the roof's thickness
    eye_ball=3.05,       # radius of the raised eyeball (and of the eye as a separately coloured part)
    eye_min=0.75,        # no wall of the eye is thinner than this measured sideways (two lines of a 0.4 mm nozzle)
    tail_gap=10.0,       # the case ends this far from the temperature sensor, across the tail fin's upper lobe
    end_wall=1.6,
    fillet=2.0,          # rounding of the top outer edge
    part_gap=0.6,        # hollow reaches this far round every part's body
    part_air=0.5,        # least air wanted above every part
    insert_d=3.2,        # hole for an M2 heat-set insert
    insert_depth=4.2,
    boss_r=3.6,          # 2.0 mm of wall round the insert (was 2.8; the first prints' bosses were too slight)
    boss_r_snout=3.2,    # ... but 1.6 mm at the snout's boss: RESET's button is 4.1 mm from that hole's centre
    boss_flare=2.5,      # each boss widens by this much, at 45 degrees, where it meets the roof
    holder_slope=30,     # the cell's holders have a buttress on the side away from the cell: degrees from upright
    holder_z0=2.0,       # ... which starts this far above the board, over the small parts
    button_d=2.0,        # holes over RESET and BOOT
    nostril_d=2.2,       # hole over the light sensor at the nose
    battery=(109.5, 46.75, 142.5, 67.25),   # board X0, Y0, X1, Y1: pocket for the cell, 0.5 mm clear all round
    battery_h=9.1,       # the owner's cell, measured 2026-12-08: 9.1 deep, 19.5 wide, 32 long
    click=0.2,           # bumps on the rim's inside, under the board's bare face, overlap the board by this much
)

# Heights of parts above the board, mm. Read from datasheets where marked; otherwise package sizes from memory,
# rounded up. Footprint name -> height; a reference (J2) overrides.
PART_H = {
    'C_0402_1005Metric': 0.6, 'R_0402_1005Metric': 0.45, 'C_0603_1608Metric': 0.95, 'R_0603_1608Metric': 0.55,
    'C_0805_2012Metric': 1.45, 'R_0805_2012Metric': 0.65, 'D_SOD-123': 1.35, 'SOT-23': 1.25, 'SOT-23-5': 1.45,
    'SOT-23-6': 1.45, 'Fuse_1812_4532Metric': 2.0,
    'ESP32-S2-MINI-1': 2.4,                                        # module datasheet: 2.4 +/- 0.15
    'JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal': 5.5,       # JST PH datasheet, SMT side entry: 5.5
    'JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal': 3.0,
    'USB_C_Receptacle_HRO_TYPE-C-31-M-12': 3.3, 'SW_SPDT_Shouhan_MSK12C02': 1.5,
    'SW_Push_1P1T_XKB_TS-1187A': 1.6, 'Buzzer_MLT-5020': 2.0,
    'LED_SK6812MINI-012_3.7x3.5mm': 1.1,                           # datasheet: 1.1
    'LED_SK6812SIDE-A_4.0x1.6mm': 2.0,                             # datasheet: 2.0
    'Bosch_LGA-10_2x2mm_P0.5mm_BMP580': 0.8, 'LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y': 0.9,
    'LGA-16_3x3mm_P0.5mm': 1.0, 'Lite-On_LTR-303ALS-01': 0.8, 'UQFN-20_3x3mm_P0.4mm': 0.65,
    'Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad': 0.6,
}
FLAT = ('TestPoint', 'TouchAnchor', 'SolderJumper', 'MountingHole')      # nothing stands up from these

# ---- sculpting lines, board coordinates ---------------------------------------------------------------------
MOUTH = [(235.5, 57.0), (230, 57.5), (222, 58.5), (213, 60.0), (204, 61.7), (196, 62.9), (192.3, 62.7), (190.4, 61.5)]
BROW = [(196.0, 47.9), (200.5, 46.3), (205.5, 47.3), (209.0, 49.9)]
SKULL_BACK = [(190.7, 61.8), (188.2, 56.0), (188.6, 49.0), (191.3, 43.6)]
EYE = None                # from D21
FRONT_FLIPPER = [(147.5, 79.0), (168.5, 75.2), (176, 110), (125, 110), (125, 80)]      # solid: no parts here
REAR_FLIPPER = [(83.0, 74.4), (100.0, 77.4), (104, 95), (70, 95), (72, 80)]
DIGITS = [((151.5, 79.5), (137.3, 99.0)), ((155.5, 79.3), (139.8, 100.3)), ((159.5, 79), (143.5, 99.3)),
          ((163.5, 78), (150, 95)),
          ((89.5, 72.5), (79.2, 86.3)), ((93, 74.5), (81.8, 87.6)), ((96.5, 76), (86.5, 86.3))]
CUT_DIR = (0.78, 0.62)                   # board direction from the upper tail lobe's tip towards the body
CUT = {}                                 # 'c': a point on the cut line, 'n': its unit normal, set by load_board()


def past_cut(x, y):
    """How far a point is on the case's side of the line where the case ends (negative: left bare)."""
    return (x - CUT['c'][0]) * CUT['n'][0] + (y - CUT['c'][1]) * CUT['n'][1]


CELL = (110.0, 47.25, 142.0, 66.75)      # where the cell lies, board X0, Y0, X1, Y1
BODY_H = [(6, 3.8), (26, 4.2), (44, 5.0), (60, 5.6), (72, 6.2), (90, 7.4), (104, 8.5), (112, 8.8), (150, 8.8), (165, 8.2), (182, 7.2),
          (195, 6.6), (208, 6.4), (220, 5.8), (230, 5.0), (240, 4.4)]            # height along the animal, by X


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def resample(pts, step, closed=False):
    pts = np.asarray(pts, float)
    if closed:
        pts = np.vstack([pts, pts[:1]])
    seg = np.hypot(*np.diff(pts, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    n = max(int(s[-1] / step), 1)
    t = np.linspace(0, s[-1], n + (0 if closed else 1), endpoint=not closed)
    return np.column_stack([np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])])


def spline(pts, step=0.02):
    pts = np.asarray(pts, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    cs = CubicSpline(s, pts)
    return resample(cs(np.linspace(0, s[-1], 400)), step)


class Line:
    """Distance from grid points to a curve, with which side and how far along."""

    def __init__(self, pts, step=0.02):
        self.p = np.asarray(pts, float)
        self.step = step
        self.tree = cKDTree(self.p)
        t = np.gradient(self.p, axis=0)
        self.t = t / np.hypot(t[:, 0], t[:, 1])[:, None]
        self.length = (len(self.p) - 1) * step

    def at(self, q):
        d, i = self.tree.query(q)
        v = q - self.p[i]
        side = v[:, 0] * self.t[i, 1] - v[:, 1] * self.t[i, 0]       # > 0 to the right of travel, y down
        return d, np.sign(side) * d, i * self.step


def load_board():
    with open(os.path.join(HERE, 'board.json')) as f:
        b = json.load(f)
    b['by_ref'] = {p['ref']: p for p in b['parts']}
    for p in b['parts']:
        h = PART_H.get(p['fp'])
        if h is None:
            assert p['fp'].startswith(FLAT), 'no height for ' + p['fp']
            h = 0.0
        p['h'] = h
    n = np.array(CUT_DIR) / np.hypot(*CUT_DIR)
    u9 = b['by_ref']['U9']
    CUT['n'], CUT['c'] = n, np.array([u9['x'], u9['y']]) + P['tail_gap'] * n
    return b


def leds(board, edge):
    """For each spine LED: the nearest point of the board edge, the outward direction there, and how far the
    part's origin is from the edge."""
    out = []
    ring = edge.p
    inside = Path(np.asarray(board['outline']))
    for n in range(1, 19):
        p = board['by_ref']['D%d' % n]
        c = np.array([p['x'], p['y']])
        d, i = edge.tree.query(c)
        q = ring[i]
        nrm = np.array([edge.t[i, 1], -edge.t[i, 0]])
        if inside.contains_point(q + 0.05 * nrm):
            nrm = -nrm
        out.append({'ref': p['ref'], 'q': q, 'n': nrm, 't': np.array([-nrm[1], nrm[0]]), 'd': d})
    return out


def surface(board):
    """The outer surface: heights z[iy, ix] over a grid in board coordinates, and the grid."""
    pitch = P['pitch']
    xs = np.arange(7.0, 240.0 + 1e-6, pitch)
    ys = np.arange(27.0, 107.0 + 1e-6, pitch)
    X, Y = np.meshgrid(xs, ys)
    q = np.column_stack([X.ravel(), Y.ravel()])
    shape = X.shape
    grid = lambda a: a.reshape(shape)

    outline = np.asarray(board['outline'])
    edge = Line(resample(outline, 0.02, closed=True))
    d_edge = edge.tree.query(q)[0]
    d_edge = grid(np.where(Path(outline).contains_points(q), d_edge, -d_edge))        # > 0 on the board
    d = np.minimum(d_edge + P['rim'], past_cut(X, Y))                                  # > 0 inside the case
    dc = np.clip(d, 0, None)

    led = leds(board, edge)
    run = Line(resample([l['q'] for l in led[::-1]], 0.05), 0.05)                      # the edge the LEDs fire from
    d_run = grid(run.tree.query(q)[0])

    flip = np.zeros(shape)
    for poly in (FRONT_FLIPPER, REAR_FLIPPER):
        flip = np.maximum(flip, grid(Path(poly).contains_points(q)).astype(float))
    flip = gaussian_filter(flip, 3.0 / pitch)

    # edge height E, middle height H, flat strip p along the LED edge, then a rounded rise from E to H
    E = lerp(4.0, 4.2, sstep(186, 196, X))
    E = lerp(E, 3.4, flip)
    belly = Line(resample([(108, 76.6), (117, 78.42), (144.5, 78.42)], 0.05), 0.05)
    E = lerp(E, 7.6, 1 - sstep(3.0, 11.0, grid(belly.tree.query(q)[0])))               # a tall wall round the USB plug
    E = lerp(E, P['thin'] + 2.3, 1 - sstep(4.0, 12.0, d_run))                          # LED 2.0 tall + 0.3 + wall
    p = 3.6 * (1 - sstep(3.5, 9.0, d_run))
    # The swelling over the cell: a long hump along the body, highest over the cell's middle, and a rise from
    # the edge that takes 21 mm there instead of 12, so the body is a dome and not a box. Its height is
    # whatever leaves part_air over the cell's pocket.
    cx = (CELL[0] + CELL[2]) / 2
    hump = sstep(66, cx, X) * (1 - sstep(cx, 190, X))
    rise = 12.0 + 9.0 * sstep(74, 106, X) * (1 - sstep(146, 182, X))
    bx0, by0, bx1, by1 = P['battery']
    over_cell = (X >= bx0) & (X <= bx1) & (Y >= by0) & (Y <= by1)

    def body(amount):
        H = lerp(PchipInterpolator(*zip(*BODY_H))(X) + amount * hump, 4.4, flip)
        return gaussian_filter(E + (H - E) * np.sin(np.clip((dc - p) / rise, 0, 1) * math.pi / 2), 0.4 / pitch)

    lo, hi = 0.0, 20.0
    for _ in range(12):
        mid = (lo + hi) / 2
        if body(mid)[over_cell].min() - P['roof'] - P['battery_h'] >= P['part_air']:
            hi = mid
        else:
            lo = mid
    z = body(hi)
    base = z.copy()

    # ---- the face
    mouth = Line(spline(MOUTH))
    _, sd, s = (grid(a) for a in mouth.at(q))
    along = sstep(0.0, 1.5, s) * (1 - sstep(mouth.length - 7.0, mouth.length - 0.5, s))
    step = 0.9
    z -= step * along * sstep(-0.15, 0.45, sd)                                         # lower jaw sits lower
    z -= 0.45 * along * np.exp(-((sd - 0.1) / 0.35) ** 2)                              # the line of the mouth
    pitch_t, s0 = 3.3, 2.6
    k = np.round((s - s0) / pitch_t)
    u = s - s0 - k * pitch_t
    big = 0.75 + 0.25 * np.sin(np.clip((s0 + k * pitch_t) / (mouth.length - 9.0), 0, 1) * math.pi)   # biggest mid-jaw
    len_t, half_t = 3.3 * big, 1.3 * big
    v = (sd + 0.4) / (len_t + 0.4)
    ok = (k >= 0) & (s0 + k * pitch_t < mouth.length - 9.0) & (v > 0) & (v < 1)
    w = half_t * (1 - np.clip(v, 0, 1)) ** 0.8
    cross = np.sqrt(np.clip(1 - (u / np.maximum(w, 1e-6)) ** 2, 0, 1))
    tooth = base - step + (step + 0.5) * (1 - np.clip(v, 0, 1)) ** 0.6 * cross ** 0.8
    z = np.where(ok & (cross > 0), np.maximum(z, tooth), z)

    e = board['by_ref']['D21']
    ex, ey = e['x'], e['y']
    r = np.hypot(X - ex, Y - ey)
    z -= 0.55 * np.exp(-((r - 3.6) / 0.6) ** 2)                                        # socket
    z += 0.6 * np.sqrt(np.clip(1 - (r / P['eye_ball']) ** 2, 0, 1))                    # eyeball
    z += 0.5 * (1 - sstep(0.3, 0.6, np.abs(X - ex))) * (1 - sstep(1.6, 2.1, np.abs(Y - ey)))   # slit pupil

    for pts, amp, width in ((BROW, 0.8, 0.95), (SKULL_BACK, -0.4, 0.6)):
        ln = Line(spline(pts))
        dd, _, ss = (grid(a) for a in ln.at(q))
        z += amp * np.exp(-(dd / width) ** 2) * sstep(0, 1.5, ss) * (1 - sstep(ln.length - 1.5, ln.length, ss))

    # ---- the body: scales along the back, bones in the flippers
    a, b = (X + Y) * math.pi / 4.2, (X - Y) * math.pi / 4.2
    band = sstep(5.0, 8.0, d_run) * (1 - sstep(14.0, 21.0, d_run)) * sstep(0, 3, d_edge) * (1 - sstep(179, 186, X))
    z += 0.35 * np.clip(np.cos(a) * np.cos(b), 0, None) ** 0.7 * band
    for a0, a1 in DIGITS:
        ln = Line(resample([a0, a1], 0.05), 0.05)
        dd, _, ss = (grid(a) for a in ln.at(q))
        z += 0.5 * np.exp(-(dd / 0.75) ** 2) * sstep(0, 3, ss) * (1 - sstep(ln.length - 2.5, ln.length, ss))

    # ---- rounded top edge, and nothing sculpted may rise at the very edge
    R = P['fillet']
    z = np.where(dc < R, np.minimum(z, base), z)
    z -= np.where(dc < R, R - np.sqrt(np.clip(R * R - (R - dc) ** 2, 0, None)), 0.0)
    return dict(xs=xs, ys=ys, z=z, base=base, d=d, d_edge=d_edge, led=led, eye=(ex, ey), mouth=mouth, edge=edge)


def hillshade(surf, path, scale=4, box=None):
    """A picture of the surface lit from the upper left, as seen looking down on the case."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    z = np.where(surf['d'] > 0, surf['z'], np.nan)
    gy, gx = np.gradient(surf['z'], P['pitch'])
    nrm = np.dstack([-gx, -gy, np.ones_like(gx)])
    nrm /= np.linalg.norm(nrm, axis=2)[:, :, None]
    light = np.array([-0.5, -0.6, 0.62])
    shade = np.clip(nrm @ (light / np.linalg.norm(light)), 0, 1)
    img = np.where(np.isnan(z), 1.0, 0.25 + 0.75 * shade)
    xs, ys = surf['xs'], surf['ys']
    if box:
        ix, iy = (xs >= box[0]) & (xs <= box[2]), (ys >= box[1]) & (ys <= box[3])
        img, xs, ys = img[iy][:, ix], xs[ix], ys[iy]
    fig = plt.figure(figsize=((xs[-1] - xs[0]) * scale / 100, (ys[-1] - ys[0]) * scale / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(img, cmap='gray', vmin=0, vmax=1, extent=[xs[0], xs[-1], ys[-1], ys[0]], interpolation='bilinear')
    ax.axis('off')
    fig.savefig(path)
    plt.close(fig)


def write_stl(path, tris):
    """tris: array (n, 3, 3) of triangle corners."""
    tris = np.asarray(tris, np.float32)
    rec = np.zeros(len(tris), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec['v'] = tris
    with open(path, 'wb') as f:
        f.write(b'DinoLight case'.ljust(80, b' '))
        f.write(struct.pack('<I', len(tris)))
        rec.tofile(f)


def top_solid(surf, path, floor=-8.0):
    """Everything under the outer surface, down to `floor`, as a closed solid in model coordinates."""
    height_solid(surf['xs'], surf['ys'], surf['z'], path, floor)


def eye_solid(surf, path):
    """Everything under the ceiling of the hollow over the eye, as a solid for case.scad to take away.

    The first two versions made the eye's thin window by moving the outer surface straight down 0.6 mm
    inside an upright cylinder. Where the surface is steep (the eyeball's edge, the socket round it, the
    raised pupil) that leaves walls far thinner than 0.6 mm measured sideways, and a printer lays them down
    as slivers. Here the ceiling is worked out from the lowest outer surface within eye_min in any
    direction, so the wall is at least eye_wall thick up and down and eye_min sideways, and its thickness
    grows smoothly from eye_wall over the eye to the roof's thickness round it: there is no upright step.
    Under the pupil it is the roof's thickness below the eyeball, not counting the raised slit, so the slit
    shows dark when the eye is lit. At the patch's rim it is exactly the hollow's own ceiling."""
    ex, ey = surf['eye']
    xs, ys = surf['xs'], surf['ys']
    half = P['eye_r'] + 2.0
    ix, iy = np.where(np.abs(xs - ex) <= half)[0], np.where(np.abs(ys - ey) <= half)[0]
    n = int(round(P['eye_min'] / P['pitch']))
    pad = n + 2
    gx, gy = slice(ix[0] - pad, ix[-1] + 1 + pad), slice(iy[0] - pad, iy[-1] + 1 + pad)
    a = np.arange(-n, n + 1)
    low = minimum_filter(surf['z'][gy, gx], footprint=np.hypot(*np.meshgrid(a, a)) <= n + 0.01)[pad:-pad, pad:-pad]
    z = surf['z'][iy[0]:iy[-1] + 1, ix[0]:ix[-1] + 1]
    X, Y = np.meshgrid(xs[ix], ys[iy])
    r = np.hypot(X - ex, Y - ey)
    low = lerp(low, z, sstep(P['eye_r'] + 0.1, P['eye_r'] + 0.5, r))
    pupil = (1 - sstep(0.45, 0.9, np.abs(X - ex))) * (1 - sstep(1.9, 2.4, np.abs(Y - ey)))
    thin = (1 - sstep(P['eye_r'] - 0.5, P['eye_r'] + 0.1, r)) * (1 - pupil)             # 1 = eye_wall, 0 = roof
    height_solid(xs[ix], ys[iy], low - P['roof'] + (P['roof'] - P['eye_wall']) * thin, path, -8.0)


def height_solid(xs, ys, z, path, floor):
    """Everything under the heights z (rows = board Y, columns = X), down to `floor`, as a closed solid."""
    xs, ys, z = xs, -ys[::-1], z[::-1]                                         # model y = -board Y, rows ascending
    ny, nx = z.shape
    Xm, Ym = np.meshgrid(xs, ys)
    V = np.dstack([Xm, Ym, z])
    a, b, c, d = V[:-1, :-1], V[:-1, 1:], V[1:, 1:], V[1:, :-1]
    top = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
    loop = np.concatenate([V[0, :-1], V[:-1, -1], V[-1, :0:-1], V[:0:-1, 0]])   # anticlockwise seen from above
    nxt = np.roll(loop, -1, axis=0)
    lo, lo_n = loop.copy(), nxt.copy()
    lo[:, 2] = lo_n[:, 2] = floor
    walls = np.concatenate([np.stack([lo, lo_n, nxt], 1), np.stack([lo, nxt, loop], 1)])
    centre = np.tile([xs.mean(), ys.mean(), floor], (len(loop), 1))
    bottom = np.stack([centre, lo_n, lo], 1)
    write_stl(path, np.concatenate([top, walls, bottom]))


def scad_data(board, surf, path):
    """Everything case.scad needs, in model coordinates (y = -board Y)."""
    m = lambda x, y: [round(float(x), 3), round(float(-y), 3)]
    box = lambda x0, y0, x1, y1: [round(x0, 3), round(-y1, 3), round(x1, 3), round(-y0, 3)]
    ref = board['by_ref']
    g = P['part_gap']
    boxes = []
    for p in board['parts']:
        if p['h'] > 0 and not p['fp'].startswith('LED_SK6812SIDE') and past_cut(p['x'], p['y']) > 0:
            x0, y0, x1, y1 = p['box']
            boxes.append(box(x0 - g, y0 - g, x1 + g, y1 + g))
    boxes.append(box(*P['battery']))
    j2, j3 = ref['J2']['box'], ref['J3']['box']
    boxes.append(box(j2[2], j2[1], P['battery'][0] + 1, j2[3]))               # the cell's plug and wires
    boxes.append(box(j3[2], j3[1] - g, j3[2] + 7.0, j3[3] + g))               # a Qwiic plug and its cable
    pockets, bodies = [], []
    for l in surf['led']:
        q, n, t = l['q'], l['n'], l['t']
        pockets.append([m(*(q + a * t + b * n)) for a, b in ((-2.6, -2.9), (2.6, -2.9), (2.6, 2.0), (-2.6, 2.0))])
        bodies.append([m(*(q + a * t + b * n)) for a, b in ((-2.0, -1.7), (2.0, -1.7), (2.0, -0.1), (-2.0, -0.1))])
    # the parts as plain blocks, for the fit check. The slide switch's drawn box takes in its knob's whole
    # travel; the body (6.7 x 2.7 mm) stops 0.67 mm short of the board's edge and only the knob passes it.
    solids = []
    for p in board['parts']:
        if p['h'] > 0 and not p['fp'].startswith('LED_SK6812SIDE') and past_cut(p['x'], p['y']) > 0:
            x0, y0, x1, y1 = p['box']
            if p['ref'] == 'SW1':
                solids.append(box(x0, y0, x1, y0 + 2.7) + [p['h']])
                solids.append(box(p['x'] - 1.6, y0 + 2.7, p['x'] + 1.6, y1) + [1.3])
            else:
                solids.append(box(x0, y0, x1, y1) + [p['h']])
    # blocks that hold the cell: 3 mm thick, hanging from the roof to just above the board, two on each long
    # side and one at the head end (the tail end is the plug and its wires). All inside the board's 36 x 26 mm
    # area that has no parts.
    bx0, by0, bx1, by1 = P['battery']
    ym = (by0 + by1) / 2
    # each holder: its box on the board, the board direction away from the cell, and the height above the
    # board at which its buttress starts. On the spine side one holder 8 mm thick (the first prints' pair,
    # 5 mm thick with a gap between, snapped off). On the belly side the buttress starts above the USB
    # socket and runs into the solid over it.
    z0 = P['holder_z0']
    held = [((bx0 + 3.5, by0 - 8.0, bx1 - 3.5, by0), (0, -1), z0),                                        # spine side
            ((bx0 + 3.5, by1, bx0 + 13.5, by1 + 3.75), (0, 1), 4.0), ((bx1 - 15.5, by1, bx1 - 3.5, by1 + 3.75), (0, 1), 4.0),
            ((bx1, ym - 7.0, bx1 + 5.0, ym + 7.0), (1, 0), z0),                                           # head end
            # tail end, at the corners: the plug and its wires are in the middle, the solder jumper SJ1
            # is left uncovered, and the belly one runs into the boss at H2
            ((bx0 - 4.5, by0 + 1.75, bx0, by0 + 5.95), (-1, 0), z0), ((bx0 - 3.5, by1 - 4.65, bx0, by1 - 0.25), (-1, 0), z0)]
    blocks = [box(*b) for b, _, _ in held]
    holders = [box(*b) + [dx, -dy, zb] for b, (dx, dy), zb in held]
    # webs from the belly wall to the cell's holders, either side of the USB socket: the one at
    # X = 133.8 backs the pillar between the USB hole and the switch
    blocks += [box(132.7, by1 + 3.7, 134.9, 78.8), box(115.6, by1 + 3.7, 117.4, 78.8)]
    for b, _, _ in held:                                 # nothing that stands up may be under a holder
        for p in board['parts']:
            x0, y0, x1, y1 = p['box']
            assert not (p['h'] > 0 and x0 < b[2] and x1 > b[0] and y0 < b[3] and y1 > b[1]), (p['ref'], b)
    # where each boss starts to widen: boss_flare below the lowest ceiling near it
    xs, ys, zz = surf['xs'], surf['ys'], surf['z']
    boss_zf = []
    boss_rs = [P['boss_r_snout'], P['boss_r']]
    for h, br in zip(('H1', 'H2'), boss_rs):
        near = np.hypot(*np.meshgrid(xs - ref[h]['x'], ys - ref[h]['y'])) <= br + P['boss_flare']
        boss_zf.append(round(float(zz[near & (surf['d_edge'] > 0)].min()) - P['roof'] - P['boss_flare'], 3))
    # click ridges: 18 mm long, 10 mm apart, wherever there is no spine LED, belly opening or end of the case
    ring = resample(board['outline'], 1.0, closed=True)
    led_q = np.array([l['q'] for l in surf['led']])
    clicks, last = [], None
    for pt in ring:
        if past_cut(*pt) < 6 or np.hypot(*(led_q - pt).T).min() < 9.0:
            continue
        if 114 < pt[0] < 147 and pt[1] > 74:
            continue
        run = 0 if last is None or np.hypot(*(pt - last)) > 2.0 else run + 1
        last = pt
        if run % 28 < 18:
            clicks.append((float(pt[0]), float(pt[1])))
    vals = dict(P)
    vals.pop('battery')
    cm = m(*CUT['c'])
    lines = ['// Written by make_case.py: do not edit. Model coordinates: x = board X, y = -board Y, z up from the parts side.']
    lines += ['%s = %s;' % (k_, v) for k_, v in vals.items()]
    out = dict(
        outline=[m(x, y) for x, y in board['outline']],
        part_boxes=boxes,
        part_solids=solids,
        cell=box(*CELL) + [P['battery_h']],
        led_pockets=pockets, led_bodies=bodies,
        bosses=[m(ref[h]['x'], ref[h]['y']) for h in ('H1', 'H2')],
        eye=m(*surf['eye']),
        buttons=[m(ref[s]['x'], ref[s]['y']) for s in ('SW2', 'SW3')],
        nostril=m(ref['U10']['x'], ref['U10']['y']),
        flippers=[[m(x, y) for x, y in poly] for poly in (FRONT_FLIPPER, REAR_FLIPPER)],
        blocks=blocks, holders=holders, boss_zf=boss_zf, boss_rs=boss_rs, pocket=box(*P['battery']),
        cut_c=cm, cut_a=round(math.degrees(math.atan2(-CUT['n'][1], CUT['n'][0])), 3),
        clicks=[m(x, y) for x, y in clicks],
        usb_x=ref['J1']['x'], switch_x=ref['SW1']['x'], belly_y=-78.42,
    )
    lines += ['%s = %s;' % (k_, json.dumps(v)) for k_, v in out.items()]
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    return out


def air_report(board, surf):
    """Least air between each part and the ceiling above it, from the surface alone (the OpenSCAD check is the
    real test). Returns the worst few as text."""
    xs, ys, z = surf['xs'], surf['ys'], surf['z']
    rows = []
    for p in board['parts']:
        if p['h'] <= 0 or past_cut(p['x'], p['y']) < 2:
            continue
        x0, y0, x1, y1 = p['box']
        sub = z[(ys >= y0) & (ys <= y1)][:, (xs >= x0) & (xs <= x1)]
        on = surf['d_edge'][(ys >= y0) & (ys <= y1)][:, (xs >= x0) & (xs <= x1)] > 0
        roof = P['thin'] if p['fp'].startswith('LED_SK6812SIDE') else P['eye_wall'] if p['ref'] == 'D21' else P['roof']
        rows.append((float(np.min(sub[on])) - roof - p['h'], p['ref'], p['h']))
    x0, y0, x1, y1 = P['battery']
    sub = z[(ys >= y0) & (ys <= y1)][:, (xs >= x0) & (xs <= x1)]
    rows.append((float(sub.min()) - P['roof'] - P['battery_h'], 'cell', P['battery_h']))
    rows.sort()
    return rows


def openscad(args, log):
    r = subprocess.run([OPENSCAD, '--backend=manifold'] + args, cwd=HERE, capture_output=True, text=True)
    with open(os.path.join(BUILD, log), 'w') as f:
        f.write(r.stdout + r.stderr)
    return r.returncode, r.stdout + r.stderr


def mesh_report(path):
    """Read the STL back and test it without OpenSCAD's help: every edge must be shared by exactly two
    triangles, in opposite directions (triangles of no area, which slicers drop, are set aside first).
    Returns (triangles, triangles of no area, bad edges, volume in cm3, size in mm)."""
    t = np.fromfile(path, dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')], offset=84)['v'].astype(np.float64)
    pts, idx = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    f = idx.reshape(-1, 3)
    flat = (f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 0] == f[:, 2])      # corners that became one point
    f = f[~flat]                                                                  # when rounded for the file
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    key = e[:, 0] * len(pts) + e[:, 1]
    back = e[:, 1] * len(pts) + e[:, 0]
    bad = int(len(key) - len(np.unique(key))) + int((~np.isin(key, back)).sum())
    vol = float(np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0) / 1000.0
    return len(t), int(flat.sum()), bad, vol, pts.max(0) - pts.min(0)


def read_stl(path):
    return np.fromfile(path, dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')], offset=84)['v']


def write_3mf(path, parts):
    """One object made of several named parts (name, STL path), so a slicer can give each its own colour."""
    import zipfile
    objects = []
    for i, (name, stl) in enumerate(parts, 1):
        t = read_stl(stl)
        pts, idx = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
        f = idx.reshape(-1, 3)
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        objects.append('<object id="%d" type="model" name="%s"><mesh><vertices>\n%s\n</vertices><triangles>\n%s\n</triangles></mesh></object>'
                       % (i, name, '\n'.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(v) for v in pts),
                          '\n'.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(v) for v in f)))
    whole = len(parts) + 1
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n<resources>\n%s\n<object id="%d" type="model" '
             'name="dino_case"><components>%s</components></object>\n</resources>\n<build><item objectid="%d"/></build>\n</model>\n'
             % ('\n'.join(objects), whole, ''.join('<component objectid="%d"/>' % i for i in range(1, whole)), whole))
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/'
                   'package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
                   'relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-'
                   '3dmodel+xml"/></Types>\n')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/'
                   'package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.'
                   'com/3dmanufacturing/2013/01/3dmodel"/></Relationships>\n')
        z.writestr('3D/3dmodel.model', model)


PARTS = (('body', 'the case without the eye and the strip over the spine LEDs'), ('eye', 'the eyeball, without its slit pupil'),
         ('leds', 'a strip along the spine over all 18 LEDs'))
PARTS_SCAD = """color("#6b7280") import("../dino_case_body.stl", convexity = 10);
color("#f5f5f0") import("../dino_case_eye.stl", convexity = 10);
color("#f5f5f0") import("../dino_case_leds.stl", convexity = 10);
"""
SEC_SCAD = """// a flat cut through the finished case: plane "x" or "y", at = where (model coordinates)
plane = "x"; at = 0;
projection(cut = true)
    if (plane == "x") rotate([0, -90, 0]) translate([-at, 0, 0]) import("../dino_case.stl", convexity = 10);
    else rotate([90, 0, 0]) translate([0, -at, 0]) import("../dino_case.stl", convexity = 10);
"""
VIEW_SCAD = """flip = false;
rotate([flip ? 180 : 0, 0, 0]) import("../dino_case.stl", convexity = 10);
"""
SECTIONS = [('x', 125.5, (28, 84), 'across the body at X = 125.5: spine LED D9 (left), the cell\'s pocket, USB socket (right)'),
            ('x', 212.3, (42, 68), 'across the snout at X = 212.3: insert boss H1, RESET and its pin guide'),
            ('y', 51.0, (194, 238), 'along the head at Y = 51: eye LED, its tube and thin window, boss H1'),
            ('y', 57.6, (6, 240), 'along the body at Y = 57.6: tail end, Qwiic J3, battery plug J2, module, buttons')]


def pictures(board, surf):
    """Pictures in case/pictures: the sculpted face, the model from outside and inside, and cuts through it
    with the board and its parts drawn in."""
    import re
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    out = os.path.join(HERE, 'pictures')
    os.makedirs(out, exist_ok=True)
    hillshade(surf, os.path.join(out, 'face.png'))
    hillshade(surf, os.path.join(out, 'head.png'), 14, (184, 36, 240, 72))
    with open(os.path.join(BUILD, 'view.scad'), 'w') as f:
        f.write(VIEW_SCAD)
    with open(os.path.join(BUILD, 'sec.scad'), 'w') as f:
        f.write(SEC_SCAD)
    for name, flip, cam in (('outside', 'false', '128,-65,0,38,0,12,365'), ('inside', 'true', '128,65,0,38,0,12,365'),
                            ('head_3d', 'false', '212,-55,3,52,0,25,95')):
        openscad(['--render', '--imgsize=1800,950', '--colorscheme=Tomorrow', '--camera=' + cam, '--projection=p',
                  '-D', 'flip=' + flip, '-o', 'pictures/%s.png' % name, 'build/view.scad'], 'view.log')
    with open(os.path.join(BUILD, 'parts.scad'), 'w') as f:
        f.write(PARTS_SCAD)
    openscad(['--render', '--imgsize=1800,950', '--colorscheme=Tomorrow', '--camera=128,-65,0,38,0,12,365', '--projection=p',
              '-o', 'pictures/colours.png', 'build/parts.scad'], 'view.log')
    outline = np.asarray(board['outline'])

    def paths(svg):
        """The closed outlines in an OpenSCAD SVG, as lists of (x, y)."""
        return [[tuple(map(float, c.split(','))) for c in re.findall(r'[-\d.e]+,[-\d.e]+', sub)]
                for sub in re.findall(r'M[^M]*', re.search(r'd="([^"]*)"', open(svg).read(), re.S).group(1))]

    # plan of the hollow: where the case is open above the board (blue) and where it is solid (white)
    svg = os.path.join(BUILD, 'plan.svg')
    openscad(['-o', svg, '-D', 'mode="plan"', 'case.scad'], 'plan.log')
    verts, codes = [], []
    for pts in paths(svg):                                                  # SVG y is board Y
        verts += pts + [pts[0]]
        codes += [Path.MOVETO] + [Path.LINETO] * (len(pts) - 1) + [Path.CLOSEPOLY]
    fig, ax = plt.subplots(figsize=(20, 8.5))
    ax.add_patch(PathPatch(Path(verts, codes), fc='#cfe8ff', ec='#1f4e8c', lw=0.6))
    ax.plot(*np.vstack([outline, outline[:1]]).T, 'k-', lw=0.8)
    for p in board['parts']:
        if p['h'] > 0 and past_cut(p['x'], p['y']) > 0:
            x0, y0, x1, y1 = p['box']
            ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec='#555', lw=0.4))
            if (x1 - x0) * (y1 - y0) > 3:
                ax.text((x0 + x1) / 2, (y0 + y1) / 2, p['ref'], fontsize=5, ha='center', va='center')
    ax.set_xlim(6, 240)
    ax.set_ylim(106, 28)
    ax.set_aspect('equal')
    ax.grid(True, lw=0.2)
    ax.tick_params(labelsize=6)
    ax.set_title('The hollow from the parts side (board mm, head right): blue = open above the board, white inside the '
                 'outline = ledge, boss, rib or solid flipper', fontsize=9, loc='left')
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'plan.png'), dpi=110)
    plt.close(fig)

    fig, axes = plt.subplots(len(SECTIONS), 1, figsize=(15, 17), gridspec_kw={'height_ratios': [1.6, 1.9, 1.5, 0.9]})
    for ax, (plane, at, lim, title) in zip(axes, SECTIONS):
        svg = os.path.join(BUILD, 'sec.svg')
        openscad(['-o', svg, '-D', 'plane="%s"' % plane, '-D', 'at=%s' % (at if plane == 'x' else -at), 'build/sec.scad'], 'sec.log')
        verts, codes = [], []
        for pts in paths(svg):
            pts = [(y, -x) for x, y in pts] if plane == 'x' else pts          # -> (board Y or X, height)
            verts += pts + [pts[0]]
            codes += [Path.MOVETO] + [Path.LINETO] * (len(pts) - 1) + [Path.CLOSEPOLY]
        k = 0 if plane == 'x' else 1
        cross = []
        for a, c in zip(outline, np.roll(outline, -1, axis=0)):
            if (a[k] - at) * (c[k] - at) < 0:
                cross.append((a + (c - a) * (at - a[k]) / (c[k] - a[k]))[1 - k])
        cross.sort()
        for a, c in zip(cross[::2], cross[1::2]):
            ax.add_patch(plt.Rectangle((a, -1.6), c - a, 1.6, fc='#2e7d32', ec='k', lw=0.4))
        for p in board['parts']:
            x0, y0, x1, y1 = p['box']
            lo, hi, a0, a1 = (x0, x1, y0, y1) if plane == 'x' else (y0, y1, x0, x1)
            if p['h'] > 0 and lo <= at <= hi and not p['fp'].startswith('LED_SK6812SIDE'):
                ax.add_patch(plt.Rectangle((a0, 0), a1 - a0, p['h'], fc='#777', ec='k', lw=0.4))
                ax.text((a0 + a1) / 2, p['h'] / 2, p['ref'], fontsize=6, ha='center', va='center', color='w')
        if plane == 'x':                                                    # the spine LED this cut passes through
            for l in surf['led']:
                if abs(l['q'][0] - at) < 2.0:
                    y = l['q'][1]
                    ax.add_patch(plt.Rectangle((y + 0.1, 0), 1.6, 2.0, fc='#f9a825', ec='k', lw=0.4))
                    ax.text(y + 0.9, 1.0, l['ref'], fontsize=6, ha='center', va='center')
        ax.add_patch(PathPatch(Path(verts, codes), fc='#9ecbff', ec='#1f4e8c', lw=0.6))
        ax.set_aspect('equal')
        ax.set_anchor('W')
        ax.set_xlim(*lim)
        ax.set_ylim(-2.8, 16.5)
        ax.grid(True, lw=0.2)
        ax.tick_params(labelsize=6)
        ax.set_title(title + '   (mm; blue = case, green = board, grey = parts, yellow = LED)', fontsize=8, loc='left')
    fig.tight_layout()
    fig.savefig(os.path.join(out, 'sections.png'), dpi=120)
    plt.close(fig)


if __name__ == '__main__':
    os.makedirs(BUILD, exist_ok=True)
    board = load_board()
    surf = surface(board)
    hillshade(surf, os.path.join(BUILD, 'surface.png'))
    hillshade(surf, os.path.join(BUILD, 'surface_head.png'), 14, (184, 36, 240, 72))
    print('surface %d x %d heights, %.1f to %.1f mm above the board; LED origins %.2f to %.2f mm from the edge'
          % (surf['z'].shape[1], surf['z'].shape[0], np.nanmin(np.where(surf['d'] > 0, surf['z'], np.nan)),
             np.nanmax(np.where(surf['d'] > 0, surf['z'], np.nan)), min(l['d'] for l in surf['led']),
             max(l['d'] for l in surf['led'])))
    if '--surface' in sys.argv:
        sys.exit(0)
    top_solid(surf, os.path.join(BUILD, 'top.stl'))
    eye_solid(surf, os.path.join(BUILD, 'eye.stl'))
    scad_data(board, surf, os.path.join(BUILD, 'data.scad'))
    rows = air_report(board, surf)
    print('least air over a part (mm): ' + ', '.join('%s %.2f' % (r[1], r[0]) for r in rows[:8]))
    code, text = openscad(['-o', 'dino_case.stl', '--export-format', 'binstl', '-D', 'mode="case"', 'case.scad'], 'case.log')
    print('case:', code, [l.strip() for l in text.splitlines() if any(w in l for w in ('ERROR', 'WARNING', 'Genus', 'Facets', 'Status'))])
    code, text = openscad(['-o', 'build/check.stl', '--export-format', 'binstl', '-D', 'mode="check"', 'case.scad'], 'check.log')
    empty = 'empty' in text
    print('fit check (case against board, parts grown 0.15 mm, and cell):', 'nothing touches' if empty else 'CONTACT, see build/check.stl')
    n, flat, bad, vol, size = mesh_report(os.path.join(HERE, 'dino_case.stl'))
    print('mesh: %d triangles (%d of no area), %d open or doubled edges, %.1f cm3 (about %.0f g of PLA printed solid), '
          '%.1f x %.1f x %.1f mm' % (n, flat, bad, vol, vol * 1.24, size[0], size[1], size[2]))
    # the same case as three pieces, for three colours: separate files, and one 3MF holding all three
    total = 0.0
    for name, what in PARTS:
        code, text = openscad(['-o', 'dino_case_%s.stl' % name, '--export-format', 'binstl', '-D', 'mode="%s"' % name, 'case.scad'],
                              'part_%s.log' % name)
        n, flat, bad, v, size = mesh_report(os.path.join(HERE, 'dino_case_%s.stl' % name))
        total += v
        print('piece %-5s %s: %d triangles, %d open or doubled edges, %.2f cm3' % (name, what, n, bad, v))
    print('pieces together %.2f cm3, the whole case %.2f cm3' % (total, vol))
    write_3mf(os.path.join(HERE, 'dino_case.3mf'), [(name, os.path.join(HERE, 'dino_case_%s.stl' % name)) for name, _ in PARTS])
    pictures(board, surf)
