# The printed case

A cover for the parts side of the board, with a mosasaur's face sculpted on it. First draft 2026-11-30;
second version 2026-12-08, after the owner printed the first and tried it on a board (see the end).
**This version has not been printed.**

| File | What it is |
|---|---|
| `dino_case.stl` | The case, ready to slice. 230 x 76 x 18 mm, 25 cm3 (about 31 g printed solid) |
| `make_case.py` | Makes everything: sculpts the outer surface, runs OpenSCAD, checks the fit, draws the pictures |
| `case.scad` | The OpenSCAD model: outline, rim, hollow, bosses, pockets, holes |
| `board.json` | What the case needs to know about the board, written by `tools/case_board.py` |
| `pictures/` | The face, the model from outside and inside, a plan of the hollow, and cuts through it with the parts drawn in |

## What it does

- **Face.** Head on the right as you look at the case. Raised eyeball with a slit pupil under a brow, a mouth
  line with the lower jaw set 0.9 mm lower, 11 teeth standing up to 0.5 mm proud, scales along the back,
  finger bones in the flippers. The body swells in a long dome to 15.6 mm above the board over the cell.
- **Rim.** Goes 2.0 mm past the board's edge all round and comes down 2.4 mm beside it (the owner's figure,
  2026-11-30), so the board's 1.6 mm edge is covered and the rim stands 0.8 mm proud of the bare face.
  0.3 mm gap round the board. The board's edge rests on a ledge 1.8 mm wide wherever no part is in the way.
- **Tail.** The case covers the whole tail and the lower lobe of its fin. It ends on a straight line across
  the upper lobe, 10 mm from the temperature sensor (`tail_gap` in `P`), so only that lobe's tip sticks out.
- **Fixing.** A boss at each of the board's two holes takes an M2 heat-set insert: hole 3.2 mm across and
  4.2 mm deep, boss 5.6 mm across. Screws go in from the bare face: **M2 x 5** (an M2 x 6 would bottom out).
- **Spine LEDs.** Each of the 18 has its own pocket with 0.6 mm of wall beside it and 0.6 mm over it. The
  pocket also has a 0.6 mm floor beside the board's edge, which is the part that glows when you look at the
  bare face. Between pockets the board's edge rests on a tab, which also keeps the lights apart.
- **Eye.** A 0.6 mm window, 5.8 mm across, over the eye LED, with a tube round the LED so the light stays in
  the eye. The pupil is left 1.4 mm thick so it shows dark when the eye is lit.
- **Buttons.** A 2.0 mm hole over RESET (nearer the eye) and BOOT (nearer the nose), each with a tube down to
  just above the button so a pin cannot miss.
- **Other openings.** A 2.2 mm nostril over the light sensor. Nothing over the buzzer.
- **USB.** A hole 13 x 7.5 mm through the full 2 mm wall, open at the bottom, big enough for a plug's whole
  moulding (12.35 x 6.5 mm at most, by the USB-C standard, from memory), so the plug reaches the socket
  whatever the wall does. The wall there is 7.6 mm tall, and behind it the case is solid above the socket
  and the switch.
- **Switch.** An open notch 8 mm wide and 2.6 mm tall above the board, wider and taller at the outside face.
  The knob stands in it: 1 mm past the board's edge, 1 mm inside the case's outer face.
- **Battery.** For the owner's cell, 9.1 x 19.5 x 32 mm, lying in the middle of the body with its wires
  towards the tail. Held by seven blocks that hang from the roof to 0.5 mm above the board, 0.5 mm clear of
  the cell: two on each long side (5 mm thick on the spine side, 3.75 on the belly side, 10 to 12 mm long),
  one at the head end (5 x 14 mm) and one at each corner of the tail end, clear of the plug, its wires and
  solder jumper SJ1; the belly-side one runs into the boss at H2. Two bars across the roof sit 0.3 mm above
  the cell. Two webs join the belly-side blocks to the belly wall, one each side of the USB hole; the one at
  X = 133.8 backs the pillar between the USB hole and the switch.
- **Click fit.** Ridges on the inside of the rim, just under the board's bare face, overlap the board's
  edge by 0.2 mm (`click` in `P`): 18 mm long with 10 mm gaps, wherever there is no spine LED or belly
  opening. Most of the spine side has none: the LED pockets are in the way.

## Printing

White PLA, rim on the bed, face up, as modelled. The hollow needs **supports** (from the bed only is enough):
its ceiling, the ledge the board rests on, the bosses and the cell's blocks all hang 2.4 mm or more above the bed.
A brim helps: only the rim and the LED pocket floors touch the bed. 0.2 mm layers will do; finer layers
show the face better.

## Making it again

    python3 case/make_case.py            # about 20 seconds
    python3 case/make_case.py --surface  # only the face and its picture, for sculpting

Needs OpenSCAD (a 2024 or later build, for its fast engine), numpy, scipy and matplotlib. The sizes are in `P`
at the top of `make_case.py`; the face is sculpted in `surface()`. If the board changes, run
`$KPY tools/case_board.py` first (KiCad's Python).

## What has been checked, and what has not

Checked by `make_case.py` every time it runs:

- The case against the board, every part as a block 0.15 mm bigger than its body, and the 9.1 x 19.5 x 32 mm
  cell: nothing touches.
- The STL read back: every edge shared by exactly two triangles (a few dozen triangles of no area, from rounding
  in the file, are ignored as slicers ignore them).
- Least air over a part: 0.3 mm over the spine LEDs, by design; 0.5 mm or more everywhere else.

Looked at by the assistant: the pictures in `pictures/`, including the four cuts in `sections.png` and the
plan of the hollow in `plan.png` (after the owner found two spikes of solid at the flipper roots and the
switch recess cutting into the front flipper's rim, 2026-11-30: all three fixed).

Changed on 2026-12-08, from the owner's print of the first version (his words in quotes):

- "battery holding parts were completely flimsy": thin ribs replaced by the blocks and roof bars above.
- "the mouth over the buzzer is not really necessary": removed.
- USB hole "half a millimetre or so further towards the board", and the wall round USB and switch "rather
  flimsy": the set-back skin (0.6 mm) is gone; the hole is now plug-sized through the full wall.
- "the switch is not really accessible": the open notch.
- The swelling for a thick cell "too much of a rectangular section": the long dome.
- "the case should go all the way to the tail, and just stop around 10mm from the temperature sensor".
- "a bit of a click fit": the ridges (short bumps at first; lengthened the same day at his word). The owner means to make the rim taller himself (`rim_below`).

Not checked:

- **This version has not been printed**: the click ridges' grip (and whether the board still goes in), the notch against a real fingertip, the
  USB hole against real cables, and the blocks against the real cell are all untried.

- **Part heights** are from datasheets for the module (2.4), the battery connector (5.5) and the two kinds
  of LED (2.0, 1.1). The rest are package sizes from memory, rounded up; the buttons are taken as 1.6 mm.
- **The insert holes**: 3.2 mm is the owner's estimate for M2 inserts, not tried.
- The board's real outline against the 0.3 mm gap (JLCPCB's routing tolerance is about 0.2 mm).
- The light sensor sees out through a 2.2 mm hole about 3 mm above it: a narrow view.
- Screws near the compass: the nearer boss is 44 mm from it. Brass inserts and stainless screws are safest.
